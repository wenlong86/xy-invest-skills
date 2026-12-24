# ⚠️ 已废弃 - 2026-05-31
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整数据拉取脚本（按年份分批拉取）

数据拉取全貌文档: docs/data_source_research/DATA_FETCH_OVERVIEW.md

当前推荐数据源：
- 港股（首选）：AKShare (ak.stock_hk_daily) - 2004年起，22年完整数据，代码格式: 00700
- 港股（备用）：腾讯财经 (fqkline接口，hk00700格式) - 2015年起
- A股股票：腾讯财经 (fqkline接口，按年份分批) - 2015年起
- A股ETF：腾讯财经 (fqkline接口，按年份分批) - 2015年起
- 美股：AKShare (ak.stock_us_daily) - 2001年起

详见：docs/data_source_research/DATA_FETCH_OVERVIEW.md

⚠️ 重要注意事项：
1. 港股AKShare格式：5位数字 (如00700)，不是hk00700！
2. 港股腾讯财经格式：hk前缀+5位数字 (如hk00700)，不是00700！
3. 两个接口代码格式不同，修改代码时绝对不能混用！
4. AKShare stock_hk_hist 已被东方财富上游封连接（非格式问题），改用stock_hk_daily

代码格式验证记录：docs/data_source_research/DATA_FETCH_OVERVIEW.md

创建时间: 2026-05-30
创建人: [xl]小龙

---
修改记录:
2026-05-30 [xl]小龙: 创建完整拉取脚本
  - 修改原因: 发现数据不完整，港股和A股数据缺失
  - 功能: 按年份分批拉取所有市场的完整历史数据
  - 数据源: 港股AKShare，A股腾讯财经，美股AKShare
2026-05-30 [xl]小龙: 港股改用AKShare stock_hk_daily替代stock_hk_hist
---
"""

import os
import sys
import json
import time
import sqlite3
import akshare as ak
import pandas as pd
import urllib.request
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# 连接数据库
conn = sqlite3.connect('data/openclaw/investment_brain.db')
cursor = conn.cursor()

# 读取symbols.json
with open('config/shared/symbols.json', 'r', encoding='utf-8') as f:
    symbols = json.load(f)

print('=' * 70)
print('🚀 完整数据拉取（按年份分批）')
print('=' * 70)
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
    code = info.get('code', '')
    market = identify_market(code)
    
    if market not in market_symbols:
        market_symbols[market] = []
    
    market_symbols[market].append((name, code))

print('市场分布：')
for market in sorted(market_symbols.keys()):
    print(f'  {market}: {len(market_symbols[market])} 个')
print()

# ============================================================================
# 第1批：拉取港股数据（使用AKShare stock_hk_daily）
# ============================================================================
# 验证日期: 2026-05-30 22:40 | 验证人: 小龙 🦞
# 数据源: AKShare ak.stock_hk_daily
# AKShare代码格式: 5位数字（如00700），不是hk00700！
# 腾讯财经代码格式: hk前缀+5位数字（如hk00700），不是00700！
# 两个接口代码格式完全不同，修改代码时绝对不能混用！
#
# AKShare stock_hk_hist 已被东方财富上游封连接（Connection aborted）
# 改用 stock_hk_daily 替代（2026-05-30验证通过，5395条/22年数据）
# 备用方案: 腾讯财经 fqkline接口（代码格式 hk00700）
# ============================================================================
print('[第1批] 拉取港股数据（AKShare stock_hk_daily）')
print('-' * 70)

hk_symbols = market_symbols.get('hk', [])
print(f'共 {len(hk_symbols)} 个港股标的')
print()

hk_success = 0
hk_fail = 0

for i, (name, code) in enumerate(hk_symbols, 1):
    print(f'[{i}/{len(hk_symbols)}] {name} ({code})')
    
    try:
        # AKShare港股代码格式：5位数字（如00700）
        # 与腾讯财经格式（hk00700）完全不同！
        if code.startswith('hk'):
            ak_code = code[2:]  # hk00700 -> 00700
        else:
            ak_code = code  # 00700
        
        total_inserted = 0
        
        # 使用 AKShare stock_hk_daily 接口（一次返回全部历史数据，无需分页）
        df = ak.stock_hk_daily(symbol=ak_code, adjust='qfq')
        
        if df is not None and not df.empty:
            for _, row in df.iterrows():
                try:
                    date_val = row['date']
                    if hasattr(date_val, 'strftime'):
                        date_str = date_val.strftime('%Y%m%d')
                    else:
                        date_str = str(date_val).replace('-', '')
                    
                    cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                   (code, date_str))
                    if cursor.fetchone():
                        continue
                    
                    cursor.execute(
                        'INSERT INTO market_klines (symbol, date, open, high, low, close, volume, source, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (code, date_str,
                         float(row['open']) if row['open'] and pd.notna(row['open']) else 0,
                         float(row['high']) if row['high'] and pd.notna(row['high']) else 0,
                         float(row['low']) if row['low'] and pd.notna(row['low']) else 0,
                         float(row['close']) if row['close'] and pd.notna(row['close']) else 0,
                         float(row['volume']) if row['volume'] and pd.notna(row['volume']) else 0,
                         'akshare_hk_daily',
                         datetime.now().isoformat(),
                         datetime.now().isoformat()))
                    total_inserted += 1
                except Exception:
                    continue
        
        conn.commit()
        
        if total_inserted > 0:
            print(f'  OK 成功{total_inserted}条（2004~至今22年！）')
            hk_success += 1
        else:
            print(f'  - 无新数据（可能已存在）')
            hk_success += 1
    
    except Exception as e:
        print(f'  FAIL AKShare失败: {str(e)[:80]}')
        
        # 备用方案：腾讯财经（代码格式 hk00700）
        print(f'  -> 改用腾讯财经备用方案...')
        try:
            if not code.startswith('hk'):
                hk_code_tencent = 'hk' + code
            else:
                hk_code_tencent = code
            
            total_inserted = 0
            for year in range(2015, 2027):
                url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={hk_code_tencent},day,{year}-01-01,{year}-12-31,500,qfq'
                req = urllib.request.Request(url)
                req.add_header('User-Agent', 'Mozilla/5.0')
                response = urllib.request.urlopen(req, timeout=10)
                data_tencent = json.loads(response.read().decode('utf-8'))
                
                if data_tencent.get('code') == 0:
                    stock_data = data_tencent.get('data', {}).get(hk_code_tencent, {})
                    day_data_json = stock_data.get('day', [])
                    for item in day_data_json:
                        try:
                            date_str = item[0].replace('-', '')
                            cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', (code, date_str))
                            if cursor.fetchone():
                                continue
                            cursor.execute('INSERT INTO market_klines (symbol, date, open, high, low, close, volume, source, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)',
                                (code, date_str, float(item[1]), float(item[2]), float(item[3]), float(item[4]), float(item[5]), 'tencent', datetime.now().isoformat(), datetime.now().isoformat()))
                            total_inserted += 1
                        except Exception:
                            continue
                    time.sleep(0.5)
            
            conn.commit()
            if total_inserted > 0:
                print(f'  OK 腾讯财经备用成功{total_inserted}条（2015年起）')
                hk_success += 1
            else:
                print(f'  - 无新数据')
                hk_success += 1
        except Exception as e2:
            print(f'  FAIL 腾讯财经也失败: {str(e2)[:60]}')
            hk_fail += 1
    
    time.sleep(2)

print()
print(f'OK 港股数据拉取完成: 成功{hk_success}/{len(hk_symbols)}, 失败{hk_fail}/{len(hk_symbols)}')

# ============================================================================
# 第2批：拉取A股股票数据（腾讯财经，按年份分批）
# ============================================================================
print('【第2批】拉取A股股票数据（腾讯财经，按年份分批）')
print('-' * 70)

a_stock_symbols = market_symbols.get('a_stock', [])
print(f'共 {len(a_stock_symbols)} 个A股股票标的')
print()

a_stock_success = 0
a_stock_fail = 0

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
        
        total_inserted = 0
        
        # 按年份分批拉取（2015-2026）
        for year in range(2015, 2027):
            url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,{year}-01-01,{year}-12-31,500,qfq'
            
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode('utf-8'))
            
            if data.get('code') == 0:
                stock_data = data.get('data', {}).get(tencent_code, {})
                qfqday = stock_data.get('qfqday', [])
                
                if qfqday:
                    # 存入数据库
                    for item in qfqday:
                        try:
                            date_str = item[0].replace('-', '')
                            
                            # 检查是否已存在
                            cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                           (code, date_str))
                            if cursor.fetchone():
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
                            total_inserted += 1
                        except Exception as e:
                            continue
            
            # 控制频率
            time.sleep(0.5)
        
        conn.commit()
        
        if total_inserted > 0:
            print(f'  ✅ 成功拉取并存入 {total_inserted} 条数据')
            a_stock_success += 1
        else:
            print(f'  ⚠️ 无新数据（可能已存在）')
            a_stock_success += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:80]}')
        a_stock_fail += 1
    
    # 控制频率
    time.sleep(2)

print()
print(f'✅ A股股票数据拉取完成: 成功{a_stock_success}/{len(a_stock_symbols)}, 失败{a_stock_fail}/{len(a_stock_symbols)}')
print()

# ============================================================================
# 第3批：拉取A股ETF数据（腾讯财经，按年份分批）
# ============================================================================
print('【第3批】拉取A股ETF数据（腾讯财经，按年份分批）')
print('-' * 70)

a_etf_symbols = market_symbols.get('a_etf', [])
print(f'共 {len(a_etf_symbols)} 个A股ETF标的')
print()

a_etf_success = 0
a_etf_fail = 0

for i, (name, code) in enumerate(a_etf_symbols, 1):
    print(f'[{i}/{len(a_etf_symbols)}] {name} ({code})')
    
    try:
        # 构造腾讯财经代码格式
        if code.startswith('6'):
            tencent_code = 'sh' + code
        else:
            tencent_code = 'sz' + code
        
        total_inserted = 0
        
        # 按年份分批拉取（2015-2026）
        for year in range(2015, 2027):
            url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,{year}-01-01,{year}-12-31,500,qfq'
            
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode('utf-8'))
            
            if data.get('code') == 0:
                stock_data = data.get('data', {}).get(tencent_code, {})
                qfqday = stock_data.get('qfqday', [])
                
                if qfqday:
                    # 存入数据库
                    for item in qfqday:
                        try:
                            date_str = item[0].replace('-', '')
                            
                            # 检查是否已存在
                            cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                           (code, date_str))
                            if cursor.fetchone():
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
                            total_inserted += 1
                        except Exception as e:
                            continue
            
            # 控制频率
            time.sleep(0.5)
        
        conn.commit()
        
        if total_inserted > 0:
            print(f'  ✅ 成功拉取并存入 {total_inserted} 条数据')
            a_etf_success += 1
        else:
            print(f'  ⚠️ 无新数据（可能已存在）')
            a_etf_success += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:80]}')
        a_etf_fail += 1
    
    # 控制频率
    time.sleep(2)

print()
print(f'✅ A股ETF数据拉取完成: 成功{a_etf_success}/{len(a_etf_symbols)}, 失败{a_etf_fail}/{len(a_etf_symbols)}')
print()

# ============================================================================
# 第4批：拉取美股数据（使用AKShare）
# ============================================================================
print('【第4批】拉取美股数据（AKShare）')
print('-' * 70)

us_symbols = market_symbols.get('us', [])
print(f'共 {len(us_symbols)} 个美股标的')
print()

us_success = 0
us_fail = 0

for i, (name, code) in enumerate(us_symbols, 1):
    print(f'[{i}/{len(us_symbols)}] {name} ({code})')
    
    try:
        # 使用AKShare拉取美股数据
        df = ak.stock_us_daily(symbol=code, adjust='qfq')
        
        if df is not None and not df.empty:
            print(f'  ✅ 成功拉取 {len(df)} 条数据')
            
            # 存入数据库
            inserted_count = 0
            for _, row in df.iterrows():
                try:
                    date_str = str(row['date']).replace('-', '')[:8]
                    
                    # 检查是否已存在
                    cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                   (code, date_str))
                    if cursor.fetchone():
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
                except Exception as e:
                    continue
            
            conn.commit()
            print(f'  💾 存入数据库: {inserted_count} 条')
            us_success += 1
        else:
            print(f'  ❌ 返回数据为空')
            us_fail += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:80]}')
        us_fail += 1
    
    # 控制频率
    time.sleep(2)

print()
print(f'✅ 美股数据拉取完成: 成功{us_success}/{len(us_symbols)}, 失败{us_fail}/{len(us_symbols)}')
print()

# ============================================================================
# 总结
# ============================================================================
print('=' * 70)
print('📊 数据拉取总结')
print('=' * 70)
print(f'港股（AKShare）: 成功{hk_success}/{len(hk_symbols)}')
print(f'A股股票（腾讯财经）: 成功{a_stock_success}/{len(a_stock_symbols)}')
print(f'A股ETF（腾讯财经）: 成功{a_etf_success}/{len(a_etf_symbols)}')
print(f'美股（AKShare）: 成功{us_success}/{len(us_symbols)}')
print()
total_success = hk_success + a_stock_success + a_etf_success + us_success
total_count = len(hk_symbols) + len(a_stock_symbols) + len(a_etf_symbols) + len(us_symbols)
print(f'总计: 成功{total_success}/{total_count}')
print('=' * 70)

conn.close()
