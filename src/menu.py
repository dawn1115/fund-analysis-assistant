"""
菜单功能模块 - 包含添加、删除、刷新持仓等功能
"""
import os
from src.config import OUT_DIR, STOCK_DIR
from src.data_manager import (
    load_holdings, save_holdings, get_fund_holdings, 
    save_fund_holdings, load_fund_holdings
)
from src.utils import find_similar_fund
from src.fund_analyzer import (
    build_fund_analysis_message, ai_analyze_fund, 
    save_analysis_result, analyze_single_fund_task
)
from src.stock_analyzer import analyze_stock
from src.report_generator import generate_summary_report
import concurrent.futures

def show_holdings():
    """查看持仓"""
    holdings = load_holdings()
    print("\n当前持仓:")
    for i, item in enumerate(holdings):
        fund_code = item['fund_code']
        fund_name = item.get('fund_name', '')
        fund_type = item.get('fund_type', '公募基金')
        link_target = item.get('link_target', fund_code)
        target_fund_name = item.get('target_fund_name', '')
        is_linked = item.get('is_linked', False)
        share_type = item.get('share_type', 'A类')
        status = item.get('status', 'active')
        
        type_info = f"[{fund_type}]"
        share_info = f"({share_type})"
        status_info = f"[{status}]" if status != 'active' else ""
        
        if is_linked and link_target != fund_code:
            link_info = f" -> 目标: {target_fund_name}({link_target})"
        else:
            link_info = ""
        
        print(f"{i+1}. 基金代码: {fund_code}, 基金名称: {fund_name} {share_info} {type_info} {status_info}{link_info}")

def add_holdings():
    """添加持仓"""
    fund_code = input("请输入基金代码: ")
    
    holdings = load_holdings()
    for item in holdings:
        if item['fund_code'] == fund_code:
            print(f"基金 {fund_code} 已存在")
            return
    
    print(f"正在获取基金 {fund_code} 的信息...")
    
    try:
        fund_holdings = get_fund_holdings(fund_code)
        
        if fund_holdings:
            fund_name = fund_holdings[0].get('fund_name', '')
            print(f"基金名称: {fund_name}")
            
            is_link_fund = False
            link_target = fund_code
            target_fund_name = fund_name
            
            similar_fund = find_similar_fund(holdings, fund_name)
            if similar_fund:
                print(f"\n检测到同类基金: {similar_fund['fund_code']} - {similar_fund['fund_name']}")
                response = input("是否将此基金链接到该同类基金? (y/n): ")
                if response.lower() == 'y':
                    is_link_fund = True
                    link_target = similar_fund['link_target']
                    target_fund_name = similar_fund['target_fund_name']
                    print(f"已设置为链接基金，目标: {target_fund_name}({link_target})")
            
            if not is_link_fund:
                save_fund_holdings(fund_code, fund_holdings)
            else:
                target_holdings = get_fund_holdings(link_target)
                if target_holdings:
                    save_fund_holdings(link_target, target_holdings)
            
            holdings.append({
                "fund_code": fund_code,
                "fund_name": fund_name,
                "fund_type": "公募基金",
                "link_target": link_target,
                "target_fund_name": target_fund_name,
                "is_linked": is_link_fund,
                "share_type": "A类" if "A" in fund_name else "C类" if "C" in fund_name else "其他",
                "status": "active"
            })
            save_holdings(holdings)
            print(f"基金 {fund_code} 添加成功")
        else:
            print(f"无法获取基金 {fund_code} 的信息，请检查代码是否正确")
    except Exception as e:
        error_msg = str(e)
        if "持仓数据为空" in error_msg:
            print(f"基金 {fund_code} 持仓数据为空，判断为链接基金")
            is_link_fund = True
            link_target = fund_code
            target_fund_name = f"{fund_code}目标基金"
            
            linked_code = input("请输入链接目标基金代码: ")
            
            try:
                target_holdings = get_fund_holdings(linked_code)
                if target_holdings:
                    link_target = linked_code
                    target_fund_name = target_holdings[0].get('fund_name', f"{linked_code}目标基金")
                    print(f"已设置为链接基金，目标: {target_fund_name}({link_target})")
                    
                    save_fund_holdings(link_target, target_holdings)
                    
                    holdings.append({
                        "fund_code": fund_code,
                        "fund_name": f"{fund_code}链接基金",
                        "fund_type": "链接基金",
                        "link_target": link_target,
                        "target_fund_name": target_fund_name,
                        "is_linked": True,
                        "share_type": "链接份额",
                        "status": "active"
                    })
                    save_holdings(holdings)
                    print(f"基金 {fund_code} 已作为链接基金添加成功")
                else:
                    print(f"目标基金 {linked_code} 也无法获取持仓数据，添加失败")
            except Exception as e:
                print(f"设置链接基金失败: {e}")
        elif "LINKED:" in error_msg:
            linked_code = error_msg.split(":")[1]
            print(f"检测到链接基金，{fund_code} 链接到 {linked_code}")
            print("请先添加目标基金，然后再添加此链接基金")
        else:
            print(f"添加基金失败: {e}")

def delete_holdings():
    """删除持仓"""
    show_holdings()
    fund_code = input("请输入要删除的基金代码: ")
    
    holdings = load_holdings()
    new_holdings = [item for item in holdings if item['fund_code'] != fund_code]
    
    if len(new_holdings) < len(holdings):
        save_holdings(new_holdings)
        print(f"基金 {fund_code} 已删除")
    else:
        print(f"基金 {fund_code} 不存在")

def refresh_holdings():
    """刷新持仓"""
    print("\n刷新持仓数据...")
    holdings = load_holdings()
    
    for item in holdings:
        fund_code = item['fund_code']
        link_target = item.get('link_target', fund_code)
        target_code = link_target if link_target else fund_code
        
        print(f"\n刷新基金 {fund_code} (目标: {target_code})...")
        fund_holdings = get_fund_holdings(target_code)
        
        if fund_holdings:
            save_fund_holdings(target_code, fund_holdings)
            
            fund_name = fund_holdings[0].get('fund_name', '')
            if fund_name and not item.get('fund_name'):
                item['fund_name'] = fund_name
                item['target_fund_name'] = fund_name
        else:
            print(f"  警告: 基金 {target_code} 持仓数据为空")
    
    save_holdings(holdings)
    print("\n持仓数据刷新完成")

def analyze_single_fund():
    """分析单个基金"""
    fund_code = input("请输入要分析的基金代码: ")
    fund_code_clean = fund_code.strip()
    
    holdings = load_holdings()
    link_target = fund_code_clean
    target_fund_name = ""
    
    for item in holdings:
        if item['fund_code'] == fund_code_clean:
            link_target = item.get('link_target', fund_code_clean)
            target_fund_name = item.get('target_fund_name', '')
            break
    
    link_target_clean = link_target.strip()
    
    print(f"\n{'='*50}")
    print(f"分析基金 {fund_code_clean}...")
    if target_fund_name and target_fund_name != item.get('fund_name', ''):
        print(f"目标基金: {target_fund_name}")
    print('='*50)
    
    fund_holdings = load_fund_holdings(link_target_clean)
    if not fund_holdings:
        print(f"基金持仓数据不存在，请先刷新持仓")
        return
    
    fund_name = target_fund_name if target_fund_name else (fund_holdings[0].get('fund_name', '') if fund_holdings else '')
    
    if fund_name:
        print(f"基金名称: {fund_name}")
    
    print(f"基金持仓: {len(fund_holdings)} 只股票")
    
    stock_analyses = []
    for stock in fund_holdings:
        stock_code = stock['stock_code']
        stock_name = stock['stock_name']
        print(f"  分析股票: {stock_name}({stock_code})")
        
        stock_analysis = analyze_stock(stock_code)
        stock_analyses.append({
            "stock_code": stock_code,
            "stock_name": stock_name,
            "proportion": stock['proportion'],
            "analysis": stock_analysis['analysis']
        })
    
    print(f"\n构建分析消息...")
    analysis_message = build_fund_analysis_message(fund_code_clean, fund_holdings, stock_analyses)
    
    print(f"\n发送给AI分析...")
    print("-" * 50)
    try:
        ai_result = ai_analyze_fund(fund_code_clean, analysis_message)
        print("-" * 50)
        
        if ai_result:
            save_analysis_result(fund_code_clean, fund_name, analysis_message, ai_result)
        else:
            print("AI分析返回空结果")
            save_analysis_result(fund_code_clean, fund_name, analysis_message, "AI分析失败，返回空结果")
    except Exception as e:
        print(f"AI分析失败: {e}")
        save_analysis_result(fund_code_clean, fund_name, analysis_message, f"AI分析失败: {str(e)}")

def analyze_funds():
    """分析所有基金（多线程版本）"""
    if os.path.exists(OUT_DIR):
        for item in os.listdir(OUT_DIR):
            item_path = os.path.join(OUT_DIR, item)
            if os.path.isfile(item_path):
                os.remove(item_path)
        print(f"已清空分析报告目录: {OUT_DIR}")
    
    holdings = load_holdings()
    
    funds_to_analyze = []
    
    for item in holdings:
        fund_code = item['fund_code']
        link_target = item.get('link_target', fund_code)
        target_fund_name = item.get('target_fund_name', '')
        
        fund_code_clean = fund_code.strip()
        
        funds_to_analyze.append({
            'fund_code': fund_code_clean,
            'link_target': link_target,
            'target_fund_name': target_fund_name
        })
    
    print(f"\n开始并发分析 {len(funds_to_analyze)} 只基金...")
    
    # 统计结果
    success_count = 0
    failure_count = 0
    results = []
    
    # 根据用户提供的AI并发量设置，但为避免API限流，限制为较小值
    max_workers = min(2, len(funds_to_analyze))
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_fund = {executor.submit(analyze_single_fund_task, fund_info): fund_info for fund_info in funds_to_analyze}
        
        for future in concurrent.futures.as_completed(future_to_fund):
            fund_info = future_to_fund[future]
            fund_code = fund_info['fund_code']
            fund_code_clean = fund_code.strip()
            
            try:
                result = future.result()
                results.append(result)
                
                if result.get('success', False):
                    success_count += 1
                    fund_name = result.get('fund_name', '')
                    print(f"✅ 基金 {fund_code_clean}({fund_name}) 分析完成")
                else:
                    failure_count += 1
                    error_msg = result.get('error', '未知错误')
                    fund_name = result.get('fund_name', '')
                    print(f"❌ 基金 {fund_code_clean}({fund_name}) 分析失败: {error_msg}")
            except Exception as e:
                failure_count += 1
                print(f"❌ 基金 {fund_code_clean} 分析任务异常: {e}")
    
    # 输出统计信息
    print(f"\n{'='*50}")
    print("分析完成统计:")
    print(f"  总计: {len(funds_to_analyze)} 只基金")
    print(f"  成功: {success_count} 只")
    print(f"  失败: {failure_count} 只")
    print('='*50)
    
    # 生成总结报告
    print("正在生成所有基金的总结报告...")
    print('='*50)
    try:
        generate_summary_report()
    except Exception as e:
        print(f"生成总结报告失败: {e}")
    
    # 分析完成后直接退出程序
    import sys
    print("\n分析完成，程序即将退出...")
    sys.exit(0)

def clean_old_data():
    """清理旧数据"""
    print("\n清理旧数据...")
    
    if not os.path.exists(STOCK_DIR):
        print("股票数据目录不存在")
        return
    
    for stock_code in os.listdir(STOCK_DIR):
        stock_dir = os.path.join(STOCK_DIR, stock_code)
        if not os.path.isdir(stock_dir):
            continue
        
        print(f"\n清理股票 {stock_code} 数据...")
        
        files = os.listdir(stock_dir)
        
        data_files = [f for f in files if f.startswith('stock_data_') and f.endswith('.csv')]
        report_files = [f for f in files if f.startswith('analysis_report_') and f.endswith('.json')]
        
        if len(data_files) > 7:
            data_files.sort()
            for f in data_files[:-7]:
                file_path = os.path.join(stock_dir, f)
                os.remove(file_path)
                print(f"  删除旧数据文件: {f}")
        
        if len(report_files) > 30:
            report_files.sort()
            for f in report_files[:-30]:
                file_path = os.path.join(stock_dir, f)
                os.remove(file_path)
                print(f"  删除旧报告文件: {f}")
    
    print("\n数据清理完成")
