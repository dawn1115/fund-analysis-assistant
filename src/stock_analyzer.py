"""
股票分析模块 - 包含股票数据获取和技术指标计算
"""
import os
import pandas as pd
from datetime import datetime, timedelta
from src.config import STOCK_DIR
from src.utils import get_pro

def get_stock_data(stock_code, days=30):
    """从Tushare获取股票数据"""
    pro = get_pro()
    if not pro:
        print(f"Tushare API未初始化，无法获取股票 {stock_code} 数据")
        return None
    
    try:
        # 构建tushare股票代码
        if stock_code.startswith('6'):
            ts_code = f"{stock_code}.SH"
        else:
            ts_code = f"{stock_code}.SZ"
        
        # 获取日线数据
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=days+10)).strftime('%Y%m%d')
        
        df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        
        if df.empty:
            print(f"股票 {stock_code} 无数据")
            return None
        
        # 按日期排序
        df = df.sort_values('trade_date')
        
        # 计算MACD
        df = calculate_macd(df)
        
        return df
    except Exception as e:
        print(f"获取股票 {stock_code} 数据失败: {e}")
        return None

def calculate_macd(df, fast=12, slow=26, signal=9):
    """计算MACD指标"""
    df = df.copy()
    df['ema_fast'] = df['close'].ewm(span=fast, adjust=False).mean()
    df['ema_slow'] = df['close'].ewm(span=slow, adjust=False).mean()
    df['dif'] = df['ema_fast'] - df['ema_slow']
    df['dea'] = df['dif'].ewm(span=signal, adjust=False).mean()
    df['macd'] = 2 * (df['dif'] - df['dea'])
    return df

def calculate_rsi(df, period=14):
    """计算RSI指标"""
    df = df.copy()
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))
    return df

def calculate_kdj(df, n=9, m1=3, m2=3):
    """计算KDJ指标"""
    df = df.copy()
    df['lowest_low'] = df['low'].rolling(window=n).min()
    df['highest_high'] = df['high'].rolling(window=n).max()
    df['rsv'] = (df['close'] - df['lowest_low']) / (df['highest_high'] - df['lowest_low']) * 100
    df['k'] = df['rsv'].ewm(alpha=1/m1, adjust=False).mean()
    df['d'] = df['k'].ewm(alpha=1/m2, adjust=False).mean()
    df['j'] = 3 * df['k'] - 2 * df['d']
    return df

def calculate_bollinger_bands(df, period=20, std_dev=2):
    """计算布林带"""
    df = df.copy()
    df['bb_middle'] = df['close'].rolling(window=period).mean()
    df['bb_std'] = df['close'].rolling(window=period).std()
    df['bb_upper'] = df['bb_middle'] + (df['bb_std'] * std_dev)
    df['bb_lower'] = df['bb_middle'] - (df['bb_std'] * std_dev)
    return df

def analyze_macd_signals(df):
    """分析MACD金叉/死叉信号"""
    if df.empty or len(df) < 30:
        return "数据不足，无法分析"
    
    df = calculate_macd(df)
    recent = df.tail(30)
    
    latest = recent.iloc[-1]
    prev = recent.iloc[-2] if len(recent) > 1 else latest
    
    dif = latest['dif']
    dea = latest['dea']
    macd = latest['macd']
    
    prev_dif = prev['dif']
    prev_dea = prev['dea']
    
    signals = []
    
    # 金叉判断
    if prev_dif <= prev_dea and dif > dea:
        signals.append("MACD金叉（买入信号）")
    # 死叉判断
    elif prev_dif >= prev_dea and dif < dea:
        signals.append("MACD死叉（卖出信号）")
    
    # 多头排列
    if dif > dea and macd > 0:
        signals.append("多头排列（趋势向上）")
    # 空头排列
    elif dif < dea and macd < 0:
        signals.append("空头排列（趋势向下）")
    
    # 零轴判断
    if dif > 0 and dea > 0:
        signals.append("零轴上方（强势区域）")
    elif dif < 0 and dea < 0:
        signals.append("零轴下方（弱势区域）")
    
    if not signals:
        signals.append("震荡整理")
    
    return " | ".join(signals)

def get_stock_recent_data(stock_code, days=30):
    """获取股票近N天数据"""
    stock_dir = os.path.join(STOCK_DIR, stock_code)
    today = datetime.now().strftime("%Y%m%d")
    data_file = os.path.join(stock_dir, f"stock_data_{today}.csv")
    
    if os.path.exists(data_file):
        df = pd.read_csv(data_file)
        recent_df = df.tail(days)
        return recent_df.to_dict('records')
    return []

def analyze_stock(stock_code):
    """分析股票，使用MACD金叉法"""
    stock_dir = os.path.join(STOCK_DIR, stock_code)
    os.makedirs(stock_dir, exist_ok=True)
    
    today = datetime.now().strftime("%Y%m%d")
    data_file = os.path.join(stock_dir, f"stock_data_{today}.csv")
    
    # 检查是否已有今天的数据
    if os.path.exists(data_file):
        df = pd.read_csv(data_file)
        print(f"  使用缓存数据: {stock_code}")
    else:
        df = get_stock_data(stock_code, days=60)
        if df is None:
            return {"stock_code": stock_code, "analysis": "数据获取失败", "detail": {}}
        
        df.to_csv(data_file, index=False)
        print(f"  已获取新数据: {stock_code}")
    
    # 计算各项技术指标
    df = calculate_macd(df)
    df = calculate_rsi(df)
    df = calculate_kdj(df)
    df = calculate_bollinger_bands(df)
    
    # 分析MACD信号
    analysis = analyze_macd_signals(df)
    
    # 获取详细的技术指标数据
    recent = df.tail(30)
    latest = recent.iloc[-1]
    
    price_change = (latest['close'] - recent.iloc[0]['close']) / recent.iloc[0]['close'] * 100
    volatility = recent['close'].pct_change().std() * 100
    volume_avg = recent['volume'].mean() if 'volume' in recent.columns else 0
    
    detail = {
        "macd": {
            "dif": float(latest['dif']),
            "dea": float(latest['dea']),
            "macd": float(latest['macd']),
            "signal": analysis
        },
        "rsi": float(latest['rsi']),
        "kdj": {
            "k": float(latest['k']),
            "d": float(latest['d']),
            "j": float(latest['j'])
        },
        "bollinger": {
            "middle": float(latest['bb_middle']),
            "upper": float(latest['bb_upper']),
            "lower": float(latest['bb_lower']),
            "position": "突破上轨" if latest['close'] > latest['bb_upper'] else "跌破下轨" if latest['close'] < latest['bb_lower'] else "轨道内"
        },
        "stats": {
            "price_change_30d": round(price_change, 2),
            "volatility_30d": round(volatility, 2),
            "avg_volume_30d": round(volume_avg, 0),
            "latest_close": float(latest['close'])
        }
    }
    
    # 保存分析结果
    analysis_file = os.path.join(stock_dir, f"analysis_report_{today}.json")
    with open(analysis_file, 'w', encoding='utf-8') as f:
        json.dump({
            "stock_code": stock_code,
            "analysis": analysis,
            "detail": detail,
            "date": today
        }, f, ensure_ascii=False, indent=2)
    
    return {"stock_code": stock_code, "analysis": analysis, "detail": detail}

# 导入json模块
import json
