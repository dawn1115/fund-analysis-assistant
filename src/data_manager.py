"""
数据管理模块 - 包含持仓数据和基金数据的加载和保存
"""
import os
import json
from src.config import HOLDINGS_DIR, FUND_DIR

# 加载持仓数据
def load_holdings():
    """加载持仓数据，支持新旧结构"""
    holdings_file = os.path.join(HOLDINGS_DIR, "holdings.json")
    if os.path.exists(holdings_file):
        with open(holdings_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            holdings = []
            
            # 检查是否为新结构
            if 'funds' in data:
                # 新结构：按份额展开
                for fund in data['funds']:
                    for share in fund['shares']:
                        holdings.append({
                            "fund_code": share['share_code'],
                            "fund_name": share['share_name'],
                            "fund_type": fund['fund_type'],
                            "link_target": fund['fund_code'],
                            "target_fund_name": fund['fund_name'],
                            "is_linked": share['share_code'] != fund['fund_code'],
                            "share_type": share['share_type'],
                            "status": fund['status']
                        })
            else:
                # 旧结构
                for item in data:
                    if 'link_info' in item:
                        holdings.append({
                            "fund_code": item["fund_code"],
                            "fund_name": item.get("fund_name", ""),
                            "fund_type": item.get("fund_type", "公募基金"),
                            "link_target": item["link_info"].get("link_target", item["fund_code"]),
                            "target_fund_name": item["link_info"].get("target_fund_name", ""),
                            "is_linked": item["link_info"].get("is_linked", False),
                            "status": item.get("status", "active")
                        })
                    else:
                        holdings.append({
                            "fund_code": item["fund_code"],
                            "fund_name": item.get("fund_name", ""),
                            "link_target": item.get("link_target", item["fund_code"]),
                            "target_fund_name": item.get("target_fund_name", ""),
                            "is_linked": item.get("link_target", item["fund_code"]) != item["fund_code"],
                            "fund_type": "公募基金",
                            "status": "active"
                        })
            return holdings
    return []

# 保存持仓数据
def save_holdings(holdings):
    """保存持仓数据到新结构"""
    holdings_file = os.path.join(HOLDINGS_DIR, "holdings.json")
    
    # 按目标基金分组
    fund_groups = {}
    
    for item in holdings:
        target_fund_code = item.get("link_target", item["fund_code"])
        
        if target_fund_code not in fund_groups:
            fund_groups[target_fund_code] = {
                "fund_code": target_fund_code,
                "fund_name": item.get("target_fund_name", item.get("fund_name", "")),
                "fund_type": item.get("fund_type", "公募基金"),
                "status": item.get("status", "active"),
                "shares": []
            }
        
        fund_groups[target_fund_code]["shares"].append({
            "share_code": item["fund_code"],
            "share_name": item["fund_name"],
            "share_type": item.get("share_type", "A类")
        })
    
    data_to_save = {"funds": list(fund_groups.values())}
    
    with open(holdings_file, 'w', encoding='utf-8') as f:
        json.dump(data_to_save, f, ensure_ascii=False, indent=2)

# 获取基金持仓（从网络）
def get_fund_holdings(fund_code):
    """从天天基金网获取基金持仓"""
    from api.fund_api import FundAPI
    api = FundAPI()
    return api.get_fund_holdings_from_web(fund_code)

# 保存基金持仓数据
def save_fund_holdings(fund_code, holdings):
    """保存基金持仓数据到本地文件"""
    fund_file = os.path.join(FUND_DIR, f"{fund_code}.json")
    with open(fund_file, 'w', encoding='utf-8') as f:
        json.dump(holdings, f, ensure_ascii=False, indent=2)
    print(f"基金 {fund_code} 持仓数据已保存")

# 加载基金持仓数据
def load_fund_holdings(fund_code):
    """加载基金持仓数据，支持多种文件名格式"""
    # 尝试多种文件名格式
    possible_files = [
        os.path.join(FUND_DIR, f"{fund_code}.json"),
        os.path.join(FUND_DIR, f"{fund_code.strip()}.json"),
        os.path.join(FUND_DIR, f" {fund_code.strip()}.json"),
    ]
    
    for fund_file in possible_files:
        if os.path.exists(fund_file):
            with open(fund_file, 'r', encoding='utf-8') as f:
                return json.load(f)
    
    return None
