import os
import re
import yaml
import csv
import io


def extract_detailed_structure():
    # --- 🛠 配置区域 (请根据你的 SQL 文件实际内容修改这里) ---
    input_directory = "script_file"
    output_filename = "sensors_detailed.yaml"

    # 假设 SQL 语句结构: VALUES (device_id, 'device_name', probe_id, 'probe_name', ...)
    # 请根据实际 SQL 中值的顺序修改下面的索引数字 (从 0 开始计数)
    # 例如：如果第一列是 device_id，填 0；如果是第二列，填 1
    IDX_DEVICE_ID = 0
    IDX_DEVICE_CAPTION = 1
    IDX_PROBE_ID = 2
    IDX_PROBE_CAPTION = 3
    # -------------------------------------------------------

    # 数据存储结构: { device_id: { caption: "xxx", probes: [ {id: xxx, caption: "xxx"} ] } }
    devices_map = {}

    # 正则: 匹配 INSERT INTO ... VALUES (...) 中的括号内容
    # 解释: 寻找 VALUES 后面括号里的内容
    values_pattern = re.compile(r"VALUES\s*\((.*?)\);", re.IGNORECASE | re.DOTALL)
    # 如果是一条语句插入多行 (VALUES (...), (...))，逻辑稍微复杂，这里假设标准单行或利用 csv 处理

    print(f"📂 正在扫描 '{input_directory}' 解析结构关系...")

    file_count = 0
    if not os.path.exists(input_directory):
        print(f"❌ 错误: 找不到文件夹 '{input_directory}'")
        return

    for root, dirs, files in os.walk(input_directory):
        for file in files:
            if file.endswith(".sql") or file.endswith(".txt"):
                file_count += 1
                file_path = os.path.join(root, file)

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
                                        "probes": [],
                                    }

                                # 添加传感器 (去重检查)
                                existing_probes = {
                                    p["id"] for p in devices_map[d_id]["probes"]
                                }
                                if p_id not in existing_probes:
                                    devices_map[d_id]["probes"].append(
                                        {"id": p_id, "caption": p_cap}
                                    )

                            except Exception:
                                # 解析某一行失败，通常是因为这不是数据行，跳过即可
                                continue

                except Exception as e:
                    print(f"⚠️ 读取文件 {file} 失败: {e}")

    # 转换为列表以便写入 YAML
    final_list = list(devices_map.values())

    # 统计
    total_devices = len(final_list)
    total_probes = sum(len(d["probes"]) for d in final_list)

    print(f"\n📊 解析完成: 找到 {total_devices} 个设备，包含 {total_probes} 个传感器。")

    # 写入 YAML
    yaml_data = {"devices": final_list}

    with open(output_filename, "w", encoding="utf-8") as f:
        # allow_unicode=True 确保中文名称正常显示
        yaml.dump(
            yaml_data, f, default_flow_style=False, sort_keys=False, allow_unicode=True
        )

    print(f"✅ 配置文件已生成: {output_filename}")
    print("   (请打开文件检查 generated format 是否正确)")


if __name__ == "__main__":
    extract_detailed_structure()
