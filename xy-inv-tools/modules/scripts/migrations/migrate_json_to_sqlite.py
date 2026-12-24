#!/usr/bin/env python3
"""
数据迁移脚本 - 将JSON数据迁移到SQLite数据库
"""

import os
import sys
import json
import sqlite3
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_tools.modules.core.db_helper import MarketKlinesDB
from skills.xy_inv_tools.modules.core.path_config import DATA_PATH

DATA_DIR = os.path.expanduser("~/market-data/daily")
DB_PATH = os.path.join(DATA_PATH, "investment_brain.db")


def migrate_json_to_sqlite():
    """将所有JSON数据迁移到SQLite数据库"""
    
    print("=" * 60)
    print("📊 数据迁移脚本 - JSON → SQLite")
    print("=" * 60)
    
    # 获取所有JSON文件
    json_files = [f for f in os.listdir(DATA_DIR) if f.endswith('.json')]
    print(f"\n找到 {len(json_files)} 个JSON文件")
    
    # 统计
    total_records = 0
    success_count = 0
    failed_count = 0
    
    # 逐个文件迁移
    for json_file in json_files:
        symbol = json_file.replace('.json', '')
        filepath = os.path.join(DATA_DIR, json_file)
        
        print(f"\n⏳ 迁移 {symbol}...", end=" ")
        
        try:
            # 读取JSON数据
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            klines = data.get('data', [])
            
            if not klines:
                print("⚠️ 无数据")
                continue
            
            # 转换数据格式
            kline_records = []
            for k in klines:
                kline_records.append({
                    'symbol': symbol,
                    'date': k.get('date'),
                    'open': float(k.get('open', 0)),
                    'high': float(k.get('high', 0)),
                    'low': float(k.get('low', 0)),
                    'close': float(k.get('close', 0)),
                    'volume': float(k.get('volume', 0))
                })
            
            # 批量保存到SQLite
            count = MarketKlinesDB.save_klines_batch(kline_records)
            total_records += count
            success_count += 1
            print(f"✅ {count}条记录")
        
        except Exception as e:
            failed_count += 1
            print(f"❌ 失败: {str(e)[:30]}")
    
    # 显示统计
    print(f"\n{'='*60}")
    print(f"✅ 迁移完成")
    print(f"  - 成功: {success_count} 个文件")
    print(f"  - 失败: {failed_count} 个文件")
    print(f"  - 总记录: {total_records} 条")
    print("=" * 60)
    
    # 验证数据
    print("\n📊 验证数据...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM market_klines')
    total = cursor.fetchone()[0]
    print(f"  - SQLite总记录: {total} 条")
    
    cursor.execute('SELECT COUNT(DISTINCT symbol) FROM market_klines')
    symbols = cursor.fetchone()[0]
    print(f"  - 不同标的: {symbols} 个")
    
    conn.close()


if __name__ == "__main__":
    migrate_json_to_sqlite()
