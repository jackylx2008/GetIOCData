import requests
import yaml
import csv
import os
import time

# ==========================================
# 1. 基础工具函数
# ==========================================

def load_config():
    """读取 config.yaml 配置"""
    config_path = 'config.yaml'
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"❌ 找不到配置文件 {config_path}，请先创建。")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def load_sensors_detailed():
    """读取由提取脚本生成的 sensors_detailed.yaml"""
    sensor_path = 'sensors_detailed.yaml'
    if not os.path.exists(sensor_path):
        raise FileNotFoundError(f"❌ 找不到 {sensor_path}。请先运行 'extract_structure_to_yaml.py' 生成该文件。")
    
    with open(sensor_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
        # 返回设备列表结构
        return data.get('devices', [])

def sanitize_filename(name):
    """清理文件名，去除非法字符（如 / \ : * ? " < > |）"""
    if not name:
        return "unknown"
    # 只保留字母、数字、中文、下划线、空格、短横线
    return "".join([c for c in name if c.isalnum() or c in (' ', '-', '_')]).strip()

# ==========================================
# 2. 核心下载逻辑
# ==========================================

def download_single_sensor(device_info, probe_info, config, session):
    """
    下载单个传感器的所有历史数据
    :param device_info: 设备字典 {'id':..., 'caption':...}
    :param probe_info: 传感器字典 {'id':..., 'caption':...}
    :param config: 配置字典
    :param session: requests.Session 对象
    """
    
    # --- 1. 准备参数 ---
    d_id = device_info['id']
    d_cap = str(device_info['caption'])
    p_id = probe_info['id']
    p_cap = str(probe_info['caption'])
    
    url = config['api']['url']
    page_size = config['request']['page_size']
    timeout = config['api']['timeout']
    out_dir = config['output']['directory']
    verbose = config['output']['verbose']

    # --- 2. 构建文件名 ---
    # 格式示例: bms_data/[1号电池柜]_温度传感器_1750165026.csv
    safe_d_cap = sanitize_filename(d_cap)
    safe_p_cap = sanitize_filename(p_cap)
    filename = os.path.join(out_dir, f"[{safe_d_cap}]_{safe_p_cap}_{p_id}.csv")

    print(f"\n🚀 [任务启动] 设备: {d_cap} | 传感器: {p_cap} (ID: {p_id})")

    try:
        # --- 3. 打开文件准备写入 ---
        # encoding='utf-8-sig' 确保 Excel 打开不乱码
        with open(filename, mode='w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            
            # 写入表头：增加了设备名和传感器名列
            header = ["页码", "时间 (moment)", "设备名称", "传感器名称", "数值 (value)", "原始值 (rawValue)", "传感器ID"]
            writer.writerow(header)

            # 初始化分页变量
            current_page = 1
            total_pages = 1  # 初始假定有1页，请求后更新
            total_count = 0

            # --- 4. 分页循环 ---
            while current_page <= total_pages:
                # 构造 API 入参 
                payload = {
                    "monitor": p_id,        # 传感器ID
                    "startTime": "",        # 空表示查全部
                    "endTime": "",
                    "pageNum": current_page,
                    "pageSize": page_size
                }

                # 发送 POST 请求 
                response = session.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=timeout)

                if response.status_code == 200:
                    result = response.json()
                    
                    # 检查业务状态码 
                    if result.get("code") == 0:
                        data_block = result.get("data", {})
                        records = data_block.get("records", []) # 

                        # 如果是第一页，获取总页数信息
                        if current_page == 1:
                            total_pages = data_block.get("pages", 1) # 
                            server_total = data_block.get("total", 0)
                            if verbose:
                                print(f"   📊 数据总量: {server_total} 条，共 {total_pages} 页。")

                        # 写入数据
                        if records:
                            for item in records:
                                row = [
                                    current_page,
                                    item.get("moment"),   # 
                                    d_cap,                # 写入设备名，方便后续分析
                                    p_cap,                # 写入传感器名
                                    item.get("value"),    # 
                                    item.get("rawValue"), # 
                                    item.get("monitor")
                                ]
                                writer.writerow(row)
                                total_count += 1
                            
                            # 打印进度 (每5页或最后一页打印)
                            if verbose and (current_page % 5 == 0 or current_page == total_pages):
                                print(f"   ⏳ 进度: {current_page}/{total_pages} 页 (已保存 {total_count} 条)")
                        else:
                            # 某些情况下 total_pages 可能计算有误，如果没数据了就提前退出
                            if current_page > 1:
                                print(f"   ⚠️ 第 {current_page} 页无数据返回，提前结束。")
                            else:
                                print(f"   ⚠️ 该传感器无历史数据。")
                            break
                        
                        # 翻页
                        current_page += 1
                    else:
                        print(f"   ❌ 业务报错: {result.get('msg')}")
                        break
                else:
                    print(f"   ❌ HTTP 请求失败: {response.status_code}")
                    break
            
            if total_count > 0:
                print(f"   ✅ 完成！已保存至: {filename}")

    except requests.exceptions.ConnectionError:
        print(f"   ❌ 连接失败: 无法连接到服务器 {url}，请检查内网连接。")
    except Exception as e:
        print(f"   ❌ 发生异常: {e}")

# ==========================================
# 3. 主入口
# ==========================================

def main():
    print("=== BMS 历史数据批量下载工具 ===")
    
    # 1. 加载配置
    try:
        config = load_config()
        # 强制将 main1.py 的输出目录改为 "bms_data_detailed" (或者任何你想要的名字)
        config['output']['directory'] = "bms_data_detailed" 
        # ===============================================
        devices_list = load_sensors_detailed()
    except Exception as e:
        print(f"程序终止: {e}")
        return

    # 2. 创建输出目录
    out_dir = config['output']['directory']
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)
        print(f"📂 创建保存目录: {out_dir}")

    total_devices = len(devices_list)
    print(f"📋 读取到 {total_devices} 个设备，准备开始批量下载...")
    print(f"⚙️  每页大小: {config['request']['page_size']}")


    # 新增：收集无历史数据的设备和传感器
    no_history_list = []


    with requests.Session() as session:
        for i, device in enumerate(devices_list, 1):
            d_caption = device.get('caption', 'Unknown Device')
            probes = device.get('probes', [])
            print(f"\n[{i}/{total_devices}] 正在处理设备: {d_caption} (含 {len(probes)} 个传感器)...")
            for probe in probes:
                # 先下载数据
                download_single_sensor(device, probe, config, session)
                time.sleep(0.1)
                # 再判断文件内容
                safe_d_cap = sanitize_filename(d_caption)
                safe_p_cap = sanitize_filename(probe.get('caption', ''))
                p_id = probe.get('id')
                filename = os.path.join(config['output']['directory'], f"[{safe_d_cap}]_{safe_p_cap}_{p_id}.csv")
                if os.path.exists(filename):
                    with open(filename, 'r', encoding='utf-8-sig') as f:
                        lines = f.readlines()
                        if len(lines) <= 1:
                            no_history_list.append({
                                'device': d_caption,
                                'sensor': probe.get('caption', ''),
                                'sensor_id': p_id
                            })
                else:
                    no_history_list.append({
                        'device': d_caption,
                        'sensor': probe.get('caption', ''),
                        'sensor_id': p_id
                    })

    # 导出无历史数据的设备及传感器列表
    if no_history_list:
        out_csv = '无历史数据设备传感器列表.csv'
        with open(out_csv, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['设备名称', '传感器名称', '传感器ID'])
            for item in no_history_list:
                writer.writerow([item['device'], item['sensor'], item['sensor_id']])
        print(f"\n📄 已导出无历史数据设备及传感器列表：{out_csv}")
    else:
        print("\n✅ 所有设备传感器均有历史数据！")

    print("\n🎉🎉🎉 所有任务全部完成！")

if __name__ == "__main__":
    main()