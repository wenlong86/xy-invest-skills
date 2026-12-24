#!/usr/bin/env python3
"""
持仓快照保存脚本 — 向阳投资大脑

#归属：小马 🐴
#为什么不能删：持仓状态追踪核心脚本，无其他版本，是持仓管理的基础工具
#路径：scripts/data/save_position_snapshot.py
#团队规范：修改前请通知小马确认

职责：
1. 每日收盘后保存完整持仓状态
2. 包含当日市值、盈亏等数据
3. 支持历史持仓回溯查询

使用方法：
    python3 scripts/data/save_position_snapshot.py              # 手动保存
    python3 scripts/data/save_position_snapshot.py --query 2026-05-26  # 查询历史
    python3 scripts/data/save_position_snapshot.py --list       # 列出所有快照

定时任务：
    5 15 * * 1-5 python3 scripts/data/save_position_snapshot.py  # 每日15:05
"""

import os
import sys
import json
import sqlite3
import requests
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# 脚本位置：xy-inv-market-data/scripts/save_position_snapshot.py
# 父两级即为 skill 根目录（xy-inv-market-data）
SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR))

# 导入持仓历史数据库模块（使用相对导入，避免 xy-inv-market-data 含连字符导致的模块解析问题）
from modules.data.portfolio_history import PortfolioHistoryDB

# 配置
# 修改原因：ISSUE-050 - SKILL_DIR指向xy-inv-market-data（0字节空DB），改为DATA_PATH指向xy-inv-tools（59MB真实DB）
# 问题现象：save_position_snapshot.py用SKILL_DIR拼DB路径 → xy-inv-market-data/data/openclaw/investment_brain.db（0字节）
# 解决方案：改用path_config导入的DATA_PATH，自动带身份标记
# 修改时间：2026-06-25
# 修改人：[xl]小龙
from path_config import DATA_PATH
DB_PATH = Path(DATA_PATH) / "investment_brain.db"
# 统一配置：优先用 path_config 规范的查找顺序（兼容 xy-inv-tools/config/shared/ 等跨 skill 共享位置）
UNIFIED_CONFIG_PATH = None
try:
    sys.path.insert(0, str(SKILL_DIR / "scripts"))  # path_config.py 位于 scripts/
    from path_config import get_unified_config_path
    _candidate = Path(get_unified_config_path())
    if _candidate.exists():
        UNIFIED_CONFIG_PATH = _candidate
except Exception as _e:
    print('WARN: get_unified_config_path failed:', _e, flush=True)
if UNIFIED_CONFIG_PATH is None:
    # PROJ-007 迁移后：实际共享配置位于 xy-inv-tools/config/shared/unified_config.json
    _sibling_shared = SKILL_DIR.parent / "xy-inv-tools" / "config" / "shared" / "unified_config.json"
    if _sibling_shared.exists():
        UNIFIED_CONFIG_PATH = _sibling_shared
    else:
        UNIFIED_CONFIG_PATH = SKILL_DIR / "config/shared/unified_config.json"
HISTORY_DIR = SKILL_DIR / "data/position_history"

class PositionSnapshot:
    def __init__(self):
        self.conn = sqlite3.connect(str(DB_PATH))
        self.cursor = self.conn.cursor()
        self.positions = self._load_positions()
        
    def _load_positions(self):
        """从统一配置加载持仓"""
        with open(UNIFIED_CONFIG_PATH, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        positions = []
        categories = config.get('portfolio', {}).get('portfolio', [])
        for cat in categories:
            for h in cat.get('holdings', []):
                positions.append({
                    'symbol': h.get('symbol'),
                    'code': h.get('code'),
                    'type': cat.get('category'),
                    'cost_price': h.get('cost_price'),
                    'layer': h.get('layer'),
                    'allocation': h.get('allocation')
                })
        return positions
    
    def _get_realtime_price(self, code):
        """从腾讯财经获取实时价格"""
        market = code[-2:].upper()
        prefix_map = {'SZ': 'sz', 'SH': 'sh', 'HK': 'hk', 'US': 'us'}
        prefix = prefix_map.get(market, 'us')
        qt_code = f'{prefix}{code[:-3]}'
        
        try:
            url = f'https://qt.gtimg.cn/q={qt_code}'
            resp = requests.get(url, timeout=5)
            parts = resp.text.split('~')
            if len(parts) > 35:
                return {
                    'price': float(parts[3]) if parts[3] else 0,
                    'change_pct': float(parts[32]) if parts[32] else 0
                }
        except Exception as e:
            print(f"    ⚠️ 实时价格获取失败: {e}")
        return {'price': 0, 'change_pct': 0}
    
    def save_snapshot(self, snapshot_date=None):
        """保存持仓快照"""
        if snapshot_date is None:
            snapshot_date = datetime.now().strftime('%Y-%m-%d')
        
        print(f"📸 保存持仓快照: {snapshot_date}")
        print("=" * 60)
        
        snapshot = {
            'snapshot_date': snapshot_date,
            'created_at': datetime.now().isoformat(),
            'market_status': 'open',  # 默认开市
            'positions': [],
            'summary': {
                'total_positions': len(self.positions),
                'total_market_value': 0,
                'total_pnl': 0,
                'total_cost': 0
            }
        }
        
        total_mv = 0
        total_pnl = 0
        total_cost = 0
        
        for p in self.positions:
            name = p['symbol']
            code = p['code']
            cost = p['cost_price']
            
            # 获取实时价格
            rt_data = self._get_realtime_price(code)
            current_price = rt_data['price']
            
            # 计算盈亏（假设持仓数量为100股或按配置计算）
            # 这里简化处理，实际应该从券商获取真实持仓数量
            quantity = 100  # 默认100股
            market_value = current_price * quantity
            cost_value = cost * quantity
            pnl = market_value - cost_value
            pnl_pct = (current_price - cost) / cost * 100 if cost > 0 else 0
            
            position_data = {
                'symbol': name,
                'code': code,
                'cost_price': cost,
                'current_price': current_price,
                'quantity': quantity,
                'market_value': market_value,
                'cost_value': cost_value,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'layer': p['layer'],
                'allocation': p['allocation'],
                'change_pct': rt_data['change_pct']
            }
            
            snapshot['positions'].append(position_data)
            
            total_mv += market_value
            total_pnl += pnl
            total_cost += cost_value
            
            print(f"  {name}: 成本={cost:.3f}, 现价={current_price:.3f}, 盈亏={pnl_pct:+.2f}%")
            
            time.sleep(0.1)
        
        # 汇总
        snapshot['summary']['total_market_value'] = total_mv
        snapshot['summary']['total_pnl'] = total_pnl
        snapshot['summary']['total_cost'] = total_cost
        snapshot['summary']['total_pnl_pct'] = (total_pnl / total_cost * 100) if total_cost > 0 else 0
        
        # 保存快照
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        snapshot_file = HISTORY_DIR / f"{snapshot_date}.json"
        
        with open(snapshot_file, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)
        
        print("=" * 60)
        print(f"✅ 快照已保存: {snapshot_file}")
        print(f"   总持仓: {len(self.positions)} 只")
        print(f"   总市值: ¥{total_mv:,.2f}")
        print(f"   总盈亏: ¥{total_pnl:+,.2f} ({snapshot['summary']['total_pnl_pct']:+.2f}%)")
        
        # 同步到数据库
        self._sync_to_db(snapshot, snapshot_date)
        
        return snapshot
    
    def _sync_to_db(self, snapshot: Dict, date: str):
        """同步快照到数据库"""
        try:
            db = PortfolioHistoryDB()
            
            # 构建unified_config格式
            portfolio = {
                "total_allocation": 100,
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
            
            # 构建动态权重
            dynamic_weights = {pos['symbol']: pos['allocation'] for pos in snapshot['positions']}
            
            # 保存到数据库
            db.save_snapshot(unified_config, dynamic_weights, date)
            print(f"✅ 已同步到数据库: portfolio_history.db")
            
        except Exception as e:
            print(f"⚠️ 同步到数据库失败: {e}")
    
    def query_snapshot(self, date_str):
        """查询历史快照"""
        snapshot_file = HISTORY_DIR / f"{date_str}.json"
        
        if not snapshot_file.exists():
            print(f"❌ 未找到 {date_str} 的快照")
            return None
        
        with open(snapshot_file, 'r', encoding='utf-8') as f:
            snapshot = json.load(f)
        
        print(f"📸 持仓快照: {date_str}")
        print("=" * 60)
        print(f"{'名称':<18} {'成本':<10} {'现价':<10} {'盈亏%':<10} {'层级':<10}")
        print('-' * 60)
        
        for p in snapshot['positions']:
            print(f'{p["symbol"]:<18} {p["cost_price"]:<10.3f} {p["current_price"]:<10.3f} {p["pnl_pct"]:>+8.2f}%  {p["layer"]:<10}')
        
        print('-' * 60)
        print(f'总持仓: {snapshot["summary"]["total_positions"]} 只')
        print(f'总市值: ¥{snapshot["summary"]["total_market_value"]:,.2f}')
        print(f'总盈亏: ¥{snapshot["summary"]["total_pnl"]:+,.2f} ({snapshot["summary"]["total_pnl_pct"]:+.2f}%)')
        
        return snapshot
    
    def list_snapshots(self):
        """列出所有快照"""
        print("📸 持仓快照列表")
        print("=" * 60)
        
        files = sorted(HISTORY_DIR.glob('*.json'))
        if not files:
            print("暂无快照")
            return
        
        for f in files:
            date_str = f.stem
            with open(f, 'r', encoding='utf-8') as fp:
                snapshot = json.load(fp)
            
            summary = snapshot.get('summary', {})
            positions = snapshot.get('positions', [])
            
            # 统计盈利/亏损数量
            profit_count = sum(1 for p in positions if p.get('pnl_pct', 0) > 0)
            loss_count = len(positions) - profit_count
            
            print(f'{date_str}: {len(positions)}只, 盈亏{summary.get("total_pnl_pct", 0):+.2f}%, 盈{profit_count}/亏{loss_count}')
    
    def close(self):
        self.conn.close()


def main():
    import argparse
    parser = argparse.ArgumentParser(description='持仓快照保存')
    parser.add_argument('--query', type=str, help='查询指定日期的快照')
    parser.add_argument('--list', action='store_true', help='列出所有快照')
    parser.add_argument('--date', type=str, help='指定快照日期')
    args = parser.parse_args()
    
    snapshot = PositionSnapshot()
    
    try:
        if args.query:
            snapshot.query_snapshot(args.query)
        elif args.list:
            snapshot.list_snapshots()
        else:
            snapshot.save_snapshot(args.date)
    finally:
        snapshot.close()


if __name__ == '__main__':
    main()
