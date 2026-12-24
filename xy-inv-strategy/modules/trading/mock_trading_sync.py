#!/usr/bin/env python3
"""
向阳投资大脑 — 模拟盘数据同步模块

📌 对应文档：docs/references/MODULE_MOCK_TRADING_SYNC.md
   ⚠️ 修改代码前请先阅读文档，特别是：
   - 第2章：API字段映射（避免改错字段名）
   - 第4章：数据库表结构
   - 第6章：常见问题排查

功能：
- 从妙想API获取持仓、订单、资金数据
- 同步更新本地数据库（mock_positions, mock_orders, mock_balance表）
- 提供数据查询接口供日报等模块使用
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional
import os

class MockTradingSync:
    """模拟盘数据同步管理器"""
    
    def __init__(self, db_path: str = None):
        """
        初始化
        
        参数：
        - db_path: 数据库路径，默认使用DATA_DIR/trading.db
        """
        if db_path is None:
            from skills.xy_inv_tools.modules.core.constants import DATA_DIR
            self.db_path = os.path.join(DATA_DIR, "trading.db")
        else:
            self.db_path = db_path
        
        # 确保数据库目录存在
        db_dir = os.path.dirname(self.db_path)
        if not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        
        self._init_tables()
    
    def _init_tables(self):
        """初始化模拟盘相关表结构"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 模拟持仓表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mock_positions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    name TEXT,
                    quantity INTEGER DEFAULT 0,
                    avg_cost REAL DEFAULT 0,
                    current_price REAL DEFAULT 0,
                    market_value REAL DEFAULT 0,
                    profit_loss REAL DEFAULT 0,
                    profit_rate REAL DEFAULT 0,
                    update_time TEXT
                )
            ''')
            
            # 模拟订单表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mock_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT UNIQUE,
                    symbol TEXT,
                    name TEXT,
                    direction TEXT,
                    quantity INTEGER DEFAULT 0,
                    price REAL DEFAULT 0,
                    status TEXT,
                    create_time TEXT,
                    update_time TEXT
                )
            ''')
            
            # 模拟资金表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mock_balance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    total_asset REAL DEFAULT 0,
                    cash REAL DEFAULT 0,
                    market_value REAL DEFAULT 0,
                    update_time TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
            print(f"✅ 模拟盘数据表初始化成功: {self.db_path}")
            
        except Exception as e:
            print(f"❌ 初始化模拟盘数据表失败: {e}")
    
    def sync_positions(self, positions_data: List[Dict]) -> bool:
        """
        同步持仓数据
        
        参数：
        - positions_data: 从API获取的持仓数据列表
        
        返回：
        - 是否同步成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 清空现有数据（全量同步）
            cursor.execute('DELETE FROM mock_positions')
            
            # 插入新数据（兼容外部API字段和测试用字段两种格式）
            for position in positions_data:
                # 兼容两种字段命名：外部API(secCode/secName)和测试用(symbol/name)
                symbol = position.get("secCode", "") or position.get("symbol", "")
                name = position.get("secName", "") or position.get("name", "")
                quantity = position.get("count", 0) or position.get("quantity", 0)
                avg_cost = position.get("costPrice", 0) or position.get("avg_cost", 0)
                current_price = position.get("price", 0) or position.get("current_price", 0)
                market_value = position.get("value", 0) or position.get("market_value", 0)
                profit_loss = position.get("profit", 0) or position.get("profit_loss", 0)
                profit_rate = position.get("profitPct", 0) or position.get("profit_rate", 0)
                
                cursor.execute('''
                    INSERT INTO mock_positions (
                        symbol, name, quantity, avg_cost, current_price,
                        market_value, profit_loss, profit_rate, update_time
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    symbol, name, quantity, avg_cost, current_price,
                    market_value, profit_loss, profit_rate,
                    datetime.now().isoformat()
                ))
            
            conn.commit()
            conn.close()
            print(f"✅ 同步持仓数据成功: {len(positions_data)} 条")
            return True
            
        except Exception as e:
            print(f"❌ 同步持仓数据失败: {e}")
            return False
    
    def sync_orders(self, orders_data: List[Dict]) -> bool:
        """
        同步订单数据
        
        参数：
        - orders_data: 从API获取的订单数据列表
        
        返回：
        - 是否同步成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            for order in orders_data:
                order_id = order.get("order_id", "")
                if not order_id:
                    continue
                
                # 使用INSERT OR REPLACE避免重复
                cursor.execute('''
                    INSERT OR REPLACE INTO mock_orders (
                        order_id, symbol, name, direction, quantity, 
                        price, status, create_time, update_time
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    order_id,
                    order.get("symbol", ""),
                    order.get("name", ""),
                    order.get("direction", ""),
                    order.get("quantity", 0),
                    order.get("price", 0),
                    order.get("status", ""),
                    order.get("create_time", datetime.now().isoformat()),
                    datetime.now().isoformat()
                ))
            
            conn.commit()
            conn.close()
            print(f"✅ 同步订单数据成功: {len(orders_data)} 条")
            return True
            
        except Exception as e:
            print(f"❌ 同步订单数据失败: {e}")
            return False
    
    def sync_balance(self, balance_data: Dict) -> bool:
        """
        同步资金数据
        
        参数：
        - balance_data: 从API获取的资金数据
        
        返回：
        - 是否同步成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 清空现有数据
            cursor.execute('DELETE FROM mock_balance')
            
            # 插入新数据
            cursor.execute('''
                INSERT INTO mock_balance (
                    total_asset, cash, market_value, update_time
                ) VALUES (?, ?, ?, ?)
            ''', (
                balance_data.get("total_asset", 0),
                balance_data.get("cash", 0),
                balance_data.get("market_value", 0),
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            print(f"✅ 同步资金数据成功")
            return True
            
        except Exception as e:
            print(f"❌ 同步资金数据失败: {e}")
            return False
    
    def sync_all(self, trader) -> Dict[str, bool]:
        """
        同步所有数据（持仓、订单、资金）
        
        参数：
        - trader: MxMoniTrader实例
        
        返回：
        - 各模块同步结果
        """
        results = {
            "positions": False,
            "orders": False,
            "balance": False
        }
        
        # 同步持仓
        try:
            positions_data = trader.get_positions()
            if positions_data.get("code") == 200:
                data = positions_data.get("data", {})
                posList = data.get("posList", [])
                results["positions"] = self.sync_positions(posList)
        except Exception as e:
            print(f"❌ 获取持仓数据失败: {e}")
        
        # 同步订单
        try:
            orders_data = trader.get_orders()
            if orders_data.get("code") == 200:
                results["orders"] = self.sync_orders(orders_data.get("data", []))
        except Exception as e:
            print(f"❌ 获取订单数据失败: {e}")
        
        # 同步资金
        try:
            balance_data = trader.get_balance()
            if balance_data.get("code") == 200:
                results["balance"] = self.sync_balance(balance_data.get("data", {}))
        except Exception as e:
            print(f"❌ 获取资金数据失败: {e}")
        
        return results
    
    def get_positions(self) -> List[Dict]:
        """
        获取本地持仓数据
        
        返回：
        - 持仓列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM mock_positions ORDER BY market_value DESC')
            
            positions = []
            for row in cursor.fetchall():
                positions.append({
                    "id": row[0],
                    "symbol": row[1],
                    "name": row[2],
                    "quantity": row[3],
                    "avg_cost": row[4],
                    "current_price": row[5],
                    "market_value": row[6],
                    "profit_loss": row[7],
                    "profit_rate": row[8],
                    "update_time": row[9]
                })
            
            conn.close()
            return positions
            
        except Exception as e:
            print(f"❌ 获取持仓数据失败: {e}")
            return []
    
    def get_balance(self) -> Optional[Dict]:
        """
        获取本地资金数据
        
        返回：
        - 资金数据
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM mock_balance ORDER BY update_time DESC LIMIT 1')
            row = cursor.fetchone()
            
            conn.close()
            
            if row:
                return {
                    "id": row[0],
                    "total_asset": row[1],
                    "cash": row[2],
                    "market_value": row[3],
                    "update_time": row[4]
                }
            
            return None
            
        except Exception as e:
            print(f"❌ 获取资金数据失败: {e}")
            return None
    
    def get_orders(self, status: str = None) -> List[Dict]:
        """
        获取本地订单数据
        
        参数：
        - status: 订单状态过滤（可选）
        
        返回：
        - 订单列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = 'SELECT * FROM mock_orders'
            params = []
            
            if status:
                query += ' WHERE status = ?'
                params.append(status)
            
            query += ' ORDER BY create_time DESC'
            cursor.execute(query, params)
            
            orders = []
            for row in cursor.fetchall():
                orders.append({
                    "id": row[0],
                    "order_id": row[1],
                    "symbol": row[2],
                    "name": row[3],
                    "direction": row[4],
                    "quantity": row[5],
                    "price": row[6],
                    "status": row[7],
                    "create_time": row[8],
                    "update_time": row[9]
                })
            
            conn.close()
            return orders
            
        except Exception as e:
            print(f"❌ 获取订单数据失败: {e}")
            return []
