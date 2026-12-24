#!/usr/bin/env python3
"""
持仓历史数据迁移脚本
将 positions_history/*.json 文件迁移到 SQLite 数据库
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

# 数据目录
SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
HISTORY_DIR = DATA_DIR / "positions_history"

# 导入数据库助手
sys.path.insert(0, str(SKILL_DIR / "modules"))
from db_helper import PositionHistoryDB


def migrate_position_history():
    """
    迁移持仓历史数据
    从 positions_history/*.json 迁移到 position_history 表
    """
    print("\n" + "="*60)
    print("📊 迁移持仓历史数据")
    print("="*60)
    
    # 检查历史目录是否存在
    if not HISTORY_DIR.exists():
        print("⚠️  未找到持仓历史目录")
        return
    
    # 查找所有历史快照JSON文件
    history_files = sorted(HISTORY_DIR.glob("*.json"))
    
    if not history_files:
        print("⚠️  未找到持仓历史JSON文件")
        return
    
    total_records = 0
    
    for json_file in history_files:
        print(f"\n📄 处理文件: {json_file.name}")
        
        # 从文件名提取日期 (YYYY-MM-DD.json)
        date = json_file.stem
        
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 准备数据库记录
        summary_parts = []
        market_breakdown = {}
        
        # 注意：配置文件中的allocation是占总持仓的比例，需要乘以总仓位转换为占总资金的比例
        total_position_pct = 0.65  # 总仓位65%
        
        for category in data.get("portfolio", []):
            cat_name = category.get("category", "")
            allocation = category.get("allocation", 0)
            # 转换为占总资金的比例
            actual_allocation = allocation * total_position_pct
            summary_parts.append(f"{cat_name}{actual_allocation:.2f}%")
            market_breakdown[cat_name] = actual_allocation
        
        snapshot_time = data.get("updated_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        
        db_record = {
            "date": date,
            "snapshot_time": snapshot_time,
            "data": json.dumps(data, ensure_ascii=False),
            "summary": ", ".join(summary_parts),
            "total_allocation": total_position_pct * 100,  # 实际总仓位65%
            "market_breakdown": json.dumps(market_breakdown, ensure_ascii=False)
        }
        
        try:
            record_id = PositionHistoryDB.save_position(db_record)
            total_records += 1
            print(f"   ✅ 已迁移: {date} - {', '.join(summary_parts)}")
        except Exception as e:
            print(f"   ❌ 迁移失败: {date} - {e}")
    
    print(f"\n✅ 持仓历史迁移完成: {total_records}条记录")


def show_position_history():
    """显示持仓历史数据"""
    print("\n" + "="*60)
    print("📊 持仓历史数据")
    print("="*60)
    
    history = PositionHistoryDB.get_position_history(limit=10)
    
    if not history:
        print("⚠️  暂无持仓历史数据")
        return
    
    for record in history:
        print(f"\n📅 {record['date']} - {record['snapshot_time']}")
        print(f"   摘要: {record['summary']}")


def main():
    """主函数"""
    print("="*60)
    print("🔄 持仓历史数据迁移")
    print("="*60)
    print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. 迁移持仓历史数据
    migrate_position_history()
    
    # 2. 显示迁移结果
    show_position_history()
    
    print("\n" + "="*60)
    print("✅ 迁移完成！")
    print("="*60)
    print(f"⏰ 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
