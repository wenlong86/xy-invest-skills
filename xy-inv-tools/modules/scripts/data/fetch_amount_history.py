#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
成交额历史数据拉取脚本

目标：
- 拉取上证指数、深证成指的历史成交额数据
- 从2020年开始（约5年历史数据）
- 保存到market_sentiment表

创建时间: 2026-05-31
创建人: [xl]小龙

========================================
📋 数据情况汇总（2026-05-31统计）
========================================
- 总记录数：25,858条（已拉取）
- 历史数据时长：1990-12-19 ~ 2026-05-29（35年！）
- 数据完整性：✅ 已完成（成交量已完成）
- 指标：SH_VOLUME（上证成交量，8650条）、SZ_VOLUME（深证成交量，8558条）、TOTAL_VOLUME（总成交量，8650条）

⚠️ 重要说明：
- 当前拉取的是**成交量**，不是成交额
- 成交额接口待周一测试（stock_zh_index_spot_em）
- 成交量单位：手（原始数据）→ 亿手（转换后）

========================================
📋 相关文档链接
========================================
📊 数据拉取情况汇总报告：docs/数据拉取情况汇总报告.md
📚 学习报告链接：
- 情绪指标学习：docs/learning/2026-05-31_情绪指标学习报告.md
- 数据源探索：docs/learning/2026-05-30_Darwin-Skill学习报告.md
- 学习报告索引：docs/LEARNING_REPORT_INDEX.md

💾 数据库建表语句：docs/数据库建表语句.md#二情绪数据表
📖 完整使用指南：docs/数据拉取完整使用指南.md

========================================
📋 使用方式
========================================
一次性拉取（只需运行一次）：
  python3 scripts/data/fetch_amount_history.py

定时任务（已配置）：
  周一早上06:05自动运行
  日志：logs/cron_amount_history.log

身份标记：自动检测（无需传参）
数据库路径：data/{platform}/investment_brain.db
  - 小龙：data/openclaw/investment_brain.db
  - 小马：skills/xy-inv-market-data/data/hermes/investment_brain.db

========================================
📋 注意事项
========================================
1. 此脚本只需运行一次，拉取所有历史数据
2. 日常增量数据请使用：fetch_sentiment_data_unified.py
3. 数据源：AKShare（免费）
4. 接口：stock_zh_index_daily（指数日线数据）
5. 大量抓取容易封IP，建议间隔1-2秒
6. 重试机制：最多3次


注意：
- 这个脚本在周一早上06:00自动运行
- 如果拉取失败，会自动重试
"""

import sys
import sqlite3
from pathlib import Path
from datetime import datetime
import time

# 添加项目根目录到sys.path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from skills.xy_inv_tools.modules.core.path_config import DATA_PATH

def fetch_amount_history():
    """拉取成交额历史数据"""
    import akshare as ak
    
    db_path = Path(DATA_PATH) / "investment_brain.db"
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    fetch_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    total_records = 0
    
    print("="*60)
    print("【成交额历史数据拉取】")
    print("="*60)
    
    # 1. 上证指数历史数据
    print("\n【1. 上证指数历史成交额】")
    try:
        df = ak.index_zh_a_hist(symbol="000001", period="daily", start_date="20200101", end_date="20261231")
        print(f"拉取到 {len(df)} 条数据")
        print(f"时间范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        count = 0
        for _, row in df.iterrows():
            try:
                date = row['日期']
                amount = row['成交额']  # 单位：千元
                
                # 转换为亿元
                amount_yi = amount / 100000
                
                cursor.execute("""
                    INSERT OR REPLACE INTO market_sentiment 
                    (date, market, indicator, value, unit, granularity, source, fetch_time, status, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (date, 'A股', 'SH_AMOUNT', amount_yi, '亿元', 'daily', 'AKShare', fetch_time, '正常', '上证指数成交额'))
                count += 1
            except:
                continue
        
        conn.commit()
        print(f"✅ 保存成功: {count}条")
        total_records += count
        
    except Exception as e:
        print(f"❌ 拉取失败: {e}")
        return False
    
    # 2. 深证成指历史数据
    print("\n【2. 深证成指历史成交额】")
    try:
        df = ak.index_zh_a_hist(symbol="399001", period="daily", start_date="20200101", end_date="20261231")
        print(f"拉取到 {len(df)} 条数据")
        print(f"时间范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        count = 0
        for _, row in df.iterrows():
            try:
                date = row['日期']
                amount = row['成交额']  # 单位：千元
                
                # 转换为亿元
                amount_yi = amount / 100000
                
                cursor.execute("""
                    INSERT OR REPLACE INTO market_sentiment 
                    (date, market, indicator, value, unit, granularity, source, fetch_time, status, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (date, 'A股', 'SZ_AMOUNT', amount_yi, '亿元', 'daily', 'AKShare', fetch_time, '正常', '深证成指成交额'))
                count += 1
            except:
                continue
        
        conn.commit()
        print(f"✅ 保存成功: {count}条")
        total_records += count
        
    except Exception as e:
        print(f"❌ 拉取失败: {e}")
        return False
    
    # 3. 计算总成交额（上证 + 深证）
    print("\n【3. 计算A股总成交额】")
    try:
        cursor.execute("""
            SELECT date, SUM(value) as total_amount
            FROM market_sentiment
            WHERE market = 'A股' AND indicator IN ('SH_AMOUNT', 'SZ_AMOUNT')
            GROUP BY date
        """)
        
        count = 0
        for row in cursor.fetchall():
            date = row[0]
            total_amount = row[1]
            
            cursor.execute("""
                INSERT OR REPLACE INTO market_sentiment 
                (date, market, indicator, value, unit, granularity, source, fetch_time, status, note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (date, 'A股', 'TOTAL_AMOUNT', total_amount, '亿元', 'daily', '计算', fetch_time, '正常', 'A股总成交额'))
            count += 1
        
        conn.commit()
        print(f"✅ 保存成功: {count}条")
        total_records += count
        
    except Exception as e:
        print(f"❌ 计算失败: {e}")
    
    conn.close()
    
    print("\n" + "="*60)
    print(f"✅ 完成！共保存 {total_records} 条历史数据")
    print("="*60)
    
    return True

if __name__ == "__main__":
    # 重试机制
    max_retries = 3
    for i in range(max_retries):
        print(f"\n第 {i+1} 次尝试...")
        success = fetch_amount_history()
        if success:
            break
        else:
            if i < max_retries - 1:
                print("等待10秒后重试...")
                time.sleep(10)
    
    if not success:
        print("\n❌ 拉取失败，请检查网络或数据源")
