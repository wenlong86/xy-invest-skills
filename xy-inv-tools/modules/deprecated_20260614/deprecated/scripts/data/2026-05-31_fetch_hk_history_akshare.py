# ⚠️ 已废弃 - 2026-05-31
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
港股历史数据拉取脚本（akshare版）
import os
import sys
import json
import time
import sqlite3
from pathlib import Path

# 港股代码列表（腾讯格式→akshare格式映射）
# akshare需要纯数字代码，如'00001'，而腾讯用'hk00001'
HK_CODES_AKSHARE = [
    '00001',  # 长和
    '00002',  # 中电控股
    '00005',  # 汇丰控股
    '00010',  # 恒生银行
    '00017',  # 新鸿基地产
    '00291',  # 华润燃气
    '00658',  # 中国电力
    '00772',  # 阅文集团
    '00788',  # 中国生物制药
    '00939',  # 建设银行
    '00966',  # 中国平安
    '01024',  # 泡泡玛特
    '01109',  # 华润置地
    '01177',  # 江苏荣药业
    '01193',  # 海底捞
]

# akshare到腾讯代码的反向映射（用于DB存储）
AKSHARE_TO_TENCENT = {c: f'hk{c}' for c in HK_CODES_AKSHARE}

def get_cache():
    if CACHE_PATH.exists():
        with open(CACHE_PATH) as f:
            return json.load(f)
    return {}

def save_cache(cache):
    with open(CACHE_PATH, 'w') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def init_db():
    """初始化数据库表"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS market_klines (
            code TEXT,
            trade_date TEXT,
            open REAL, high REAL, low REAL, close REAL, volume REAL,
            ktype TEXT DEFAULT 'K_DAY',
            PRIMARY KEY (code, trade_date, ktype)
        )
    ''')
    conn.commit()
    conn.close()

def write_to_db(code, klines):
    """写入SQLite"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    rows = 0
    for bar in klines:
        try:
            dt = bar['date']
            o = float(bar['open'])
            h = float(bar['high'])
            l = float(bar['low'])
            c = float(bar['close'])
            vol = float(bar['volume'])
            cur.execute('''
                INSERT OR REPLACE INTO market_klines (code, trade_date, open, high, low, close, volume, ktype)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'K_DAY')
            ''', (code, dt, o, h, l, c, vol))
            rows += 1
        except Exception as e:
            pass
    conn.commit()
    conn.close()
    return rows

def fetch_all_for_code(akshare_code, tc_code):
    """拉取单只股票完整历史（从2015-01-01到今天）"""
    import akshare as ak

    try:
        df = ak.stock_hk_daily(symbol=akshare_code, adjust='qfq')
        # 过滤2015年以后的数据（akshare返回的date列是datetime类型）
        df['date_str'] = df['date'].astype(str)
        df = df[df['date_str'] >= '2015-01-01'].drop(columns=['date_str'])
        if df.empty:
            return None

        # 转换为可JSON序列化的list格式
        klines = []
        for _, row in df.iterrows():
            # date可能是datetime对象，转为字符串
            dt = row['date']
            if hasattr(dt, 'strftime'):
                dt = dt.strftime('%Y-%m-%d')
            klines.append({
                'date': dt,
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
                'volume': float(row['volume']),
            })

        return klines

    except Exception as e:
        print(f'  ❌ {akshare_code}: {e}')
        return None

def main():
    import akshare as ak

    print('=' * 60)
    print('港股历史数据拉取（akshare版）')
    print('目标：15只港股，从2015年起')
    print('=' * 60)

    init_db()
    cache = get_cache()

    results = {}
    for i, akshare_code in enumerate(HK_CODES_AKSHARE):
        tc_code = f'HK.{akshare_code}'
        cached = cache.get(tc_code, [])

        if cached and len(cached) > 2000:
            print(f'[{i+1}/{len(HK_CODES_AKSHARE)}] {tc_code}: 缓存{cached[-1]["date"]}~{cached[0]["date"]} 共{len(cached)}条 ✅（跳过）')
            results[tc_code] = {'source': 'cache', 'count': len(cached)}
            continue

        print(f'[{i+1}/{len(HK_CODES_AKSHARE)}] {tc_code}: 拉取中...')
        klines = fetch_all_for_code(akshare_code, tc_code)

        if klines:
            write_to_db(tc_code, klines)
            cache[tc_code] = klines
            print(f'  ✅ 写入DB {len(klines)}条，{klines[-1]["date"]} ~ {klines[0]["date"]}')
            results[tc_code] = {'source': 'fetched', 'count': len(klines)}
        else:
            print(f'  ❌ 拉取失败')
            results[tc_code] = {'source': 'failed', 'count': 0}

        save_cache(cache)
        time.sleep(3)  # akshare限制：每分钟20-30次，3秒间隔足够

    print(f'\n汇总：')
    fetched = sum(1 for v in results.values() if v['source'] == 'fetched')
    cached = sum(1 for v in results.values() if v['source'] == 'cache')
    failed = sum(1 for v in results.values() if v['source'] == 'failed')
    print(f'  抓取: {fetched}只')
    print(f'  缓存: {cached}只')
    print(f'  失败: {failed}只')

    # 检查DB结果
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(DISTINCT code), MIN(trade_date), MAX(trade_date), COUNT(*) FROM market_klines")
    r = cur.fetchone()
    print(f'\n📊 DB状态: {r[0]}只股票, {r[1]} ~ {r[2]}, 共{r[3]}条')
    conn.close()

if __name__ == '__main__':
    main()