import os
import yaml


def load_dotenv_file(env_path="common.env"):
    """读取简单的 env 文件，返回键值对字典。"""
    env_data = {}
    if not os.path.exists(env_path):
        return env_data

    with open(env_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()

            if (
                (value.startswith('"') and value.endswith('"'))
                or (value.startswith("'") and value.endswith("'"))
            ):
                value = value[1:-1]

            env_data[key] = value

    return env_data


def load_env_config():
    """优先读取 common.env，同时兼容旧版 .env。"""
    env_config = load_dotenv_file("common.env")
    if env_config:
        return env_config
    return load_dotenv_file(".env")


def to_list(value, default=None):
    """将逗号分隔字符串或列表解析为列表。"""
    if value is None or value == "":
        return [] if default is None else default

    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]

    return [item.strip() for item in str(value).split(",") if item.strip()]


def to_int(value, default=None):
    """将值转为整数，失败时返回默认值。"""
    if value is None or value == "":
        return default
    return int(value)


def to_bool(value, default=False):
    """将字符串配置解析为布尔值。"""
    if value is None or value == "":
        return default

    if isinstance(value, bool):
        return value

    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def load_yaml_config(config_path="config.yaml"):
    """读取 legacy config.yaml 配置。"""
    if not os.path.exists(config_path):
        return {}

    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_runtime_config():
    """优先读取 common.env 配置，同时兼容 legacy config.yaml。"""
    env_config = load_env_config()
    yaml_config = load_yaml_config()

    api_yaml = yaml_config.get("api", {})
    request_yaml = yaml_config.get("request", {})
    output_yaml = yaml_config.get("output", {})

    api_url = env_config.get("API_URL", api_yaml.get("url"))
    api_timeout = to_int(env_config.get("API_TIMEOUT"), api_yaml.get("timeout", 60))
    request_page_size = to_int(
        env_config.get("REQUEST_PAGE_SIZE"), request_yaml.get("page_size", 1000)
    )
    output_directory = env_config.get(
        "OUTPUT_DIRECTORY", output_yaml.get("directory", "bms_data_downloads")
    )
    output_verbose = to_bool(
        env_config.get("OUTPUT_VERBOSE"), output_yaml.get("verbose", True)
    )

    if not api_url:
        raise FileNotFoundError(
            "未找到运行配置。请在 common.env 中设置 API_URL，或提供 legacy config.yaml。"
        )

    return {
        "api": {
            "url": api_url,
            "timeout": api_timeout,
        },
        "request": {
            "page_size": request_page_size,
        },
        "output": {
            "directory": output_directory,
            "verbose": output_verbose,
        },
    }


def load_extract_config():
    """优先读取 common.env 配置，同时兼容 legacy config.yaml 的提取脚本配置。"""
    env_config = load_env_config()
    yaml_config = load_yaml_config()
    extract_yaml = yaml_config.get("extract", {})

    file_extensions = to_list(
        env_config.get("EXTRACT_SQL_FILE_EXTENSIONS"),
        extract_yaml.get("sql_file_extensions", [".sql", ".txt"]),
    )
    sql_files = to_list(
        env_config.get("EXTRACT_SQL_FILES"),
        extract_yaml.get("sql_files", []),
    )

    return {
        "sensor_source": env_config.get(
            "EXTRACT_SENSOR_SOURCE",
            extract_yaml.get("sensor_source", "sql_files"),
        ),
        "sql_directory": env_config.get(
            "EXTRACT_SQL_DIRECTORY",
            extract_yaml.get("sql_directory", "script_file"),
        ),
        "sql_file_extensions": file_extensions,
        "sql_files": sql_files,
        "input_directory": env_config.get(
            "EXTRACT_INPUT_DIRECTORY",
            extract_yaml.get("input_directory", "script_file"),
        ),
        "output_filename": env_config.get(
            "EXTRACT_OUTPUT_FILENAME",
            extract_yaml.get("output_filename", "sensors_detailed.yaml"),
        ),
        "idx_device_id": to_int(
            env_config.get("EXTRACT_DEVICE_ID_INDEX"),
            extract_yaml.get("idx_device_id", 0),
        ),
        "idx_device_caption": to_int(
            env_config.get("EXTRACT_DEVICE_CAPTION_INDEX"),
            extract_yaml.get("idx_device_caption", 1),
        ),
        "idx_probe_id": to_int(
            env_config.get("EXTRACT_PROBE_ID_INDEX"),
            extract_yaml.get("idx_probe_id", 2),
        ),
        "idx_probe_caption": to_int(
            env_config.get("EXTRACT_PROBE_CAPTION_INDEX"),
            extract_yaml.get("idx_probe_caption", 3),
        ),
    }
