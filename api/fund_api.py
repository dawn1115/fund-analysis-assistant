import requests
import json
import csv
import os
import re
from datetime import datetime
from typing import Dict, List, Optional
import tushare as ts


class FundAPI:
    """Tushare基金API工具类"""
    
    def __init__(self):
        self.pro = None
        self._init_tushare()
        
    def _init_tushare(self):
        """初始化tushare接口"""
        try:
            # 读取tushare key
            key_file = os.path.join("c:/Users/jinch/Desktop/project/基金/data/key", "tushare_key.txt")
            if os.path.exists(key_file):
                with open(key_file, 'r', encoding='utf-8') as f:
                    key = f.read().strip()
                if key:
                    self.pro = ts.pro_api(key)
                    print("Tushare接口初始化成功")
                else:
                    print("Tushare key为空")
            else:
                print("Tushare key文件不存在")
        except Exception as e:
            print(f"Tushare接口初始化失败: {e}")
    
    def get_fund_realtime_data(self, fund_code: str) -> Optional[Dict]:
        """
        获取基金实时数据
        
        Args:
            fund_code: 基金代码
            
        Returns:
            基金数据字典，包含：
            - code: 基金代码
            - name: 基金名称
            - net_value: 最新净值
            - estimate_value: 实时估值
            - change_percent: 涨跌幅
            - update_time: 更新时间
        """
        try:
            if not self.pro:
                self._init_tushare()
                if not self.pro:
                    return None
            
            # 构建tushare基金代码（需要加上交易所后缀）
            ts_code = self._get_ts_code(fund_code)
            
            # 获取基金净值数据
            df = self.pro.fund_nav(ts_code=ts_code, limit=1)
            if not df.empty:
                data = df.iloc[0]
                return {
                    'code': fund_code,
                    'name': data.get('name', ''),
                    'net_value': float(data.get('unit_nav', 0)),
                    'estimate_value': float(data.get('unit_nav', 0)),  # tushare没有实时估值
                    'change_percent': float(data.get('adj_nav', 0)),
                    'update_time': data.get('nav_date', ''),
                    'date': data.get('nav_date', '')
                }
            return None
        except Exception as e:
            print(f"获取基金 {fund_code} 数据失败: {e}")
            return None
    
    def get_fund_holdings_from_web(self, fund_code: str) -> List[Dict]:
        """
        从天天基金网获取基金持仓数据
        
        Args:
            fund_code: 基金代码
            
        Returns:
            持仓列表，每个元素包含：
            - stock_code: 股票代码
            - stock_name: 股票名称
            - proportion: 占净值比例
            - fund_name: 基金名称
        """
        # 所有基金都从天天基金获取
        return self._get_holdings_from_eastmoney(fund_code)
    
    def _get_holdings_from_eastmoney(self, fund_code: str) -> List[Dict]:
        """
        从天天基金网获取基金持仓数据
        
        Args:
            fund_code: 基金代码
            
        Returns:
            持仓列表，每个元素包含：
            - stock_code: 股票代码
            - stock_name: 股票名称
            - proportion: 占净值比例
            - fund_name: 基金名称
        """
        try:
            # 使用天天基金API获取基金持仓数据
            # API地址：http://fundf10.eastmoney.com/FundArchivesDatas.aspx
            url = "http://fundf10.eastmoney.com/FundArchivesDatas.aspx"
            params = {
                'type': 'jjcc',
                'code': fund_code,
                'topline': '10',
                'year': '',
                'month': '',
                'rt': str(int(datetime.now().timestamp() * 1000))
            }
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Referer": f"http://fundf10.eastmoney.com/ccmx_{fund_code}.html"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=15)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                print(f"获取基金 {fund_code} 持仓失败，HTTP状态码: {response.status_code}")
                raise Exception(f"HTTP错误: {response.status_code}")
            
            html = response.text
            
            # 检测是否为链接基金
            if '链接' in html and '转至' in html:
                link_pattern = re.compile(r"转至<a[^>]*href=['\"]([^'\"]+)['\"][^>]*>(\d{6})</a>")
                link_match = link_pattern.search(html)
                if link_match:
                    link_url = link_match.group(1)
                    linked_code = link_match.group(2)
                    print(f"检测到链接基金，{fund_code} 链接到 {linked_code}")
                    raise Exception(f"LINKED:{linked_code}")
            
            # 提取基金名称
            fund_name = ""
            fund_name_pattern = re.compile(r"<a[^>]*title='([^']+)'.*?>.*?" + fund_code + r".*?</a>")
            fund_name_match = fund_name_pattern.search(html)
            if fund_name_match:
                fund_name = fund_name_match.group(1)
            
            if 'content:"' in html:
                start = html.find('content:"') + len('content:"')
                end_marker = '", arryear:'
                end = html.find(end_marker, start)
                if end == -1:
                    end_marker = '",arryear:'
                    end = html.find(end_marker, start)
                
                if end == -1:
                    raise Exception("找不到持仓数据结束标记")
                
                content = html[start:end]
            else:
                raise Exception("找不到持仓数据content")
            
            # 解析HTML表格
            # 格式：<tr><td>序号</td><td><a>股票代码</a></td><td><a>股票名称</a></td>...<td>比例%</td>...</tr>
            holdings = []
            
            # 使用正则表达式提取股票信息
            # 匹配模式：<tr>...</tr>中的股票代码、名称、比例
            row_pattern = re.compile(r'<tr[^>]*>.*?</tr>', re.DOTALL)
            rows = row_pattern.findall(content)
            
            for row in rows:
                cell_pattern = re.compile(r'<td[^>]*>(.*?)</td>', re.DOTALL)
                cells = cell_pattern.findall(row)
                
                if len(cells) >= 7:
                    try:
                        def clean_html(text):
                            text = re.sub(r'<[^>]+>', '', text)
                            text = text.replace('&nbsp;', ' ').strip()
                            return text
                        
                        stock_code = clean_html(cells[1])
                        stock_name = clean_html(cells[2])
                        
                        if not re.match(r'^\d{6}$', stock_code):
                            continue
                        
                        proportion_str = ''
                        for cell in cells:
                            cell_text = clean_html(cell)
                            if '%' in cell_text:
                                proportion_str = cell_text.replace('%', '').strip()
                                break
                        
                        try:
                            proportion = float(proportion_str) if proportion_str else 0.0
                        except ValueError:
                            proportion = 0.0
                        
                        if stock_code and stock_name and proportion > 0:
                            holdings.append({
                                "stock_code": stock_code,
                                "stock_name": stock_name,
                                "proportion": proportion,
                                "fund_name": fund_name
                            })
                    except (ValueError, IndexError) as e:
                        continue
            
            if holdings:
                print(f"成功从天天基金获取基金 {fund_code} 持仓，共 {len(holdings)} 只股票")
                return holdings
            else:
                # 检测是否为链接基金
                if '链接' in html and '转至' in html:
                    link_pattern = re.compile(r"转至<a[^>]*href=['\"]([^'\"]+)['\"][^>]*>(\d{6})</a>")
                    link_match = link_pattern.search(html)
                    if link_match:
                        linked_code = link_match.group(2)
                        print(f"检测到链接基金，{fund_code} 链接到 {linked_code}")
                        raise Exception(f"LINKED:{linked_code}")
                
                raise Exception("持仓数据为空")
                
        except Exception as e:
            print(f"从天天基金获取基金 {fund_code} 持仓失败: {e}")
            raise
    
    def _get_ts_code(self, fund_code: str) -> str:
        """
        构建tushare基金代码
        
        Args:
            fund_code: 基金代码
            
        Returns:
            tushare格式的基金代码（带交易所后缀）
        """
        # 尝试不同的后缀
        suffixes = ['.SZ', '.SH']
        for suffix in suffixes:
            ts_code = fund_code + suffix
            try:
                df = self.pro.fund_basic(ts_code=ts_code)
                if not df.empty:
                    return ts_code
            except:
                continue
        # 默认返回.SZ
        return fund_code + '.SZ'
    
    def _get_current_quarter(self) -> str:
        """
        获取当前季度
        
        Returns:
            季度字符串，格式如'2024Q1'
        """
        now = datetime.now()
        year = now.year
        month = now.month
        quarter = (month - 1) // 3 + 1
        return f"{year}Q{quarter}"
    
    def _get_last_quarter(self, current_quarter: str) -> str:
        """
        获取上一个季度
        
        Args:
            current_quarter: 当前季度，格式如'2024Q1'
            
        Returns:
            上一个季度字符串
        """
        year = int(current_quarter[:4])
        quarter = int(current_quarter[-1])
        
        quarter -= 1
        if quarter == 0:
            quarter = 4
            year -= 1
        
        return f"{year}Q{quarter}"
    
    def get_fund_holdings(self, fund_code: str, data_dir: str = "data/持仓") -> List[Dict]:
        """
        获取基金持仓数据
        
        Args:
            fund_code: 基金代码
            data_dir: 数据目录路径
            
        Returns:
            持仓列表，每个元素包含：
            - stock_code: 股票代码
            - stock_name: 股票名称
            - proportion: 占净值比例
            - fund_name: 基金名称
        """
        return self.get_fund_holdings_from_web(fund_code)
    
    def get_fund_summary(self, fund_code: str, data_dir: str = "data/持仓") -> Dict:
        """
        获取基金 summary 信息
        
        Args:
            fund_code: 基金代码
            data_dir: 数据目录路径
            
        Returns:
            包含基金基本信息和持仓数据的字典
        """
        fund_data = self.get_fund_realtime_data(fund_code)
        holdings = self.get_fund_holdings(fund_code, data_dir)
        
        total_market_value = 0  # 由于Tushare API限制，暂时设置为0
        
        return {
            'code': fund_code,
            'name': fund_data['name'] if fund_data else '',
            'net_value': fund_data['net_value'] if fund_data else 0,
            'estimate_value': fund_data['estimate_value'] if fund_data else 0,
            'change_percent': fund_data['change_percent'] if fund_data else 0,
            'update_time': fund_data['update_time'] if fund_data else '',
            'holdings': holdings,
            'total_market_value': total_market_value,
            'holdings_count': len(holdings)
        }
    
    def get_current_time(self) -> str:
        """获取当前时间"""
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def get_fund_detail_url(self, fund_code: str) -> str:
        """
        获取基金详情页URL
        
        Args:
            fund_code: 基金代码
            
        Returns:
            基金详情页URL
        """
        return f"http://fund.eastmoney.com/{fund_code}.html"
    
    def save_fund_holdings_to_csv(self, fund_code: str, holdings: List[Dict], 
                                  data_dir: str = "data/持仓") -> bool:
        """
        保存持仓数据到CSV文件
        
        Args:
            fund_code: 基金代码
            holdings: 持仓数据列表
            data_dir: 数据目录路径
            
        Returns:
            保存是否成功
        """
        try:
            fund_dir = os.path.join(data_dir, fund_code)
            os.makedirs(fund_dir, exist_ok=True)
            
            csv_path = os.path.join(fund_dir, "holdings.csv")
            
            if not holdings:
                return False
            
            fieldnames = ['序号', '股票代码', '股票名称', '占净值比例', '持股数', '持仓市值', '季度']
            
            with open(csv_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                
                for i, holding in enumerate(holdings, 1):
                    row = {
                        '序号': i,
                        '股票代码': holding.get('code', ''),
                        '股票名称': holding.get('name', ''),
                        '占净值比例': holding.get('ratio', 0),
                        '持股数': holding.get('quantity', ''),
                        '持仓市值': holding.get('market_value', 0),
                        '季度': holding.get('quarter', '')
                    }
                    writer.writerow(row)
            
            return True
        except Exception as e:
            print(f"保存持仓数据失败: {e}")
            return False


if __name__ == "__main__":
    api = FundAPI()
    
    fund_codes = ['000001', '001818', '005967']
    
    print("=" * 80)
    print("基金实时数据")
    print("=" * 80)
    
    for code in fund_codes:
        data = api.get_fund_realtime_data(code)
        if data:
            print(f"\n基金代码: {data['code']}")
            print(f"基金名称: {data['name']}")
            print(f"最新净值: {data['net_value']}")
            print(f"实时估值: {data['estimate_value']}")
            print(f"涨跌幅: {data['change_percent']}%")
            print(f"更新时间: {data['update_time']}")
    
    print("\n" + "=" * 80)
    print("基金持仓数据")
    print("=" * 80)
    
    for code in fund_codes:
        try:
            summary = api.get_fund_summary(code)
            print(f"\n{'=' * 40}")
            print(f"基金: {summary['name']} ({summary['code']})")
            print(f"最新净值: {summary['net_value']}")
            print(f"实时估值: {summary['estimate_value']}")
            print(f"持仓市值合计: {summary['total_market_value']:.2f}")
            print(f"持仓股票数量: {summary['holdings_count']}")
            
            if summary['holdings']:
                print("\n前10大持仓:")
                for holding in summary['holdings'][:10]:
                    print(f"  {holding['code']} {holding['name']} "
                          f"占比: {holding['ratio']}% 市值: {holding['market_value']:.2f}")
        except Exception as e:
            print(f"获取基金 {code} 数据失败: {e}")
    
    print("\n" + "=" * 80)
