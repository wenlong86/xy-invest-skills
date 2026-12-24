# ⚠️ 已废弃 - 2026-05-31
# -*- coding: utf-8 -*-
"""
东方财富日K数据获取脚本
接口: https://push2his.eastmoney.com/api/qt/stock/kline/get
覆盖: A股日K前复权, 2020-01至今
注意: 并发请求会触发限流，每次请求间隔>2秒，单次最多拉满5只后休息30秒
"""
import requests
import pandas as pd
import time
import json
from typing import List, Tuple

# 标的市场代码: 1=上证(6/5开头), 0=深证(0/3/1开头)
MARKET_CODE = {
    '6': 1, '5': 1,  # 上证
    '0': 0, '3': 0, '1': 0,  # 深证
}

def get_market_code(symbol: str) -> int:
    """根据股票代码判断市场"""
    return MARKET_CODE.get(symbol[0], 0)

def fetch_em_kline(symbol: str, start: str = '20200101', end: str = '20500101', 
                   qfq: int = 1) -> pd.DataFrame:
    """
    获取东方财富A股日K前复权数据
    
    Parameters:
        symbol: 股票代码 (如 '600519', '159919')
        start: 开始日期 YYYYMMDD
        end: 结束日期 YYYYMMDD
        qfq: 1=前复权, 0=不复权, 2=后复权
    
    Returns:
        DataFrame with columns: 日期, 开盘, 收盘, 最高, 最低, 成交量, 成交额, 涨跌幅
    """
    mc = get_market_code(symbol)
    url = 'https://push2his.eastmoney.com/api/qt/stock/kline/get'
    params = {
        'fields1': 'f1,f2,f3,f4,f5,f6',
        'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116',
        'ut': '7eea3edcaed734bea9cbfc24409ed989',
        'klt': '101',  # 101=daily, 102=weekly, 103=monthly
        'fqt': str(qfq),
        'secid': f'{mc}.{symbol}',
        'beg': start,
        'end': end,
    }
    r = requests.get(url, params=params, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'Referer': 'https://quote.eastmoney.com/'
    }, timeout=15)
    obj = r.json()
    klines = obj.get('data', {}).get('klines', [])
    if not klines:
        return pd.DataFrame()
    
    bars = [k.split(',') for k in klines]
    df = pd.DataFrame(bars, columns=[
        '日期', '开盘', '收盘', '最高', '最低',
        '成交量', '成交额', '振幅', '涨跌幅', '涨跌额', '换手率', '代码'
    ])
    # 数值列
    for col in ['开盘', '收盘', '最高', '最低', '成交量', '成交额', '涨跌幅']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce').dt.date
    df['成交量'] = df['成交量'] * 100  # 转换为股
    return df


def batch_fetch(symbols: List[Tuple[str, str]], delay: float = 2.5, 
                batch_size: int = 5, batch_pause: float = 30):
    """
    批量获取多只标的日K数据
    
    Parameters:
        symbols: [(代码, 名称), ...] 
        delay: 每次请求间隔(秒)
        batch_size: 每批数量，到达后休息batch_pause秒
        batch_pause: 每批间隔休息时间
    """
    results = {}
    for i, (symbol, name) in enumerate(symbols):
        try:
            df = fetch_em_kline(symbol)
            if len(df) > 0:
                results[symbol] = df
                print(f'✅ [{i+1}/{len(symbols)}] {name}({symbol}): {len(df)}条')
            else:
                print(f'❌ [{i+1}/{len(symbols)}] {name}: 无数据')
        except Exception as e:
            print(f'❌ [{i+1}/{len(symbols)}] {name}: {e}')
        
        # 定期限流休息
        if (i+1) % batch_size == 0:
            print(f'  ... 休息{batch_pause}秒...')
            time.sleep(batch_pause)
        else:
            time.sleep(delay)
    
    return results


if __name__ == '__main__':
    # 测试
    test_symbols = [
        ('600519', '贵州茅台'),
        ('000001', '平安银行'),
        ('159919', '沪深300ETF'),
        ('159915', '创业板ETF'),
        ('510300', '沪深300ETF(华泰)'),
        ('510500', '中证500ETF'),
        ('588000', '科创50ETF'),
    ]
    batch_fetch(test_symbols)
