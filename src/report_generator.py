"""
报告生成模块 - 包含总结报告生成
"""
import os
from datetime import datetime
from src.config import OUT_DIR
from api.ai.X1_http import get_answer

def build_summary_message(reports):
    """构建总结消息，发送给AI"""
    message_parts = []
    message_parts.append("请对以下基金分析报告进行总结:\n")
    message_parts.append("=" * 50 + "\n\n")
    
    for i, report in enumerate(reports, 1):
        message_parts.append(f"【基金 {i}】{report['fund_code']} - {report['fund_name']}\n")
        message_parts.append("-" * 50 + "\n")
        content = report['content']
        if "【AI分析结论】" in content:
            ai_part = content.split("【AI分析结论】")[-1]
            if "=" * 60 in ai_part:
                ai_part = ai_part.split("=" * 60)[0]
            message_parts.append(ai_part.strip())
        else:
            lines = content.split('\n')
            half_idx = len(lines) // 2
            message_parts.append('\n'.join(lines[half_idx:]))
        message_parts.append("\n\n")
    
    message_parts.append("=" * 50 + "\n")
    message_parts.append("\n请提供以下总结:\n")
    message_parts.append("1. 整体投资组合的健康状况评估\n")
    message_parts.append("2. 各基金的风险等级分类（高风险/中风险/低风险）\n")
    message_parts.append("3. 需要重点关注的基金及原因\n")
    message_parts.append("4. 整体调仓建议（加仓/减仓/持有）\n")
    message_parts.append("5. 行业分布分析和配置建议\n")
    
    return ''.join(message_parts)

def ai_summarize_reports(message):
    """调用AI接口进行总结分析"""
    prompt = """你是一位专业的投资顾问，为普通投资人提供投资组合分析和建议。请根据提供的多份基金分析报告，给出投资组合的整体总结和建议。

分析要求：
1. 评估基金的风险分散程度
2. 识别表现优秀和需要关注的基金
3. 给出整体资产配置建议
4. 指出可能存在的风险点
5. 提供具体的投资策略和操作建议

请用通俗易懂的语言，直接给出可操作的投资建议，避免使用专业术语，针对普通投资人的需求。

报告格式：
- 投资组合概览
- 各基金风险等级分类
- 重点关注基金分析
- 整体调仓建议
- 行业分布优化建议
- 风险预警清单

请确保建议具有实用性和可操作性，帮助投资人做出明智的投资决策。"""
    
    messages = [
        {"role": "user", "content": f"{prompt}\n\n{message}"}
    ]
    
    try:
        result = get_answer(messages)
        return result
    except Exception as e:
        print(f"AI总结请求失败: {e}")
        return None

def generate_summary_report():
    """读取所有基金分析报告，生成总结报告"""
    if not os.path.exists(OUT_DIR):
        print("报告目录不存在")
        return
    
    report_files = [f for f in os.listdir(OUT_DIR) if f.endswith('.txt') and '总结' not in f]
    
    if not report_files:
        print("没有找到任何基金分析报告")
        return
    
    print(f"找到 {len(report_files)} 份基金分析报告")
    
    all_reports = []
    for report_file in sorted(report_files):
        file_path = os.path.join(OUT_DIR, report_file)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                parts = report_file.replace('.txt', '').split('_')
                fund_code = parts[0] if parts else ''
                fund_name = parts[1] if len(parts) > 1 else ''
                date = parts[2] if len(parts) > 2 else ''
                
                all_reports.append({
                    'fund_code': fund_code,
                    'fund_name': fund_name,
                    'date': date,
                    'file_name': report_file,
                    'content': content
                })
        except Exception as e:
            print(f"读取报告 {report_file} 失败: {e}")
    
    if not all_reports:
        print("没有成功读取任何报告")
        return
    
    summary_message = build_summary_message(all_reports)
    
    print("\n发送给AI进行总结分析...")
    print("-" * 50)
    try:
        ai_summary = ai_summarize_reports(summary_message)
        print("-" * 50)
        
        if ai_summary:
            today = datetime.now().strftime("%Y%m%d")
            summary_file = os.path.join(OUT_DIR, f"总结报告_{today}.txt")
            
            with open(summary_file, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write("基金投资组合总结报告\n")
                f.write(f"生成日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")
                
                f.write("【分析基金列表】\n")
                f.write("-" * 60 + "\n")
                for report in all_reports:
                    f.write(f"• {report['fund_code']} - {report['fund_name']}\n")
                f.write("\n")
                
                f.write("【AI总结分析】\n")
                f.write("-" * 60 + "\n")
                f.write(ai_summary)
                f.write("\n\n")
                
                f.write("=" * 60 + "\n")
                f.write("报告结束\n")
                f.write("=" * 60 + "\n")
            
            print(f"\n总结报告已保存到: {summary_file}")
        else:
            print("AI总结返回空结果")
    except Exception as e:
        print(f"AI总结失败: {e}")
