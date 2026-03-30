"""
基金分析模块 - 包含基金分析、AI分析和报告保存
"""
import os
from datetime import datetime
from src.config import OUT_DIR, FUND_DIR
from src.data_manager import load_holdings
from src.stock_analyzer import analyze_stock, get_stock_recent_data

def build_fund_analysis_message(fund_code, holdings, stock_analyses):
    """构建基金分析消息"""
    seen_stocks = set()
    unique_holdings = []
    for stock in holdings:
        if stock['stock_code'] not in seen_stocks:
            seen_stocks.add(stock['stock_code'])
            unique_holdings.append(stock)
    
    holdings = unique_holdings[:10]
    
    message_parts = []
    message_parts.append(f"基金代码: {fund_code}\n")
    message_parts.append("=" * 50 + "\n")
    message_parts.append("持仓信息 (前10大持仓):\n")
    message_parts.append("-" * 50 + "\n")
    
    for i, stock in enumerate(holdings, 1):
        stock_code = stock['stock_code']
        stock_name = stock['stock_name']
        proportion = stock.get('proportion', 0)
        
        message_parts.append(f"{i}. {stock_name}({stock_code})")
        message_parts.append(f"  占净值比例: {proportion}%\n")
        
        analysis = "暂无分析数据"
        detail = {}
        for sa in stock_analyses:
            if sa['stock_code'] == stock_code:
                analysis = sa['analysis']
                detail = sa.get('detail', {})
                break
        
        message_parts.append(f"  技术分析: {analysis}\n")
        
        if detail:
            message_parts.append("  详细技术指标:\n")
            
            if 'macd' in detail:
                macd_data = detail['macd']
                message_parts.append(f"    MACD: DIF={macd_data.get('dif', 0):.4f}, DEA={macd_data.get('dea', 0):.4f}, MACD={macd_data.get('macd', 0):.4f}\n")
            
            if 'rsi' in detail:
                rsi = detail['rsi']
                rsi_status = "超买" if rsi > 70 else "超卖" if rsi < 30 else "正常"
                message_parts.append(f"    RSI({rsi:.2f}): {rsi_status}\n")
            
            if 'kdj' in detail:
                kdj = detail['kdj']
                message_parts.append(f"    KDJ: K={kdj.get('k', 0):.2f}, D={kdj.get('d', 0):.2f}, J={kdj.get('j', 0):.2f}\n")
            
            if 'bollinger' in detail:
                bb = detail['bollinger']
                message_parts.append(f"    布林带: 上轨={bb.get('upper', 0):.2f}, 中轨={bb.get('middle', 0):.2f}, 下轨={bb.get('lower', 0):.2f}, 位置={bb.get('position', '轨道内')}\n")
            
            if 'stats' in detail:
                stats = detail['stats']
                message_parts.append(f"    30日涨幅: {stats.get('price_change_30d', 0):.2f}%")
                message_parts.append(f"    波动率: {stats.get('volatility_30d', 0):.2f}%")
                message_parts.append(f"    平均成交量: {stats.get('avg_volume_30d', 0):,}")
                message_parts.append(f"    最新收盘价: {stats.get('latest_close', 0):.2f}\n")
        
        recent_data = get_stock_recent_data(stock_code, 30)
        if recent_data:
            message_parts.append("  近30天行情:")
            for data in recent_data[-10:]:
                trade_date = data.get('trade_date', '')
                close = data.get('close', 0)
                open_price = data.get('open', 0)
                high = data.get('high', 0)
                low = data.get('low', 0)
                change = data.get('pct_chg', 0)
                message_parts.append(f"    {trade_date}: 收{close:.2f} 开{open_price:.2f} 高{high:.2f} 低{low:.2f} 涨跌幅{change:.2f}%")
        
        message_parts.append("\n")
    
    return ''.join(message_parts)

def ai_analyze_fund(fund_code, message, max_retries=5):
    """AI分析基金（带重试机制）"""
    from api.ai.X1_http import get_answer
    import time
    import random
    
    prompt = """你是一位专业的基金投资顾问，为普通投资人提供投资建议。请根据提供的基金持仓信息和技术分析数据，给出该基金的投资建议和明日走势预测。

分析要求：
1. 根据MACD、RSI、KDJ、布林带等技术指标判断每只股票的趋势
   - MACD金叉：DIF线上穿DEA线，为买入信号，建议考虑加仓
   - MACD死叉：DIF线下穿DEA线，为卖出信号，建议考虑减仓
   - RSI>70：超买状态，可能回调
   - RSI<30：超卖状态，可能反弹
   - 多头排列：短期趋势向上，可持有观望
   - 空头排列：短期趋势向下，需谨慎

2. 结合近30天行情数据，分析股票短期走势

3. 预测明日可能走势：
   - 根据技术指标和近期走势，预测明日可能的涨跌方向
   - 分析可能影响明日走势的关键因素
   - 给出明日操作建议（开盘关注点、止损止盈位等）

4. 综合所有持仓股票的技术信号，给出该基金的整体操作建议：
   - 如果多数股票出现金叉/多头排列，建议加仓或持有
   - 如果多数股票出现死叉/空头排列，建议减仓或观望
   - 如果信号混杂，建议保持观望

5. 给出具体的投资建议，包括：
   - 整体仓位建议（加仓/持有/减仓/清仓）
   - 投资风险提示
   - 适合的投资者类型
   - 预期收益和风险水平

请用通俗易懂的语言，直接给出可操作的投资建议，避免使用专业术语，针对普通投资人的需求。重点关注明日走势预测，帮助投资人做好操作准备。"""
    
    messages = [
        {"role": "user", "content": f"{prompt}\n\n{message}"}
    ]
    
    for attempt in range(max_retries):
        try:
            print(f"尝试AI分析基金 {fund_code} (第{attempt + 1}次)...")
            result = get_answer(messages)
            if result and "AI分析功能未启用" not in result and "500 Server Error" not in result:
                print(f"基金 {fund_code} AI分析成功")
                return result
            else:
                print(f"基金 {fund_code} AI分析返回空结果或错误，尝试 {attempt + 1}/{max_retries}")
                if attempt < max_retries - 1:
                    # 随机延迟3-8秒，避免并发请求冲突
                    delay = random.uniform(3, 8)
                    print(f"等待 {delay:.1f} 秒后重试...")
                    time.sleep(delay)
        except Exception as e:
            print(f"基金 {fund_code} AI分析请求失败 (尝试 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                # 随机延迟5-10秒，等待API恢复
                delay = random.uniform(5, 10)
                print(f"等待 {delay:.1f} 秒后重试...")
                time.sleep(delay)
    
    print(f"基金 {fund_code} AI分析失败，已重试 {max_retries} 次")
    return f"AI分析功能暂时不可用，请稍后重试。错误信息：多次重试后仍无法连接到AI服务。"

def save_analysis_result(fund_code, fund_name, analysis_message, ai_result):
    """保存分析结果到文件"""
    today = datetime.now().strftime("%Y%m%d")
    fund_code_clean = fund_code.strip()
    
    if not fund_name:
        fund_name = fund_code_clean
    fund_name_clean = fund_name.replace(' ', '_')
    result_file = os.path.join(OUT_DIR, f"{fund_code_clean}_{fund_name_clean}_{today}.txt")
    
    with open(result_file, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write(f"基金分析报告\n")
        f.write(f"基金代码: {fund_code}\n")
        f.write(f"基金名称: {fund_name}\n")
        f.write(f"分析日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")
        
        f.write("【持仓信息】\n")
        f.write("-" * 60 + "\n")
        f.write(analysis_message)
        f.write("\n\n")
        
        f.write("【AI分析结论】\n")
        f.write("-" * 60 + "\n")
        f.write(ai_result)
        f.write("\n\n")
        
        f.write("=" * 60 + "\n")
        f.write("报告结束\n")
        f.write("=" * 60 + "\n")
    
    print(f"分析结果已保存到: {result_file}")
    return result_file

def analyze_single_fund_task(fund_info):
    """分析单个基金任务（用于多线程）"""
    fund_code = fund_info['fund_code']
    link_target = fund_info['link_target']
    target_fund_name = fund_info['target_fund_name']
    
    fund_code_clean = fund_code.strip()
    link_target_clean = link_target.strip()
    
    result = {
        'fund_code': fund_code_clean,
        'fund_name': '',
        'success': False,
        'error': None,
        'ai_result': None
    }
    
    try:
        print(f"\n{'='*50}")
        print(f"分析基金 {fund_code_clean}...")
        if target_fund_name and link_target_clean != fund_code_clean:
            print(f"目标基金: {target_fund_name}")
        print('='*50)
        
        # 使用 link_target 读取持仓数据
        fund_file = os.path.join(FUND_DIR, f"{link_target}.json")
        if not os.path.exists(fund_file):
            fund_file_clean = os.path.join(FUND_DIR, f"{link_target_clean}.json")
            if not os.path.exists(fund_file_clean):
                fund_file_with_space = os.path.join(FUND_DIR, f" {link_target_clean}.json")
                if os.path.exists(fund_file_with_space):
                    fund_file = fund_file_with_space
                else:
                    error_msg = f"基金持仓数据不存在: {link_target} 或 {link_target_clean}"
                    print(error_msg)
                    result['error'] = error_msg
                    return result
            else:
                fund_file = fund_file_clean
        
        with open(fund_file, 'r', encoding='utf-8') as f:
            fund_holdings = json.load(f)
        
        # 确保基金名称正确获取
        fund_name = target_fund_name if target_fund_name else (fund_holdings[0].get('fund_name', '') if (fund_holdings and len(fund_holdings) > 0) else '')
        
        if not fund_name:
            holdings = load_holdings()
            for item in holdings:
                if item['fund_code'].strip() == fund_code_clean:
                    fund_name = item.get('fund_name', '')
                    break
        
        if not fund_name:
            fund_name = fund_code_clean
        
        result['fund_name'] = fund_name
        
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
                "analysis": stock_analysis['analysis'],
                "detail": stock_analysis.get('detail', {})
            })
        
        print(f"\n构建分析消息...")
        analysis_message = build_fund_analysis_message(fund_code_clean, fund_holdings, stock_analyses)
        
        print(f"\n发送给AI分析...")
        print("-" * 50)
        ai_result = ai_analyze_fund(fund_code_clean, analysis_message)
        print("-" * 50)
        
        result['ai_result'] = ai_result
        
        if ai_result:
            save_analysis_result(fund_code_clean, fund_name, analysis_message, ai_result)
            result['success'] = True
        else:
            print("AI分析返回空结果")
            save_analysis_result(fund_code_clean, fund_name, analysis_message, "AI分析失败，返回空结果")
            result['error'] = "AI分析返回空结果"
        
    except Exception as e:
        error_msg = f"分析失败: {str(e)}"
        print(error_msg)
        result['error'] = error_msg
        
        # 尝试保存错误信息
        try:
            if 'fund_name' in result and result['fund_name']:
                save_analysis_result(fund_code_clean, result['fund_name'], "", f"分析过程中发生错误: {str(e)}")
        except:
            pass
    
    return result

# 导入json模块
import json
