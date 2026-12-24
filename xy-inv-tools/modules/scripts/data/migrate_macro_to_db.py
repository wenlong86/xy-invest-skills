#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
宏观数据迁移脚本：从JSON文件导入到SQLite数据库

背景：
- 宏观数据之前存储在JSON文件中（data/openclaw/macro/）
- 现在需要统一存储到investment_brain.db数据库中
- 便于历史数据查询和分析

数据源调研报告:
- 数据源探索报告: data/openclaw/data_exploration/daily/2026-05-28_数据源探索.md
- 多数据源聚合框架: modules/data_fetch/multi_source_fetcher.py
- 学习报告目录: docs/learning/

创建时间: 2026-05-31
创建人: [xl]小龙
"""

import json
import sqlite3
import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到sys.path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from skills.xy_inv_tools.modules.core.path_config import DATA_PATH

def migrate_macro_data():
    """迁移宏观数据从JSON文件到数据库"""
    
    # 数据库路径
    db_path = Path(DATA_PATH) / "investment_brain.db"
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # JSON文件路径
    macro_dir = Path(DATA_PATH) / "macro"
    
    if not macro_dir.exists():
        print(f"❌ 宏观数据目录不存在: {macro_dir}")
        return
    
    # 查找所有JSON文件
    json_files = sorted(macro_dir.glob("macro_*.json"))
    
    print(f"找到 {len(json_files)} 个宏观数据JSON文件")
    
    total_records = 0
    
    for json_file in json_files:
        print(f"\n处理文件: {json_file.name}")
        
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            date = data.get('date', '')
            if len(date) == 8:  # YYYYMMDD格式
                date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
            
            indicators = data.get('indicators', {})
            
            for indicator_name, indicator_data in indicators.items():
                value = indicator_data.get('value')
                status = indicator_data.get('status', '正常')
                note = indicator_data.get('note', '')
                source = indicator_data.get('source', '')
                fetch_time = indicator_data.get('fetch_time', '')
                data_date = indicator_data.get('data_date')
                
                # 判断粒度
                if data_date:
                    granularity = 'monthly'  # 有data_date字段说明是月频数据
                else:
                    granularity = 'daily'  # 日频数据
                
                # 插入数据库
                try:
                    cursor.execute("""
                        INSERT OR IGNORE INTO macro_indicators 
                        (date, indicator, value, granularity, data_date, source, fetch_time, status, note)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (date, indicator_name, value, granularity, data_date, source, fetch_time, status, note))
                    
                    if cursor.rowcount > 0:
                        total_records += 1
                        print(f"  ✅ {indicator_name}: {value} ({granularity})")
                
                except Exception as e:
                    print(f"  ❌ 插入失败 {indicator_name}: {e}")
        
        except Exception as e:
            print(f"❌ 读取文件失败 {json_file.name}: {e}")
    
    conn.commit()
    conn.close()
    
    print(f"\n✅ 迁移完成！共导入 {total_records} 条记录")

if __name__ == "__main__":
    migrate_macro_data()
