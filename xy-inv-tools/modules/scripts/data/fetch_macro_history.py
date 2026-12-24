#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
宏观数据历史数据拉取脚本

背景：
- 向阳发现宏观数据应该有历史数据
- 探索发现AKShare的宏观指标接口确实有历史数据
- PMI有20年历史数据（2005-2025）
- CPI有39年历史数据（1986-2025）

目标：拉取所有宏观指标的历史数据并保存到数据库

========================================
📋 数据情况汇总（2026-05-31统计）
========================================
- 总记录数：1,549条（已拉取）
- 历史数据时长：1986-02-01 ~ 2026-05-31（39年！）
- 数据完整性：✅ 已完成
- 最长历史数据：CPI（1986年开始，39年）
- 主要指标：CPI（468条）、PMI（251条）、PPI（357条）、M2（336条）

========================================
📋 相关文档链接
========================================
📚 学习报告链接：
- 宏观数据应用：docs/learning/（待补充）.md
- 数据源探索：docs/learning/2026-05-30_Darwin-Skill学习报告.md
- 学习报告索引：docs/LEARNING_REPORT_INDEX.md

📊 数据拉取情况汇总报告：docs/数据拉取情况汇总报告.md
💾 数据库建表语句：docs/数据库建表语句.md#三宏观数据表
📖 完整使用指南：docs/数据拉取完整使用指南.md

========================================
📋 使用方式
========================================
一次性拉取（只需运行一次）：
  python3 scripts/data/fetch_macro_history.py

身份标记：自动检测（无需传参）
数据库路径：data/{platform}/investment_brain.db
  - 小龙：data/openclaw/investment_brain.db
  - 小马：skills/xy-inv-market-data/data/hermes/investment_brain.db

========================================
📋 注意事项
========================================
1. 此脚本只需运行一次，拉取所有历史数据
2. 日常增量数据请使用：fetch_macro_data_unified.py
3. 数据源：AKShare（免费）
4. 接口：macro_china_pmi_yearly / macro_china_cpi_yearly 等
5. 避免高频请求，建议间隔1-2秒


创建时间: 2026-05-31
创建人: [xl]小龙
"""

import sys
import sqlite3
from pathlib import Path
from datetime import datetime

# 添加项目根目录到sys.path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from skills.xy_inv_tools.modules.core.path_config import DATA_PATH

def fetch_all_macro_history():
    """拉取所有宏观指标的历史数据"""
    import akshare as ak
    
    db_path = Path(DATA_PATH) / "investment_brain.db"
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    fetch_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    total_records = 0
    
    print("="*60)
    print("【宏观数据历史数据拉取】")
    print("="*60)
    
    # 1. PMI（采购经理指数）
    print("\n【1. PMI（采购经理指数）】")
    try:
        df = ak.macro_china_pmi_yearly()
        print(f"拉取到 {len(df)} 条数据")
        print(f"时间范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        count = 0
        for _, row in df.iterrows():
            try:
                date_str = row['日期']
                value = row['今值']
                
                # 转换日期格式
                if isinstance(date_str, str):
                    date = date_str.split()[0] if ' ' in date_str else date_str
                else:
                    date = str(date_str)
                
                # 提取年月
                year_month = date[:7]  # 2025-08
                data_date = f"{year_month}-01"  # 2025-08-01
                
                cursor.execute("""
                    INSERT OR REPLACE INTO macro_indicators 
                    (date, indicator, value, granularity, data_date, source, fetch_time, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (datetime.now().strftime('%Y-%m-%d'), 'PMI', float(value) if value else None, 
                      'monthly', data_date, 'AKShare', fetch_time, '中国官方制造业PMI'))
                
                count += 1
            except:
                continue
        
        conn.commit()
        print(f"✅ 保存成功: {count}条")
        total_records += count
        
    except Exception as e:
        print(f"❌ 拉取失败: {e}")
    
    # 2. CPI（消费者物价指数）
    print("\n【2. CPI（消费者物价指数）】")
    try:
        df = ak.macro_china_cpi_yearly()
        print(f"拉取到 {len(df)} 条数据")
        print(f"时间范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        count = 0
        for _, row in df.iterrows():
            try:
                date_str = row['日期']
                value = row['今值']
                
                if isinstance(date_str, str):
                    date = date_str.split()[0] if ' ' in date_str else date_str
                else:
                    date = str(date_str)
                
                year_month = date[:7]
                data_date = f"{year_month}-01"
                
                cursor.execute("""
                    INSERT OR REPLACE INTO macro_indicators 
                    (date, indicator, value, granularity, data_date, source, fetch_time, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (datetime.now().strftime('%Y-%m-%d'), 'CPI_YOY', float(value) if value else None, 
                      'monthly', data_date, 'AKShare', fetch_time, '中国CPI年率'))
                
                count += 1
            except:
                continue
        
        conn.commit()
        print(f"✅ 保存成功: {count}条")
        total_records += count
        
    except Exception as e:
        print(f"❌ 拉取失败: {e}")
    
    # 3. PPI（生产者物价指数）
    print("\n【3. PPI（生产者物价指数）】")
    try:
        df = ak.macro_china_ppi_yearly()
        print(f"拉取到 {len(df)} 条数据")
        print(f"时间范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        count = 0
        for _, row in df.iterrows():
            try:
                date_str = row['日期']
                value = row['今值']
                
                if isinstance(date_str, str):
                    date = date_str.split()[0] if ' ' in date_str else date_str
                else:
                    date = str(date_str)
                
                year_month = date[:7]
                data_date = f"{year_month}-01"
                
                cursor.execute("""
                    INSERT OR REPLACE INTO macro_indicators 
                    (date, indicator, value, granularity, data_date, source, fetch_time, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (datetime.now().strftime('%Y-%m-%d'), 'PPI_YOY', float(value) if value else None, 
                      'monthly', data_date, 'AKShare', fetch_time, '中国PPI年率'))
                
                count += 1
            except:
                continue
        
        conn.commit()
        print(f"✅ 保存成功: {count}条")
        total_records += count
        
    except Exception as e:
        print(f"❌ 拉取失败: {e}")
    
    # 4. M2（广义货币供应量）
    print("\n【4. M2（广义货币供应量）】")
    try:
        df = ak.macro_china_m2_yearly()
        print(f"拉取到 {len(df)} 条数据")
        print(f"时间范围: {df['日期'].iloc[0]} ~ {df['日期'].iloc[-1]}")
        
        count = 0
        for _, row in df.iterrows():
            try:
                date_str = row['日期']
                value = row['今值']
                
                if isinstance(date_str, str):
                    date = date_str.split()[0] if ' ' in date_str else date_str
                else:
                    date = str(date_str)
                
                year_month = date[:7]
                data_date = f"{year_month}-01"
                
                cursor.execute("""
                    INSERT OR REPLACE INTO macro_indicators 
                    (date, indicator, value, granularity, data_date, source, fetch_time, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (datetime.now().strftime('%Y-%m-%d'), 'M2_YOY', float(value) if value else None, 
                      'monthly', data_date, 'AKShare', fetch_time, '中国M2年率'))
                
                count += 1
            except:
                continue
        
        conn.commit()
        print(f"✅ 保存成功: {count}条")
        total_records += count
        
    except Exception as e:
        print(f"❌ 拉取失败: {e}")
    
    conn.close()
    
    print("\n" + "="*60)
    print(f"✅ 完成！共保存 {total_records} 条历史数据")
    print("="*60)

if __name__ == "__main__":
    fetch_all_macro_history()
