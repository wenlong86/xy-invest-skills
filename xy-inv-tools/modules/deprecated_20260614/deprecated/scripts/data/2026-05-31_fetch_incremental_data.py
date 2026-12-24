# ⚠️ 已废弃 - 2026-05-31
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增量数据拉取脚本（每天拉最近30天）

数据拉取全貌文档: docs/data_source_research/DATA_FETCH_OVERVIEW.md

用途：
  每天拉取最近30天的增量数据，保证数据及时更新
  快速、高效、不影响限流

使用方法：
  python3 scripts/data/fetch_incremental_data.py

在定时任务中的作用：
  每天运行一次，更新所有标的的最近30天数据
  建议运行时间：每天早上06:00

关联脚本：
  - fetch_all_data_complete.py: 全量拉取脚本（前期建库或每周全量更新）
  - fetch_market_data_unified.py: 统一拉取脚本（多数据源、自动降级）

关联调研报告：
  - 数据拉取全貌文档: docs/data_source_research/DATA_FETCH_OVERVIEW.md
  - 腾讯财经A股测试报告: docs/data_source_research/tencent_a_test_2026-05-30.md
  - AKShare美股测试报告: docs/data_source_research/akshare_us_test_2026-05-30.md

数据源策略：
  - 港股：腾讯财经 (fqkline接口，最近30天)
  - A股股票：腾讯财经 (fqkline接口，最近30天)
  - A股ETF：腾讯财经 (fqkline接口，最近30天)
  - 美股：AKShare (stock_us_daily接口，最近30天)

限流策略：
  - 腾讯财经：每次请求间隔1-2秒，连续请求无限制
  - AKShare：每次请求间隔2-3秒，避免触发限流

注意事项：
  - 此脚本只拉取最近30天的数据，不拉取历史数据
  - 如需拉取完整历史数据，请使用fetch_all_data_complete.py
  - 每个标的只插入新数据，已存在的数据会跳过

创建时间: 2026-05-30
创建人: [xl]小龙

---
修改记录:
2026-05-30 [xl]小龙: 创建增量拉取脚本
  - 修改原因: 向阳要求每天拉最近30天增量数据
  - 功能: 支持港股、A股、美股三个市场的增量更新
  - 数据源: 腾讯财经（港股、A股），AKShare（美股）
---
"""

import os
import sys
import json
import time
import sqlite3
import akshare as ak
import urllib.request
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# 连接数据库
conn = sqlite3.connect('data/openclaw/investment_brain.db')
cursor = conn.cursor()

# 读取symbols.json
with open('config/shared/symbols.json', 'r', encoding='utf-8') as f:
    symbols = json.load(f)

print('=' * 70)
print('📊 增量数据拉取（最近30天）')
print('=' * 70)
print()

# 计算日期范围（最近30天）
end_date = datetime.now()
start_date = end_date - timedelta(days=30)

start_date_str = start_date.strftime('%Y-%m-%d')
end_date_str = end_date.strftime('%Y-%m-%d')

print(f'日期范围: {start_date_str} 至 {end_date_str}')
print()

# 识别市场
def identify_market(code):
    """识别标的市场"""
    # 港股
    if code.startswith('hk') or code.startswith('HK.'):
        return 'hk'
    if len(code) == 5 and code.isdigit() and code.startswith('0'):
        return 'hk'
    
    # A股ETF
    if len(code) == 6 and code.isdigit():
        if code.startswith('1') or code.startswith('5'):
            return 'a_etf'
        else:
            return 'a_stock'
    
    # A股股票
    if code.startswith('sh') or code.startswith('sz'):
        return 'a_stock'
    
    # 美股
    if code.isupper() and code.isalpha():
        return 'us'
    
    return 'unknown'

# 分类标的
market_symbols = {}
for name, info in symbols.items():
    # 跳过 symbols.json 中的元数据条目（字符串类型的key）
    if not isinstance(info, dict):
        continue
    code = info.get('code', '')
    market = identify_market(code)
    
    if market not in market_symbols:
        market_symbols[market] = []
    
    market_symbols[market].append((name, code))

print('市场分布：')
for market in sorted(market_symbols.keys()):
    print(f'  {market}: {len(market_symbols[market])} 个')
print()

# 统计
total_inserted = 0
total_skipped = 0
total_failed = 0

# ============================================================================
# 第1批：拉取港股增量数据（腾讯财经）
# ============================================================================
print('【第1批】拉取港股增量数据（腾讯财经）')
print('-' * 70)

hk_symbols = market_symbols.get('hk', [])
print(f'共 {len(hk_symbols)} 个港股标的')
print()

hk_inserted = 0
hk_skipped = 0
hk_failed = 0

for i, (name, code) in enumerate(hk_symbols, 1):
    print(f'[{i}/{len(hk_symbols)}] {name} ({code})')
    
    try:
        # ====================================================================
        # 港股代码格式转换（重要！）
        # ====================================================================
        # 验证日期: 2026-05-30 22:08
        # 验证人: 小龙 🦞
        # 验证结果: 腾讯财经港股接口只支持 hk前缀 + 5位数字格式
        # 
        # 支持的格式:
        #   ✅ hk00700 (hk前缀 + 5位数字)
        #   ✅ hkHSI (hk前缀 + 字母)
        # 
        # 不支持的格式:
        #   ❌ 00700 (纯5位数字)
        #   ❌ 00700.HK (5位数字 + .HK后缀)
        #   ❌ hk00700.HK (hk前缀 + 5位数字 + .HK后缀)
        # 
        # 返回字段:
        #   返回 'day' 字段（原始数据），不是 'qfqday' 字段
        # ====================================================================
        
        # 港股代码必须是hk前缀格式（如hk00700）
        if not code.startswith('hk'):
            hk_code = 'hk' + code
        else:
            hk_code = code
        
        # 使用腾讯财经港股接口，拉取最近30天
        url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={hk_code},day,{start_date_str},{end_date_str},30,qfq'
        
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'Mozilla/5.0')
        response = urllib.request.urlopen(req, timeout=10)
        data = json.loads(response.read().decode('utf-8'))
        
        if data.get('code') == 0:
            stock_data = data.get('data', {}).get(hk_code, {})
            day_data = stock_data.get('day', [])
            
            if day_data:
                inserted_count = 0
                for item in day_data:
                    try:
                        date_str = item[0].replace('-', '')
                        
                        # 检查是否已存在
                        cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                       (code, date_str))
                        if cursor.fetchone():
                            hk_skipped += 1
                            continue
                        
                        cursor.execute('''
                            INSERT INTO market_klines 
                            (symbol, date, open, high, low, close, volume, source, created_at, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            code,
                            date_str,
                            float(item[1]) if item[1] else 0,
                            float(item[2]) if item[2] else 0,
                            float(item[3]) if item[3] else 0,
                            float(item[4]) if item[4] else 0,
                            float(item[5]) if item[5] else 0,
                            'tencent',
                            datetime.now().isoformat(),
                            datetime.now().isoformat()
                        ))
                        inserted_count += 1
                        hk_inserted += 1
                    except Exception as e:
                        continue
                
                conn.commit()
                print(f'  ✅ 新增{inserted_count}条，跳过{len(day_data)-inserted_count}条')
            else:
                print(f'  ⚠️ 无数据')
        else:
            print(f'  ❌ 返回错误')
            hk_failed += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:60]}')
        hk_failed += 1
    
    time.sleep(1)

print()

# ============================================================================
# 第2批：拉取A股股票增量数据（腾讯财经）
# ============================================================================
print('【第2批】拉取A股股票增量数据（腾讯财经）')
print('-' * 70)

a_stock_symbols = market_symbols.get('a_stock', [])
print(f'共 {len(a_stock_symbols)} 个A股股票标的')
print()

a_stock_inserted = 0
a_stock_skipped = 0
a_stock_failed = 0

for i, (name, code) in enumerate(a_stock_symbols, 1):
    print(f'[{i}/{len(a_stock_symbols)}] {name} ({code})')
    
    try:
        # 构造腾讯财经代码格式
        if code.startswith('sh') or code.startswith('sz'):
            tencent_code = code
        elif code.startswith('6'):
            tencent_code = 'sh' + code
        else:
            tencent_code = 'sz' + code
        
        # 使用腾讯财经A股接口，拉取最近30天
        url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,{start_date_str},{end_date_str},30,qfq'
        
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'Mozilla/5.0')
        response = urllib.request.urlopen(req, timeout=10)
        data = json.loads(response.read().decode('utf-8'))
        
        if data.get('code') == 0:
            stock_data = data.get('data', {}).get(tencent_code, {})
            qfqday = stock_data.get('qfqday', [])
            
            if qfqday:
                inserted_count = 0
                for item in qfqday:
                    try:
                        date_str = item[0].replace('-', '')
                        
                        # 检查是否已存在
                        cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                       (code, date_str))
                        if cursor.fetchone():
                            a_stock_skipped += 1
                            continue
                        
                        cursor.execute('''
                            INSERT INTO market_klines 
                            (symbol, date, open, high, low, close, volume, source, created_at, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            code,
                            date_str,
                            float(item[1]) if item[1] else 0,
                            float(item[2]) if item[2] else 0,
                            float(item[3]) if item[3] else 0,
                            float(item[4]) if item[4] else 0,
                            float(item[5]) if item[5] else 0,
                            'tencent',
                            datetime.now().isoformat(),
                            datetime.now().isoformat()
                        ))
                        inserted_count += 1
                        a_stock_inserted += 1
                    except Exception as e:
                        continue
                
                conn.commit()
                print(f'  ✅ 新增{inserted_count}条，跳过{len(qfqday)-inserted_count}条')
            else:
                print(f'  ⚠️ 无数据')
        else:
            print(f'  ❌ 返回错误')
            a_stock_failed += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:60]}')
        a_stock_failed += 1
    
    time.sleep(1)

print()

# ============================================================================
# 第3批：拉取A股ETF增量数据（腾讯财经）
# ============================================================================
print('【第3批】拉取A股ETF增量数据（腾讯财经）')
print('-' * 70)

a_etf_symbols = market_symbols.get('a_etf', [])
print(f'共 {len(a_etf_symbols)} 个A股ETF标的')
print()

a_etf_inserted = 0
a_etf_skipped = 0
a_etf_failed = 0

for i, (name, code) in enumerate(a_etf_symbols, 1):
    print(f'[{i}/{len(a_etf_symbols)}] {name} ({code})')
    
    try:
        # 构造腾讯财经代码格式
        if code.startswith('6'):
            tencent_code = 'sh' + code
        else:
            tencent_code = 'sz' + code
        
        # 使用腾讯财经A股接口，拉取最近30天
        url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,{start_date_str},{end_date_str},30,qfq'
        
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'Mozilla/5.0')
        response = urllib.request.urlopen(req, timeout=10)
        data = json.loads(response.read().decode('utf-8'))
        
        if data.get('code') == 0:
            stock_data = data.get('data', {}).get(tencent_code, {})
            qfqday = stock_data.get('qfqday', [])
            
            if qfqday:
                inserted_count = 0
                for item in qfqday:
                    try:
                        date_str = item[0].replace('-', '')
                        
                        # 检查是否已存在
                        cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                       (code, date_str))
                        if cursor.fetchone():
                            a_etf_skipped += 1
                            continue
                        
                        cursor.execute('''
                            INSERT INTO market_klines 
                            (symbol, date, open, high, low, close, volume, source, created_at, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            code,
                            date_str,
                            float(item[1]) if item[1] else 0,
                            float(item[2]) if item[2] else 0,
                            float(item[3]) if item[3] else 0,
                            float(item[4]) if item[4] else 0,
                            float(item[5]) if item[5] else 0,
                            'tencent',
                            datetime.now().isoformat(),
                            datetime.now().isoformat()
                        ))
                        inserted_count += 1
                        a_etf_inserted += 1
                    except Exception as e:
                        continue
                
                conn.commit()
                print(f'  ✅ 新增{inserted_count}条，跳过{len(qfqday)-inserted_count}条')
            else:
                print(f'  ⚠️ 无数据')
        else:
            print(f'  ❌ 返回错误')
            a_etf_failed += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:60]}')
        a_etf_failed += 1
    
    time.sleep(1)

print()

# ============================================================================
# 第4批：拉取美股增量数据（AKShare）
# ============================================================================
print('【第4批】拉取美股增量数据（AKShare）')
print('-' * 70)

us_symbols = market_symbols.get('us', [])
print(f'共 {len(us_symbols)} 个美股标的')
print()

us_inserted = 0
us_skipped = 0
us_failed = 0

for i, (name, code) in enumerate(us_symbols, 1):
    print(f'[{i}/{len(us_symbols)}] {name} ({code})')
    
    try:
        # 使用AKShare拉取美股数据
        df = ak.stock_us_daily(symbol=code, adjust='qfq')
        
        if df is not None and not df.empty:
            # 筛选最近30天的数据
            df['date'] = df['date'].astype(str)
            df = df[(df['date'] >= start_date_str.replace('-', '')) & 
                    (df['date'] <= end_date_str.replace('-', ''))]
            
            if not df.empty:
                inserted_count = 0
                for _, row in df.iterrows():
                    try:
                        date_str = str(row['date']).replace('-', '')[:8]
                        
                        # 检查是否已存在
                        cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                       (code, date_str))
                        if cursor.fetchone():
                            us_skipped += 1
                            continue
                        
                        cursor.execute('''
                            INSERT INTO market_klines 
                            (symbol, date, open, high, low, close, volume, source, created_at, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            code,
                            date_str,
                            float(row['open']) if row['open'] else 0,
                            float(row['close']) if row['close'] else 0,
                            float(row['high']) if row['high'] else 0,
                            float(row['low']) if row['low'] else 0,
                            float(row['volume']) if row['volume'] else 0,
                            'akshare',
                            datetime.now().isoformat(),
                            datetime.now().isoformat()
                        ))
                        inserted_count += 1
                        us_inserted += 1
                    except Exception as e:
                        continue
                
                conn.commit()
                print(f'  ✅ 新增{inserted_count}条，跳过{len(df)-inserted_count}条')
            else:
                print(f'  ⚠️ 最近30天无数据')
        else:
            print(f'  ❌ 返回数据为空')
            us_failed += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:60]}')
        us_failed += 1
    
    time.sleep(2)

print()

# ============================================================================
# 总结
# ============================================================================
print('=' * 70)
print('📊 增量数据拉取总结')
print('=' * 70)
print(f'港股: 新增{hk_inserted}条，跳过{hk_skipped}条')
print(f'A股股票: 新增{a_stock_inserted}条，跳过{a_stock_skipped}条')
print(f'A股ETF: 新增{a_etf_inserted}条，跳过{a_etf_skipped}条')
print(f'美股: 新增{us_inserted}条，跳过{us_skipped}条')
print()

total_inserted = hk_inserted + a_stock_inserted + a_etf_inserted + us_inserted
total_skipped = hk_skipped + a_stock_skipped + a_etf_skipped + us_skipped
total_failed = hk_failed + a_stock_failed + a_etf_failed + us_failed

print(f'总计: 新增{total_inserted}条，跳过{total_skipped}条')
print('=' * 70)

conn.close()
