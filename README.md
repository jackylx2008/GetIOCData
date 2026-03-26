# GetIOCDate-history-main

简要说明
- 这是一个用于批量从 BMS/API 下载传感器历史数据并导出为 CSV 的小工具集合。
- 主要脚本： `GetData.py`, `extract_structure_to_yaml.py`。

快速开始
1. 创建并激活虚拟环境（Windows PowerShell）：

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. 安装依赖：

```powershell
pip install -r requirements.txt
```

3. 按需修改 `common.env` 中的 API 和输出配置。

4. 运行 `extract_structure_to_yaml.py` 生成 `sensors_detailed.yaml`。

5. 运行（示例）：

```powershell
python GetData.py
```

日志说明
- 项目已接入 `logging_config.py`。
- 运行脚本时会同时输出控制台日志，并按脚本名写入 `logs/` 目录，例如 `logs/GetData.log`、`logs/extract_structure_to_yaml.log`。

配置说明
- 项目现在优先从 `common.env` 读取运行配置。
- `config.yaml` 仍可作为兼容旧版本的兜底配置来源，但推荐逐步迁移到 `common.env`。
- `common.env` 中支持的配置项：
  - `API_URL`
  - `API_TIMEOUT`
  - `REQUEST_PAGE_SIZE`
  - `OUTPUT_DIRECTORY`
  - `OUTPUT_VERBOSE`
  - `EXTRACT_SENSOR_SOURCE`
  - `EXTRACT_SQL_DIRECTORY`
  - `EXTRACT_SQL_FILE_EXTENSIONS`
  - `EXTRACT_SQL_FILES`
  - `EXTRACT_INPUT_DIRECTORY`
  - `EXTRACT_OUTPUT_FILENAME`
  - `EXTRACT_DEVICE_ID_INDEX`
  - `EXTRACT_DEVICE_CAPTION_INDEX`
  - `EXTRACT_PROBE_ID_INDEX`
  - `EXTRACT_PROBE_CAPTION_INDEX`

提取配置补充
- 可通过 `EXTRACT_SENSOR_SOURCE=sql_files` 指定从 `script_file/` 下的 SQL 脚本读取传感器信息。
- 可通过 `EXTRACT_SQL_DIRECTORY` 指定 SQL 脚本目录。
- 可通过 `EXTRACT_SQL_FILE_EXTENSIONS` 指定需要扫描的文件扩展名，多个值用英文逗号分隔，例如 `.sql,.txt`。
- 可通过 `EXTRACT_SQL_FILES` 指定具体读取哪些 SQL 文件，支持文件名或相对 `script_file/` 的路径，多个值用英文逗号分隔。

注意事项
- 仓库中发现 `venv/`，请不要将虚拟环境提交到 Git（已在 `.gitignore` 中屏蔽）。

script_file 目录说明
- 仓库包含 `script_file/` 目录以保留目录结构，但目录内的脚本文件没有上传到本仓库。
- 这些脚本应从 `GetIOCDate-main` 仓库中的 `generate_scripts.py` 生成并在本地使用，详见 `script_file/README.md`。

维护者
- 如需协作或报告问题，请在仓库中打开 issue。
