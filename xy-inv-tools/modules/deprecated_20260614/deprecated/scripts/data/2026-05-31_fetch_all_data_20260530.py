# ⚠️ 已废弃 - 2026-05-31
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量拉取数据脚本（2026-05-30专用版）

数据拉取全貌文档: docs/data_source_research/DATA_FETCH_OVERVIEW.md

当前推荐数据源：
- 港股：AKShare (ak.stock_hk_hist) - 2004年起
- A股股票：腾讯财经 (fqkline接口，按年份分批) - 2015年起
- A股ETF：腾讯财经 (fqkline接口，按年份分批) - 2015年起
- 美股：AKShare (ak.stock_us_daily) - 2001年起

详见：docs/data_source_research/DATA_FETCH_OVERVIEW.md

数据源调研报告:
- 数据源探索报告: data/openclaw/data_exploration/daily/2026-05-28_数据源探索.md
- 多数据源聚合框架: modules/data_fetch/multi_source_fetcher.py
- 学习报告目录: docs/learning/
- 数据源专项: docs/data_source_research/README.md

创建时间: 2026-05-30
创建人: [xl]小龙

---
修改记录:
2026-05-30 [xl]小龙: 创建专用拉取脚本
  - 修改原因: 发现Tushare港股接口频率限制严格（1次/分钟），不适合批量拉取
  - 数据源策略: 港股用AKShare，A股用Tushare，A股ETF用腾讯财经
2026-05-30 [xl]小龙: 更新数据拉取全貌文档引用
  - 修改原因: 向阳要求所有抓取脚本必须引用唯一的数据拉取全貌文档
  - 添加内容: 在文档字符串顶部添加数据拉取全貌文档链接
  - 重要发现: 腾讯财经API可以按年份分批拉取历史数据（2015年起）
---
"""

import os
import sys
import json
import time
import sqlite3
import akshare as ak
import tushare as ts
import urllib.request
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# 读取Tushare token
with open('config/openclaw/tushare_token.txt', 'r') as f:
    TUSHARE_TOKEN = f.read().strip()

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

# 连接数据库
conn = sqlite3.connect('data/openclaw/investment_brain.db')
cursor = conn.cursor()

# 读取symbols.json
with open('config/shared/symbols.json', 'r', encoding='utf-8') as f:
    symbols = json.load(f)

print('=' * 70)
print('🚀 批量拉取数据（2026-05-30专用版）')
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
# 第1批：拉取港股数据（使用AKShare）
# ============================================================================
print('【第1批】拉取港股数据（AKShare）')
print('-' * 70)

hk_symbols = market_symbols.get('hk', [])
print(f'共 {len(hk_symbols)} 个港股标的')
print()

hk_success = 0
hk_fail = 0

for i, (name, code) in enumerate(hk_symbols, 1):
    print(f'[{i}/{len(hk_symbols)}] {name} ({code})')
    
    try:
        # 使用AKShare拉取港股数据
        stock_code = code.replace('hk', '').replace('HK.', '')
        
        # 拉取数据（从2015-01-01开始）
        df = ak.stock_hk_hist(symbol=stock_code, period='daily', start_date='20150101', end_date='20260530', adjust='qfq')
        
        if df is not None and not df.empty:
            print(f'  ✅ 成功拉取 {len(df)} 条数据')
            print(f'  最早日期: {df.iloc[0]["日期"]}')
            print(f'  最晚日期: {df.iloc[-1]["日期"]}')
            
            # 存入数据库
            inserted_count = 0
            for _, row in df.iterrows():
                try:
                    date_str = str(row['日期']).replace('-', '')
                    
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
                        float(row['开盘']) if row['开盘'] else 0,
                        float(row['收盘']) if row['收盘'] else 0,
                        float(row['最高']) if row['最高'] else 0,
                        float(row['最低']) if row['最低'] else 0,
                        float(row['成交量']) if row['成交量'] else 0,
                        'akshare',
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ))
                    inserted_count += 1
                except Exception as e:
                    continue
            
            conn.commit()
            print(f'  💾 存入数据库: {inserted_count} 条')
            hk_success += 1
        else:
            print(f'  ❌ 返回数据为空')
            hk_fail += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:80]}')
        hk_fail += 1
    
    # 控制频率
    time.sleep(2)

print()
print(f'✅ 港股数据拉取完成: 成功{hk_success}/{len(hk_symbols)}, 失败{hk_fail}/{len(hk_symbols)}')
print()

# ============================================================================
# 第2批：拉取A股股票数据（使用Tushare）
# ============================================================================
print('【第2批】拉取A股股票数据（Tushare）')
print('-' * 70)

a_stock_symbols = market_symbols.get('a_stock', [])
print(f'共 {len(a_stock_symbols)} 个A股股票标的')
print()

a_stock_success = 0
a_stock_fail = 0

for i, (name, code) in enumerate(a_stock_symbols, 1):
    print(f'[{i}/{len(a_stock_symbols)}] {name} ({code})')
    
    try:
        # 构造Tushare代码格式
        tushare_code = code.replace('sh', '.SH').replace('sz', '.SZ')
        if '.' not in tushare_code:
            # 纯数字，需要判断市场
            if code.startswith('6'):
                tushare_code = code + '.SH'
            else:
                tushare_code = code + '.SZ'
        
        # 拉取数据（从2015-01-01开始）
        df = pro.daily(ts_code=tushare_code, start_date='20150101', end_date='20260530')
        
        if df is not None and not df.empty:
            # 按日期排序（从早到晚）
            df = df.sort_values('trade_date')
            
            print(f'  ✅ 成功拉取 {len(df)} 条数据')
            print(f'  最早日期: {df.iloc[0]["trade_date"]}')
            print(f'  最晚日期: {df.iloc[-1]["trade_date"]}')
            
            # 存入数据库
            inserted_count = 0
            for _, row in df.iterrows():
                try:
                    # 检查是否已存在
                    cursor.execute('SELECT id FROM market_klines WHERE symbol=? AND date=?', 
                                   (code, row['trade_date']))
                    if cursor.fetchone():
                        continue
                    
                    cursor.execute('''
                        INSERT INTO market_klines 
                        (symbol, date, open, high, low, close, volume, source, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        code,
                        row['trade_date'],
                        float(row['open']) if row['open'] else 0,
                        float(row['high']) if row['high'] else 0,
                        float(row['low']) if row['low'] else 0,
                        float(row['close']) if row['close'] else 0,
                        float(row['vol']) if row['vol'] else 0,
                        'tushare',
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ))
                    inserted_count += 1
                except Exception as e:
                    continue
            
            conn.commit()
            print(f'  💾 存入数据库: {inserted_count} 条')
            a_stock_success += 1
        else:
            print(f'  ❌ 返回数据为空')
            a_stock_fail += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:80]}')
        a_stock_fail += 1
    
    # 控制频率（Tushare A股接口频率限制较宽松，但还是要控制）
    time.sleep(1)

print()
print(f'✅ A股股票数据拉取完成: 成功{a_stock_success}/{len(a_stock_symbols)}, 失败{a_stock_fail}/{len(a_stock_symbols)}')
print()

# ============================================================================
# 第3批：拉取A股ETF数据（使用腾讯财经）
# ============================================================================
print('【第3批】拉取A股ETF数据（腾讯财经）')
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
        
        # 拉取数据（最多500条）
        url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,,,500,qfq'
        
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'Mozilla/5.0')
        response = urllib.request.urlopen(req, timeout=10)
        data = json.loads(response.read().decode('utf-8'))
        
        if data.get('code') == 0:
            stock_data = data.get('data', {}).get(tencent_code, {})
            qfqday = stock_data.get('qfqday', [])
            
            if qfqday:
                print(f'  ✅ 成功拉取 {len(qfqday)} 条数据')
                print(f'  最早日期: {qfqday[0][0]}')
                print(f'  最晚日期: {qfqday[-1][0]}')
                
                # 存入数据库
                inserted_count = 0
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
                        inserted_count += 1
                    except Exception as e:
                        continue
                
                conn.commit()
                print(f'  💾 存入数据库: {inserted_count} 条')
                a_etf_success += 1
            else:
                print(f'  ❌ qfqday数据为空')
                a_etf_fail += 1
        else:
            print(f'  ❌ 返回错误: code={data.get("code")}')
            a_etf_fail += 1
    
    except Exception as e:
        print(f'  ❌ 拉取失败: {str(e)[:80]}')
        a_etf_fail += 1
    
    # 控制频率
    time.sleep(2)

print()
print(f'✅ A股ETF数据拉取完成: 成功{a_etf_success}/{len(a_etf_symbols)}, 失败{a_etf_fail}/{len(a_etf_symbols)}')
print()

# ============================================================================
# 总结
# ============================================================================
print('=' * 70)
print('📊 数据拉取总结')
print('=' * 70)
print(f'港股（AKShare）: 成功{hk_success}/{len(hk_symbols)}')
print(f'A股股票（Tushare）: 成功{a_stock_success}/{len(a_stock_symbols)}')
print(f'A股ETF（腾讯财经）: 成功{a_etf_success}/{len(a_etf_symbols)}')
print(f'总计: 成功{hk_success + a_stock_success + a_etf_success}/{len(hk_symbols) + len(a_stock_symbols) + len(a_etf_symbols)}')
print('=' * 70)

conn.close()
