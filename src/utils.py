"""
工具函数模块 - 包含通用工具函数
"""
import os
import re
from src.config import DATA_DIR

# 加载Tushare密钥
def load_tushare_key():
    """加载Tushare API密钥"""
    import tushare as ts
    key_file = os.path.join(DATA_DIR, "key", "tushare_key.txt")
    if os.path.exists(key_file):
        with open(key_file, 'r', encoding='utf-8') as f:
            key = f.read().strip()
            if key:
                try:
                    pro = ts.pro_api(key)
                    print(f"Tushare API密钥已加载: {key[:10]}...")
                    return pro
                except Exception as e:
                    print(f"Tushare API初始化失败: {e}")
                    return None
    print("警告: Tushare API密钥未配置或为空")
    return None

# 初始化Tushare API
import tushare as ts
_pro = None

def get_pro():
    """获取Tushare API实例（延迟初始化）"""
    global _pro
    if _pro is None:
        _pro = load_tushare_key()
    return _pro

def find_similar_fund(holdings, fund_name):
    """查找相似基金（用于链接基金检测）"""
    # 提取基金名称中的关键词（去掉A类/C类/人民币等后缀）
    base_name = re.sub(r'(A类|B类|C类|D类|E类|F类|人民币|美元|港币|QDII|LOF|ETF|发起式|混合|股票|债券).*$', '', fund_name).strip()
    
    for item in holdings:
        existing_name = item.get('fund_name', '')
        existing_base = re.sub(r'(A类|B类|C类|D类|E类|F类|人民币|美元|港币|QDII|LOF|ETF|发起式|混合|股票|债券).*$', '', existing_name).strip()
        if existing_base == base_name and item['fund_code'] != fund_name:
            return item
    return None
