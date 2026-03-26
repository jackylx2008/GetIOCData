# GetIOCDate-history-main

简要说明
- 这是一个用于批量从 BMS/API 下载传感器历史数据并导出为 CSV 的小工具集合。
- 主要脚本： `GetDate_complex.py`, `extract_structure_to_yaml.py`。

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

3. 编辑 `config.yaml` 和 运行 `extract_structure_to_yaml.py` 生成 `sensors_detailed.yaml`。

4. 运行（示例）：

```powershell

python GetDate_complex.py
```

注意事项
- 仓库中发现 `venv/`，请不要将虚拟环境提交到 Git（已在 `.gitignore` 中屏蔽）。

script_file 目录说明
- 仓库包含 `script_file/` 目录以保留目录结构，但目录内的脚本文件没有上传到本仓库。
- 这些脚本应从 `GetIOCDate-main` 仓库中的 `generate_scripts.py` 生成并在本地使用，详见 `script_file/README.md`。

维护者
- 如需协作或报告问题，请在仓库中打开 issue。
