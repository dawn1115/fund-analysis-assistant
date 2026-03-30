import sys
import os
sys.path.append(os.getcwd())
from api.fund_api import FundAPI
import akshare as ak

api = FundAPI()
funds = ['515450', '008163']

print('=== 基金基本信息与持仓对比 ===')
for code in funds:
    print(f'\n获取基金 {code} 的数据...')
    try:
        summary = api.get_fund_summary(code)
        print(f"基金名称: {summary.get('name', '')}")
        print(f"最新净值: {summary.get('net_value', '')}")
        print(f"更新时间: {summary.get('update_time', '')}")
        
        holdings = summary.get('holdings', [])
        print(f"持仓数量: {len(holdings)}")
        if holdings:
            print('前五大持仓:')
            for h in holdings[:5]:
                print(f"  - {h.get('stock_name', '')} ({h.get('stock_code', '')}): {h.get('proportion', '')}%")
    except Exception as e:
        print(f'获取失败: {e}')

# Compare their historical performance if possible
print('\n=== 基金历史表现对比 ===')
try:
    df1 = ak.fund_open_fund_info_em(symbol="515450", indicator="单位净值走势")
    df2 = ak.fund_open_fund_info_em(symbol="008163", indicator="单位净值走势")
    print(f"515450 最新净值 ({df1.iloc[-1]['净值日期']}): {df1.iloc[-1]['单位净值']}")
    print(f"008163 最新净值 ({df2.iloc[-1]['净值日期']}): {df2.iloc[-1]['单位净值']}")
except Exception as e:
    print(f"历史数据获取失败: {e}")
