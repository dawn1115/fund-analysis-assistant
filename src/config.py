"""
配置文件 - 包含所有配置和常量
"""
import os

# 数据目录
DATA_DIR = "c:/Users/jinch/Desktop/project/基金/data"
HOLDINGS_DIR = os.path.join(DATA_DIR, "持仓")
FUND_DIR = os.path.join(DATA_DIR, "基金")
STOCK_DIR = os.path.join(DATA_DIR, "股票")
OUT_DIR = "c:/Users/jinch/Desktop/project/基金/out"

# 确保目录存在
for dir_path in [HOLDINGS_DIR, FUND_DIR, STOCK_DIR, OUT_DIR]:
    os.makedirs(dir_path, exist_ok=True)
