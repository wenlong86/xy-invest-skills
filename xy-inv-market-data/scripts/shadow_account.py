#!/usr/bin/env python3
"""
向阳投资大脑 — 影子账户模块

功能：
1. 跟踪系统信号（买入/卖出/持有）
2. 模拟纪律执行（严格按照信号操作）
3. 对比实际操作 vs 纪律执行
4. 生成行为偏差报告

核心概念：
- 影子账户：虚拟账户，完全按照系统信号操作
- 实际账户：用户的实际持仓和交易记录
- 对比分析：发现行为偏差（过早卖出、错过买入等）
"""

import json
import os
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict


@dataclass
class ShadowTransaction:
    """影子账户交易记录"""
    date: str
    symbol: str
    action: str  # buy, sell, hold
    price: float
    quantity: float
    reason: str  # 系统信号原因
    signal_strength: float  # 信号强度（-30到+30）


@dataclass
class ShadowPosition:
    """影子账户持仓"""
    symbol: str
    quantity: float
    avg_cost: float
    current_price: float
    market_value: float
    pnl: float
    pnl_pct: float


class ShadowAccount:
    """影子账户管理器"""
    
    def __init__(self, db_path: str = None):
        """
        初始化影子账户
        
        Args:
            db_path: SQLite数据库路径
        """
        if db_path is None:
            db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'skills', 'xy-inv-market-data', 'data', 'hermes', 'investment_brain.db')
        
        self.db_path = db_path
        self.conn = None
        self.initial_capital = 100000  # 初始资金10万
        self.current_capital = self.initial_capital
        self.positions: Dict[str, ShadowPosition] = {}
        self.transactions: List[ShadowTransaction] = []
        
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()
        
        # 创建影子账户交易表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shadow_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                symbol TEXT NOT NULL,
                action TEXT NOT NULL,
                price REAL NOT NULL,
                quantity REAL NOT NULL,
                reason TEXT,
                signal_strength REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建影子账户持仓表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shadow_positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL UNIQUE,
                quantity REAL NOT NULL,
                avg_cost REAL NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def execute_signal(self, symbol: str, signal: str, price: float, signal_strength: float, reason: str):
        """
        执行系统信号
        
        Args:
            symbol: 标的代码
            signal: 信号（buy, sell, hold）
            price: 当前价格
            signal_strength: 信号强度（-30到+30）
            reason: 信号原因
        """
        date = datetime.now().strftime('%Y-%m-%d')
        
        if signal == 'buy':
            self._execute_buy(symbol, price, signal_strength, reason, date)
        elif signal == 'sell':
            self._execute_sell(symbol, price, signal_strength, reason, date)
        # hold 不需要操作
    
    def _execute_buy(self, symbol: str, price: float, signal_strength: float, reason: str, date: str):
        """执行买入"""
        # 检查1：资金是否足够
        if self.current_capital <= 0:
            print(f"⚠️ 资金不足，无法买入 {symbol}（当前资金: {self.current_capital:,.2f}）")
            return
        
        # 检查2：持仓数量是否过多（最多10只）
        if len(self.positions) >= 10:
            print(f"⚠️ 持仓数量已达上限（10只），无法买入 {symbol}")
            return
        
        # 检查3：是否已有持仓（避免重复买入）
        if symbol in self.positions:
            print(f"⚠️ 已持有 {symbol}，跳过买入")
            return
        
        # 计算买入数量（使用可用资金的10%）
        buy_amount = self.current_capital * 0.1
        quantity = buy_amount / price
        
        if quantity > 0:
            # 更新资金
            self.current_capital -= buy_amount
            
            # 新建持仓（前面已检查，不会重复）
            self.positions[symbol] = ShadowPosition(
                symbol=symbol,
                quantity=quantity,
                avg_cost=price,
                current_price=price,
                market_value=buy_amount,
                pnl=0.0,
                pnl_pct=0.0
            )
            
            # 保存持仓到数据库
            self._save_position(symbol, quantity, price)
            
            # 记录交易
            transaction = ShadowTransaction(
                date=date,
                symbol=symbol,
                action='buy',
                price=price,
                quantity=quantity,
                reason=reason,
                signal_strength=signal_strength
            )
            self.transactions.append(transaction)
            self._save_transaction(transaction)
    
    def _execute_sell(self, symbol: str, price: float, signal_strength: float, reason: str, date: str):
        """执行卖出"""
        if symbol in self.positions:
            pos = self.positions[symbol]
            
            # 卖出全部持仓
            sell_amount = pos.quantity * price
            self.current_capital += sell_amount
            
            # 记录交易
            transaction = ShadowTransaction(
                date=date,
                symbol=symbol,
                action='sell',
                price=price,
                quantity=pos.quantity,
                reason=reason,
                signal_strength=signal_strength
            )
            self.transactions.append(transaction)
            self._save_transaction(transaction)
            
            # 删除持仓
            del self.positions[symbol]
            
            # 从数据库删除持仓
            self._delete_position(symbol)
    
    def _save_transaction(self, transaction: ShadowTransaction):
        """保存交易记录到数据库"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO shadow_transactions (date, symbol, action, price, quantity, reason, signal_strength)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            transaction.date,
            transaction.symbol,
            transaction.action,
            transaction.price,
            transaction.quantity,
            transaction.reason,
            transaction.signal_strength
        ))
        self.conn.commit()
    
    def _save_position(self, symbol: str, quantity: float, avg_cost: float):
        """保存持仓到数据库"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO shadow_positions (symbol, quantity, avg_cost)
            VALUES (?, ?, ?)
        ''', (symbol, quantity, avg_cost))
        self.conn.commit()
    
    def _delete_position(self, symbol: str):
        """从数据库删除持仓"""
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM shadow_positions WHERE symbol = ?', (symbol,))
        self.conn.commit()
    
    def update_prices(self, prices: Dict[str, float]):
        """
        更新持仓价格
        
        Args:
            prices: 标的价格字典 {symbol: price}
        """
        for symbol, price in prices.items():
            if symbol in self.positions:
                pos = self.positions[symbol]
                pos.current_price = price
                pos.market_value = pos.quantity * price
                pos.pnl = pos.market_value - (pos.avg_cost * pos.quantity)
                pos.pnl_pct = (pos.current_price / pos.avg_cost - 1) * 100
    
    def get_performance(self) -> Dict:
        """
        获取影子账户业绩
        
        Returns:
            业绩统计字典
        """
        # 计算总市值
        total_market_value = sum(pos.market_value for pos in self.positions.values())
        total_pnl = sum(pos.pnl for pos in self.positions.values())
        
        # 计算总资产
        total_assets = self.current_capital + total_market_value
        total_return = (total_assets / self.initial_capital - 1) * 100
        
        # 统计交易
        buy_count = sum(1 for t in self.transactions if t.action == 'buy')
        sell_count = sum(1 for t in self.transactions if t.action == 'sell')
        
        return {
            'initial_capital': self.initial_capital,
            'current_capital': self.current_capital,
            'total_market_value': total_market_value,
            'total_assets': total_assets,
            'total_return': total_return,
            'total_pnl': total_pnl,
            'position_count': len(self.positions),
            'buy_count': buy_count,
            'sell_count': sell_count,
            'transaction_count': len(self.transactions)
        }
    
    def generate_comparison_report(self, actual_positions: Dict) -> Dict:
        """
        生成对比报告（影子账户 vs 实际账户）
        
        Args:
            actual_positions: 实际持仓字典
        
        Returns:
            对比报告字典
        """
        shadow_perf = self.get_performance()
        
        # 对比持仓差异
        shadow_symbols = set(self.positions.keys())
        actual_symbols = set(actual_positions.keys())
        
        only_in_shadow = shadow_symbols - actual_symbols
        only_in_actual = actual_symbols - shadow_symbols
        in_both = shadow_symbols & actual_symbols
        
        # 分析差异
        differences = []
        for symbol in only_in_shadow:
            pos = self.positions[symbol]
            differences.append({
                'symbol': symbol,
                'type': '影子账户独有',
                'action': '考虑买入',
                'quantity': pos.quantity,
                'pnl_pct': pos.pnl_pct
            })
        
        for symbol in only_in_actual:
            differences.append({
                'symbol': symbol,
                'type': '实际账户独有',
                'action': '未收到买入信号',
                'quantity': 0,
                'pnl_pct': 0.0
            })
        
        return {
            'shadow_performance': shadow_perf,
            'differences': differences,
            'only_in_shadow': list(only_in_shadow),
            'only_in_actual': list(only_in_actual),
            'in_both': list(in_both)
        }
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()


def main():
    """测试影子账户功能"""
    print("🧪 影子账户模块测试\n")
    
    # 创建影子账户
    shadow = ShadowAccount()
    
    # 模拟系统信号
    print("1. 执行买入信号：A500ETF南方")
    shadow.execute_signal(
        symbol='A500ETF南方',
        signal='buy',
        price=1.326,
        signal_strength=10.0,
        reason='趋势多头排列、RSI正常、MACD多头'
    )
    
    print("2. 执行买入信号：腾讯控股")
    shadow.execute_signal(
        symbol='腾讯控股',
        signal='buy',
        price=467.8,
        signal_strength=8.0,
        reason='站上20日线、MACD多头'
    )
    
    print("3. 执行卖出信号：腾讯控股")
    shadow.execute_signal(
        symbol='腾讯控股',
        signal='sell',
        price=470.0,
        signal_strength=-5.0,
        reason='空头排列、MACD空头'
    )
    
    # 更新价格
    print("\n4. 更新持仓价格")
    shadow.update_prices({
        'A500ETF南方': 1.350,
        '腾讯控股': 470.0
    })
    
    # 获取业绩
    print("\n5. 影子账户业绩：")
    perf = shadow.get_performance()
    for key, value in perf.items():
        print(f"  {key}: {value}")
    
    # 生成对比报告
    print("\n6. 对比报告（影子账户 vs 实际账户）：")
    actual_positions = {
        'A500ETF南方': {'quantity': 1000, 'avg_cost': 1.006},
        '平安银行': {'quantity': 500, 'avg_cost': 11.49}
    }
    
    comparison = shadow.generate_comparison_report(actual_positions)
    print(f"  影子账户独有: {comparison['only_in_shadow']}")
    print(f"  实际账户独有: {comparison['only_in_actual']}")
    print(f"  共同持有: {comparison['in_both']}")
    
    # 关闭连接
    shadow.close()
    print("\n✅ 测试完成")


if __name__ == '__main__':
    main()
