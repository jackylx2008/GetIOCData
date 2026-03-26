import os
import re
import yaml
import csv
import io
import logging

from config_loader import load_extract_config
from logging_config import setup_logger


logger = logging.getLogger(__name__)


def normalize_config_path(file_path):
    """将配置中的路径统一为当前系统风格。"""
    return os.path.normcase(
        os.path.normpath(file_path.replace("/", os.sep).replace("\\", os.sep))
    )


def extract_detailed_structure():
    config = load_extract_config()
    sensor_source = config["sensor_source"]
    input_directory = config.get("sql_directory") or config["input_directory"]
    output_filename = config["output_filename"]
    sql_file_extensions = {
        ext.lower() if ext.startswith(".") else f".{ext.lower()}"
        for ext in config.get("sql_file_extensions", [".sql", ".txt"])
    }
    selected_sql_files = config.get("sql_files", [])
    selected_sql_files_normalized = {
        normalize_config_path(file_path) for file_path in selected_sql_files
    }
    selected_sql_basenames = {
        os.path.basename(file_path) for file_path in selected_sql_files_normalized
    }

    IDX_DEVICE_ID = config["idx_device_id"]
    IDX_DEVICE_CAPTION = config["idx_device_caption"]
    IDX_PROBE_ID = config["idx_probe_id"]
    IDX_PROBE_CAPTION = config["idx_probe_caption"]

    if sensor_source != "sql_files":
        raise ValueError(
            f"错误: 当前仅支持从 SQL 文件提取传感器信息，收到配置: {sensor_source}"
        )

    # 数据存储结构: { device_id: { caption: "xxx", probes: [ {id: xxx, caption: "xxx"} ] } }
    devices_map = {}

    # 正则: 匹配 INSERT INTO ... VALUES (...) 中的括号内容
    # 解释: 寻找 VALUES 后面括号里的内容
    # 如果是一条语句插入多行 (VALUES (...), (...))，逻辑稍微复杂，这里假设标准单行或利用 csv 处理

    if selected_sql_files:
        logger.info(
            f"正在扫描 '{input_directory}' 中指定的 SQL 文件解析结构关系: {selected_sql_files}"
        )
    else:
        logger.info("正在扫描 '%s' 解析结构关系...", input_directory)

    file_count = 0
    matched_files = set()
    if not os.path.exists(input_directory):
        logger.error("错误: 找不到文件夹 '%s'", input_directory)
        return

    for root, dirs, files in os.walk(input_directory):
        for file in files:
            if os.path.splitext(file)[1].lower() in sql_file_extensions:
                file_path = os.path.join(root, file)
                relative_path = os.path.normcase(
                    os.path.normpath(os.path.relpath(file_path, input_directory))
                )

                if selected_sql_files and (
                    relative_path not in selected_sql_files_normalized
                    and file not in selected_sql_basenames
                ):
                    continue

                file_count += 1
                matched_files.add(relative_path)

                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()

                        # 1. 提取 VALUES 后面的部分
                        # 有些 SQL 文件是: INSERT INTO table VALUES (1, 'A', ...), (2, 'B', ...);
                        # 我们先简单按行处理，或者寻找括号对

                        # 简单策略：按行读取，如果行包含 VALUES 或 ( , ) 则尝试解析
                        # 为了稳健，我们查找所有的 (...) 组合，前提是它看起来像数据行
                        # 这里使用一个通用的括号内容提取，假设数据都在括号里
                        matches = re.findall(r"\(([^)]+)\)", content)

                        for match_str in matches:
                            # 使用 csv 模块解析这一行字符串，处理引号内的逗号
                            # 例如: 101, 'Device, A', 201
                            reader = csv.reader(
                                io.StringIO(match_str),
                                quotechar="'",
                                skipinitialspace=True,
                            )
                            try:
                                row = next(reader)

                                # 检查行长度是否足够覆盖我们要取的索引
                                max_idx = max(
                                    IDX_DEVICE_ID,
                                    IDX_DEVICE_CAPTION,
                                    IDX_PROBE_ID,
                                    IDX_PROBE_CAPTION,
                                )
                                if len(row) <= max_idx:
                                    continue  # 这一行可能不是我们要的数据，跳过

                                # 提取数据
                                d_id = row[IDX_DEVICE_ID].strip()
                                d_cap = row[IDX_DEVICE_CAPTION].strip()
                                p_id = row[IDX_PROBE_ID].strip()
                                p_cap = row[IDX_PROBE_CAPTION].strip()

                                # 简单校验：ID 应该是数字
                                if not d_id.isdigit() or not p_id.isdigit():
                                    continue

                                d_id = int(d_id)
                                p_id = int(p_id)

                                # 构建层级结构
                                if d_id not in devices_map:
                                    devices_map[d_id] = {
                                        "id": d_id,
                                        "caption": d_cap,
                                        "source_sql_file": relative_path,
                                        "probes": [],
                                    }
                                elif not devices_map[d_id].get("source_sql_file"):
                                    devices_map[d_id]["source_sql_file"] = relative_path

                                # 添加传感器 (去重检查)
                                existing_probes = {
                                    p["id"] for p in devices_map[d_id]["probes"]
                                }
                                if p_id not in existing_probes:
                                    devices_map[d_id]["probes"].append(
                                        {
                                            "id": p_id,
                                            "caption": p_cap,
                                            "source_sql_file": relative_path,
                                        }
                                    )

                            except Exception:
                                # 解析某一行失败，通常是因为这不是数据行，跳过即可
                                continue

                except Exception as e:
                    logger.warning("读取文件 %s 失败: %s", file, e)

    if selected_sql_files and not matched_files:
        logger.error("错误: 未匹配到任何指定的 SQL 文件。")
        return

    if selected_sql_files:
        matched_basenames = {os.path.basename(path) for path in matched_files}
        unmatched_files = [
            file_path
            for file_path in selected_sql_files
            if normalize_config_path(file_path) not in matched_files
            and os.path.basename(normalize_config_path(file_path))
            not in matched_basenames
        ]
        if unmatched_files:
            logger.warning("以下 SQL 文件未匹配到: %s", unmatched_files)

    # 转换为列表以便写入 YAML
    final_list = list(devices_map.values())

    # 统计
    total_devices = len(final_list)
    total_probes = sum(len(d["probes"]) for d in final_list)

    logger.info(
        "解析完成: 找到 %s 个设备，包含 %s 个传感器。",
        total_devices,
        total_probes,
    )

    # 写入 YAML
    yaml_data = {"devices": final_list}

    with open(output_filename, "w", encoding="utf-8") as f:
        # allow_unicode=True 确保中文名称正常显示
        yaml.dump(
            yaml_data, f, default_flow_style=False, sort_keys=False, allow_unicode=True
        )

    logger.info("配置文件已生成: %s", output_filename)
    logger.info("请打开文件检查 generated format 是否正确")


if __name__ == "__main__":
    setup_logger(log_level=logging.INFO)
    try:
        extract_detailed_structure()
    except Exception:
        logger.exception("生成 sensors_detailed.yaml 时发生未处理异常")
        raise
