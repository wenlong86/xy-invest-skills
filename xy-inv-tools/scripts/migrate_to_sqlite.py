#!/usr/bin/env python3
"""
向阳投资大脑 - 数据迁移脚本
将JSON文件数据迁移到SQLite数据库
"""

import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

# 数据库路径
SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
DB_PATH = DATA_DIR / "investment_brain.db"


def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def migrate_macro_data():
    """
    迁移宏观数据
    从 data/macro_*.json 迁移到 macro_indicators 和 macro_summary 表
    """
    print("\n" + "="*60)
    print("📊 迁移宏观数据")
    print("="*60)
    
    # 查找所有宏观数据JSON文件
    macro_files = sorted(DATA_DIR.glob("macro_*.json"))
    
    if not macro_files:
        print("⚠️  未找到宏观数据JSON文件")
        return
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    total_indicators = 0
    total_summaries = 0
    
    for json_file in macro_files:
        print(f"\n📄 处理文件: {json_file.name}")
        
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        date = data.get('date', '')
        last_update = data.get('last_update', '')
        indicators = data.get('indicators', {})
        composite_score = data.get('composite_score', 0)
        macro_label = data.get('macro_label', '')
        
        # 插入各项指标
        for indicator_name, indicator_data in indicators.items():
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO macro_indicators 
                    (date, indicator_name, value, status, note)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    date,
                    indicator_name,
                    indicator_data.get('value'),
                    indicator_data.get('status'),
                    indicator_data.get('note')
                ))
                total_indicators += 1
            except Exception as e:
                print(f"   ❌ 插入指标失败: {indicator_name} - {e}")
        
        # 插入摘要数据
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO macro_summary 
                (date, composite_score, macro_label, last_update)
                VALUES (?, ?, ?, ?)
            ''', (date, composite_score, macro_label, last_update))
            total_summaries += 1
            print(f"   ✅ 已迁移: {date} - {len(indicators)}项指标, 评分:{composite_score}")
        except Exception as e:
            print(f"   ❌ 插入摘要失败: {date} - {e}")
    
    conn.commit()
    conn.close()
    
    print(f"\n✅ 宏观数据迁移完成: {total_indicators}条指标, {total_summaries}条摘要")


def migrate_sentiment_data():
    """
    迁移情绪数据
    从 data/sentiment_*.json 迁移到 market_sentiment 表
    """
    print("\n" + "="*60)
    print("📊 迁移情绪数据")
    print("="*60)
    
    # 查找所有情绪数据JSON文件
    sentiment_files = sorted(DATA_DIR.glob("sentiment_*.json"))
    
    if not sentiment_files:
        print("⚠️  未找到情绪数据JSON文件")
        return
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    total_records = 0
    
    for json_file in sentiment_files:
        print(f"\n📄 处理文件: {json_file.name}")
        
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        date = data.get('date', '')
        total_stocks = data.get('total_stocks', 0)
        up_count = data.get('up_count', 0)
        down_count = data.get('down_count', 0)
        flat_count = data.get('flat_count', 0)
        limit_up = data.get('limit_up', 0)
        limit_down = data.get('limit_down', 0)
        up_ratio = data.get('up_ratio', 0)
        sentiment_score = data.get('sentiment_score', 50)
        sentiment_label = data.get('sentiment_label', '')
        last_update = data.get('last_update', datetime.now().isoformat())
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO market_sentiment 
                (date, total_stocks, up_count, down_count, flat_count, 
                 limit_up, limit_down, up_ratio, sentiment_score, 
                 sentiment_label, last_update)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                date, total_stocks, up_count, down_count, flat_count,
                limit_up, limit_down, up_ratio, sentiment_score,
                sentiment_label, last_update
            ))
            total_records += 1
            print(f"   ✅ 已迁移: {date} - 情绪评分:{sentiment_score}")
        except Exception as e:
            print(f"   ❌ 插入失败: {date} - {e}")
    
    conn.commit()
    conn.close()
    
    print(f"\n✅ 情绪数据迁移完成: {total_records}条记录")


def migrate_stop_loss_config():
    """
    迁移止损配置数据
    从 data/stop_loss_config.json 迁移到数据库
    注意：止损配置暂时保留JSON格式，因为需要频繁更新
    这里只做数据归档
    """
    print("\n" + "="*60)
    print("📊 检查止损配置数据")
    print("="*60)
    
    json_file = DATA_DIR / "stop_loss_config.json"
    
    if not json_file.exists():
        print("⚠️  未找到止损配置JSON文件")
        return
    
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"📄 止损配置文件存在: {len(data)}项配置")
    print("   ℹ️  止损配置暂保留JSON格式（需要频繁更新）")
    print("   ℹ️  stop_loss_checks 表已创建，用于记录检查历史")


def show_migration_summary():
    """显示迁移后的数据统计"""
    print("\n" + "="*60)
    print("📊 数据迁移统计")
    print("="*60)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 统计各表数据
    tables = [
        "macro_indicators",
        "macro_summary", 
        "market_sentiment",
        "stop_loss_checks",
        "strategy_signals",
        "backtest_results"
    ]
    
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
        count = cursor.fetchone()['count']
        print(f"   • {table}: {count}条记录")
    
    conn.close()


def main():
    """执行所有迁移"""
    print("="*60)
    print("🔄 向阳投资大脑 - 数据迁移")
    print("="*60)
    print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. 迁移宏观数据
    migrate_macro_data()
    
    # 2. 迁移情绪数据
    migrate_sentiment_data()
    
    # 3. 检查止损配置
    migrate_stop_loss_config()
    
    # 4. 显示迁移统计
    show_migration_summary()
    
    print("\n" + "="*60)
    print("✅ 数据迁移完成！")
    print("="*60)
    print(f"⏰ 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
