#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
持仓历史数据管理模块
用于记录和查询每日持仓数据，便于后续分析
"""
import json
import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(SKILL_DIR, "data", "portfolio_history.db")


@dataclass
class PortfolioSnapshot:
    """持仓快照数据类"""
    date: str  # YYYY-MM-DD
    total_allocation: float  # 总仓位占比 %
    cash_ratio: float  # 现金比例 %
    total_pnl: Optional[float] = None  # 总盈亏 %


@dataclass
class HoldingSnapshot:
    """单个持仓快照数据类"""
    date: str  # YYYY-MM-DD
    symbol: str  # 股票/ETF名称
    code: Optional[str]  # 代码
    category: str  # 类别（A股/港股/美股）
    allocation: float  # 当时权重 %
    dynamic_allocation: float  # 动态权重 %（考虑价格变动后）
    cost_price: float  # 成本价
    current_price: float  # 当前价
    pnl_pct: float  # 涨跌幅 %
    layer: Optional[str]  # 分层（long_term/band/short_term）
    layer_reason: Optional[str]  # 分层原因


class PortfolioHistoryDB:
    """持仓历史数据库管理类"""
    
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """初始化数据库表结构"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 整体仓位快照表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS portfolio_snapshots (
                date TEXT PRIMARY KEY,
                total_allocation REAL NOT NULL,
                cash_ratio REAL NOT NULL,
                total_pnl REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 单个持仓快照表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS holding_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                symbol TEXT NOT NULL,
                code TEXT,
                category TEXT NOT NULL,
                allocation REAL NOT NULL,
                dynamic_allocation REAL NOT NULL,
                cost_price REAL NOT NULL,
                current_price REAL NOT NULL,
                pnl_pct REAL NOT NULL,
                layer TEXT,
                layer_reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, symbol)
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_holding_date ON holding_snapshots(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_holding_symbol ON holding_snapshots(symbol)")
        
        conn.commit()
        conn.close()
    
    def save_snapshot(self, unified_config: Dict, dynamic_weights: Dict[str, float], date: Optional[str] = None) -> bool:
        """
        保存持仓快照
        
        Args:
            unified_config: 统一配置对象
            dynamic_weights: 动态权重字典
            date: 日期（默认今天）
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        portfolio_data = unified_config.get("portfolio", {})
        portfolio_list = portfolio_data.get("portfolio", [])
        total_allocation = portfolio_data.get("total_allocation", 100)
        
        # 计算整体数据
        total_pnl = self._calculate_total_pnl(portfolio_list)
        cash_ratio = 100 - total_allocation
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # 保存整体快照
            cursor.execute("""
                INSERT OR REPLACE INTO portfolio_snapshots 
                (date, total_allocation, cash_ratio, total_pnl)
                VALUES (?, ?, ?, ?)
            """, (date, total_allocation, cash_ratio, total_pnl))
            
            # 保存每个持仓快照
            for category in portfolio_list:
                category_name = category.get("category", "")
                for holding in category.get("holdings", []):
                    symbol = holding.get("symbol", "")
                    dynamic_allocation = dynamic_weights.get(symbol, 0)
                    
                    cursor.execute("""
                        INSERT OR REPLACE INTO holding_snapshots 
                        (date, symbol, code, category, allocation, dynamic_allocation,
                         cost_price, current_price, pnl_pct, layer, layer_reason)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        date,
                        symbol,
                        holding.get("code"),
                        category_name,
                        holding.get("allocation", 0),
                        dynamic_allocation,
                        holding.get("cost_price", 0),
                        holding.get("current_price", 0),
                        holding.get("pnl_pct", 0),
                        holding.get("layer"),
                        holding.get("layer_reason")
                    ))
            
            conn.commit()
            print(f"✅ 已保存 {date} 的持仓快照")
            return True
            
        except Exception as e:
            conn.rollback()
            print(f"❌ 保存快照失败: {e}")
            return False
        finally:
            conn.close()
    
    def _calculate_total_pnl(self, portfolio_list: List[Dict]) -> Optional[float]:
        """计算总盈亏（按权重加权平均）"""
        total_weight = 0
        weighted_pnl = 0
        
        for category in portfolio_list:
            for holding in category.get("holdings", []):
                allocation = holding.get("allocation", 0)
                pnl_pct = holding.get("pnl_pct", 0)
                total_weight += allocation
                weighted_pnl += allocation * pnl_pct
        
        if total_weight > 0:
            return weighted_pnl / total_weight
        return None
    
    def get_snapshot(self, date: str) -> Tuple[Optional[PortfolioSnapshot], List[HoldingSnapshot]]:
        """
        获取指定日期的持仓快照
        
        Returns:
            (整体快照, 持仓列表)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 获取整体快照
        cursor.execute("SELECT date, total_allocation, cash_ratio, total_pnl FROM portfolio_snapshots WHERE date = ?", (date,))
        row = cursor.fetchone()
        
        portfolio_snapshot = None
        if row:
            portfolio_snapshot = PortfolioSnapshot(
                date=row[0],
                total_allocation=row[1],
                cash_ratio=row[2],
                total_pnl=row[3]
            )
        
        # 获取持仓快照
        cursor.execute("""
            SELECT date, symbol, code, category, allocation, dynamic_allocation,
                   cost_price, current_price, pnl_pct, layer, layer_reason
            FROM holding_snapshots WHERE date = ?
            ORDER BY dynamic_allocation DESC
        """, (date,))
        
        holdings = []
        for row in cursor.fetchall():
            holdings.append(HoldingSnapshot(
                date=row[0],
                symbol=row[1],
                code=row[2],
                category=row[3],
                allocation=row[4],
                dynamic_allocation=row[5],
                cost_price=row[6],
                current_price=row[7],
                pnl_pct=row[8],
                layer=row[9],
                layer_reason=row[10]
            ))
        
        conn.close()
        return portfolio_snapshot, holdings
    
    def get_available_dates(self) -> List[str]:
        """获取所有有数据的日期"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT date FROM portfolio_snapshots ORDER BY date DESC")
        dates = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        return dates
    
    def get_holding_history(self, symbol: str) -> List[HoldingSnapshot]:
        """获取某个持仓的历史数据"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT date, symbol, code, category, allocation, dynamic_allocation,
                   cost_price, current_price, pnl_pct, layer, layer_reason
            FROM holding_snapshots WHERE symbol = ?
            ORDER BY date DESC
        """, (symbol,))
        
        holdings = []
        for row in cursor.fetchall():
            holdings.append(HoldingSnapshot(
                date=row[0],
                symbol=row[1],
                code=row[2],
                category=row[3],
                allocation=row[4],
                dynamic_allocation=row[5],
                cost_price=row[6],
                current_price=row[7],
                pnl_pct=row[8],
                layer=row[9],
                layer_reason=row[10]
            ))
        
        conn.close()
        return holdings
    
    def print_snapshot(self, date: str):
        """打印指定日期的快照"""
        portfolio, holdings = self.get_snapshot(date)
        
        if not portfolio:
            print(f"❌ 没有找到 {date} 的数据")
            return
        
        print("=" * 80)
        print(f"📊 持仓快照 - {date}")
        print("=" * 80)
        print(f"\n整体情况:")
        print(f"  总仓位: {portfolio.total_allocation:.1f}%")
        print(f"  现金比例: {portfolio.cash_ratio:.1f}%")
        if portfolio.total_pnl is not None:
            print(f"  总盈亏: {portfolio.total_pnl:+.2f}%")
        print(f"\n持仓明细:")
        print("-" * 80)
        print(f"  {'股票':15} | {'类别':6} | {'原始权重':8} | {'动态权重':8} | {'成本':10} | {'当前':10} | {'涨跌幅':8}")
        print("-" * 80)
        
        for h in holdings:
            pnl_color = "✅" if h.pnl_pct >= 0 else "❌"
            print(f"  {h.symbol:15} | {h.category:6} | {h.allocation:8.2f}% | {h.dynamic_allocation:8.2f}% | {h.cost_price:10.3f} | {h.current_price:10.3f} | {pnl_color} {h.pnl_pct:+7.2f}%")
        
        print()


def main():
    """测试函数"""
    print("=" * 80)
    print("📊 持仓历史数据管理")
    print("=" * 80)
    print()
    
    # 读取配置和计算动态权重
    from skills.xy_inv_report.modules.report.report_engine import calculate_dynamic_weights
    
    config_path = os.path.join(SKILL_DIR, "config", "unified_config.json")
    with open(config_path, 'r', encoding='utf-8') as f:
        unified_config = json.load(f)
    
    portfolio_list = unified_config.get("portfolio", {}).get("portfolio", [])
    dynamic_weights = calculate_dynamic_weights(portfolio_list)
    
    # 保存快照
    db = PortfolioHistoryDB()
    today = datetime.now().strftime("%Y-%m-%d")
    
    print(f"💾 正在保存 {today} 的持仓快照...")
    db.save_snapshot(unified_config, dynamic_weights)
    print()
    
    # 打印快照
    db.print_snapshot(today)
    
    # 显示可用日期
    print(f"\n📋 可用日期: {', '.join(db.get_available_dates())}")
    print()


if __name__ == "__main__":
    main()