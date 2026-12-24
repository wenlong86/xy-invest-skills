#!/usr/bin/env python3
"""
Symbol命名统一迁移脚本

功能：将数据库中的港股代码统一迁移为中文名称

修改原因：解决报告中腾讯控股重复问题
问题现象：配置用名称、数据库用代码，导致重复
解决方案：统一使用中文名称
修改时间：2026-06-12
修改人：[xl]小龙
"""

import json
import sqlite3
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 读取映射表
symbols_file = PROJECT_ROOT / "config/shared/symbols.json"
with open(symbols_file, 'r', encoding='utf-8') as f:
    symbols = json.load(f)

# 创建代码→名称映射
code_to_name = {}
for name, info in symbols.items():
    if isinstance(info, dict) and 'code' in info:
        code_to_name[info['code']] = name

print("=== Symbol命名统一迁移 ===")
print(f"映射表: {len(code_to_name)} 个标的")
print("")

# 连接数据库
db_path = PROJECT_ROOT / "data/openclaw/investment_brain.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 查询需要迁移的表
tables_to_migrate = [
    "market_klines",
    "stock_scores",
    "strategy_signals"
]

# 统计迁移结果
migration_stats = {}

for table in tables_to_migrate:
    try:
        # 检查表是否存在
        cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
        if not cursor.fetchone():
            print(f"⚠️  表 {table} 不存在，跳过")
            continue
        
        # 统计迁移前的记录数
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        before_count = cursor.fetchone()[0]
        
        # 执行迁移
        migrated = 0
        for code, name in code_to_name.items():
            # 只迁移港股代码（hk开头）
            if code.startswith('hk'):
                cursor.execute(f"UPDATE {table} SET symbol = ? WHERE symbol = ?", (name, code))
                if cursor.rowcount > 0:
                    migrated += cursor.rowcount
                    print(f"  {table}: {code} → {name} ({cursor.rowcount}条)")
        
        conn.commit()
        
        # 统计迁移后的记录数
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        after_count = cursor.fetchone()[0]
        
        migration_stats[table] = {
            "before": before_count,
            "after": after_count,
            "migrated": migrated
        }
        
        print(f"✅ {table} 迁移完成: {migrated}条记录")
        
    except Exception as e:
        print(f"❌ {table} 迁移失败: {e}")
        conn.rollback()

conn.close()

# 打印统计结果
print("")
print("=== 迁移统计 ===")
for table, stats in migration_stats.items():
    print(f"{table}:")
    print(f"  迁移前: {stats['before']}条")
    print(f"  迁移后: {stats['after']}条")
    print(f"  已迁移: {stats['migrated']}条")

print("")
print("✅ 迁移完成！")
