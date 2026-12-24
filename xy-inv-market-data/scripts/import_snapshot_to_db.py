#!/usr/bin/env python3
"""
持仓快照导入数据库脚本

功能：
- 从JSON快照文件导入到portfolio_history.db
- 用于修复数据断层问题

使用方法：
    python3 scripts/data/import_snapshot_to_db.py --date 2026-06-12
    python3 scripts/data/import_snapshot_to_db.py --all  # 导入所有JSON文件

修改记录：
- 修改原因：持仓快照JSON和数据库不同步
- 问题现象：JSON文件有最新数据，但数据库停在昨天
- 解决方案：创建导入脚本，手动或定时同步
- 修改时间：2026-06-12
- 修改人：[xl]小龙
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# 脚本位置：xy-inv-market-data/scripts/import_snapshot_to_db.py
SKILL_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(SKILL_DIR))

from modules.data.portfolio_history import PortfolioHistoryDB
from modules.core.path_config import DATA_PATH


def import_snapshot_to_db(date: str, db: PortfolioHistoryDB) -> bool:
    """
    从JSON快照文件导入到数据库
    
    参数：
    - date: 日期（YYYY-MM-DD）
    - db: PortfolioHistoryDB实例
    
    返回：
    - 是否成功
    """
    snapshot_file = SKILL_DIR / "data" / "position_history" / f"{date}.json"
    
    if not snapshot_file.exists():
        print(f"❌ 快照文件不存在: {snapshot_file}")
        return False
    
    # 读取JSON快照
    with open(snapshot_file, 'r', encoding='utf-8') as f:
        snapshot = json.load(f)
    
    print(f"📥 导入快照: {date}")
    print("=" * 60)
    
    # 构建unified_config格式
    portfolio = {
        "total_allocation": 100,  # 默认满仓
        "portfolio": []
    }
    
    # 按类别分组
    categories = {}
    for pos in snapshot['positions']:
        category = pos.get('category', '其他')
        if category not in categories:
            categories[category] = []
        
        categories[category].append({
            "symbol": pos['symbol'],
            "code": pos['code'],
            "cost_price": pos['cost_price'],
            "current_price": pos['current_price'],
            "pnl_pct": pos['pnl_pct'],
            "allocation": pos['allocation'],
            "layer": pos.get('layer'),
            "layer_reason": pos.get('layer_reason')
        })
    
    # 构建portfolio结构
    for category_name, holdings in categories.items():
        portfolio['portfolio'].append({
            "category": category_name,
            "holdings": holdings
        })
    
    unified_config = {"portfolio": portfolio}
    
    # 构建动态权重（用pnl_pct调整后的权重）
    dynamic_weights = {}
    for pos in snapshot['positions']:
        # 简化处理：动态权重 = 建议权重（实际应该根据市值变化计算）
        dynamic_weights[pos['symbol']] = pos['allocation']
    
    # 保存到数据库
    try:
        success = db.save_snapshot(unified_config, dynamic_weights, date)
        if success:
            print(f"✅ 成功导入 {date} 的持仓快照")
            print(f"   持仓数量: {len(snapshot['positions'])}")
            print(f"   总盈亏: {snapshot['summary']['total_pnl_pct']:+.2f}%")
        return success
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="持仓快照导入数据库")
    parser.add_argument("--date", help="导入指定日期的快照（YYYY-MM-DD）")
    parser.add_argument("--all", action="store_true", help="导入所有JSON快照")
    
    args = parser.parse_args()
    
    db = PortfolioHistoryDB()
    
    if args.all:
        # 导入所有JSON文件
        snapshot_dir = SKILL_DIR / "data" / "position_history"
        json_files = sorted(snapshot_dir.glob("*.json"))
        
        print(f"📊 发现 {len(json_files)} 个快照文件")
        
        success_count = 0
        for json_file in json_files:
            date = json_file.stem
            if import_snapshot_to_db(date, db):
                success_count += 1
        
        print(f"\n{'='*60}")
        print(f"✅ 成功导入: {success_count}/{len(json_files)}")
        
    elif args.date:
        # 导入指定日期
        import_snapshot_to_db(args.date, db)
    else:
        # 默认导入今天
        today = datetime.now().strftime("%Y-%m-%d")
        import_snapshot_to_db(today, db)


if __name__ == "__main__":
    main()
