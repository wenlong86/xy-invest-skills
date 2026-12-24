#!/usr/bin/env python3
"""
模拟盘数据同步模块测试

测试场景：
1. 数据库表初始化
2. 持仓数据同步
3. 订单数据同步
4. 资金数据同步
5. 数据查询接口
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import unittest
import tempfile
import sqlite3

# 添加项目根目录到sys.path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from modules.trading.mock_trading_sync import MockTradingSync


class TestMockTradingSync(unittest.TestCase):
    """模拟盘数据同步测试类"""
    
    def setUp(self):
        """测试前准备：创建临时数据库"""
        # 创建临时数据库文件
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.db_path = self.temp_db.name
        self.temp_db.close()
        
        # 创建同步管理器实例
        self.sync_manager = MockTradingSync(self.db_path)
    
    def tearDown(self):
        """测试后清理：删除临时数据库"""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
    
    def test_table_initialization(self):
        """测试数据库表初始化"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 检查mock_positions表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='mock_positions'")
        self.assertIsNotNone(cursor.fetchone(), "mock_positions表未创建")
        
        # 检查mock_orders表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='mock_orders'")
        self.assertIsNotNone(cursor.fetchone(), "mock_orders表未创建")
        
        # 检查mock_balance表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='mock_balance'")
        self.assertIsNotNone(cursor.fetchone(), "mock_balance表未创建")
        
        conn.close()
    
    def test_sync_positions(self):
        """测试持仓数据同步"""
        # 准备测试数据
        positions_data = [
            {
                "symbol": "000001.SZ",
                "name": "平安银行",
                "quantity": 1000,
                "avg_cost": 12.5,
                "current_price": 13.2,
                "market_value": 13200,
                "profit_loss": 700,
                "profit_rate": 5.6
            },
            {
                "symbol": "600519.SH",
                "name": "贵州茅台",
                "quantity": 100,
                "avg_cost": 1500,
                "current_price": 1650,
                "market_value": 165000,
                "profit_loss": 15000,
                "profit_rate": 10.0
            }
        ]
        
        # 执行同步
        result = self.sync_manager.sync_positions(positions_data)
        self.assertTrue(result, "持仓同步失败")
        
        # 验证数据是否正确写入
        positions = self.sync_manager.get_positions()
        self.assertEqual(len(positions), 2, "持仓数量不正确")
        self.assertEqual(positions[0]["symbol"], "600519.SH", "持仓排序不正确")
        self.assertEqual(positions[1]["symbol"], "000001.SZ", "持仓排序不正确")
    
    def test_sync_orders(self):
        """测试订单数据同步"""
        # 准备测试数据
        orders_data = [
            {
                "order_id": "ORD001",
                "symbol": "000001.SZ",
                "name": "平安银行",
                "direction": "buy",
                "quantity": 1000,
                "price": 12.5,
                "status": "completed",
                "create_time": "2026-05-12 10:30:00"
            },
            {
                "order_id": "ORD002",
                "symbol": "600519.SH",
                "name": "贵州茅台",
                "direction": "sell",
                "quantity": 50,
                "price": 1650,
                "status": "pending",
                "create_time": "2026-05-12 14:00:00"
            }
        ]
        
        # 执行同步
        result = self.sync_manager.sync_orders(orders_data)
        self.assertTrue(result, "订单同步失败")
        
        # 验证数据是否正确写入
        orders = self.sync_manager.get_orders()
        self.assertEqual(len(orders), 2, "订单数量不正确")
        
        # 测试按状态过滤
        pending_orders = self.sync_manager.get_orders(status="pending")
        self.assertEqual(len(pending_orders), 1, "按状态过滤失败")
        self.assertEqual(pending_orders[0]["order_id"], "ORD002", "订单状态过滤不正确")
    
    def test_sync_balance(self):
        """测试资金数据同步"""
        # 准备测试数据
        balance_data = {
            "total_asset": 1000000,
            "cash": 500000,
            "market_value": 500000
        }
        
        # 执行同步
        result = self.sync_manager.sync_balance(balance_data)
        self.assertTrue(result, "资金同步失败")
        
        # 验证数据是否正确写入
        balance = self.sync_manager.get_balance()
        self.assertIsNotNone(balance, "资金数据为空")
        self.assertEqual(balance["total_asset"], 1000000, "总资产不正确")
        self.assertEqual(balance["cash"], 500000, "现金不正确")
        self.assertEqual(balance["market_value"], 500000, "市值不正确")
    
    def test_sync_empty_data(self):
        """测试空数据同步"""
        # 测试空持仓
        result = self.sync_manager.sync_positions([])
        self.assertTrue(result, "空持仓同步失败")
        
        # 测试空订单
        result = self.sync_manager.sync_orders([])
        self.assertTrue(result, "空订单同步失败")
        
        # 测试空资金
        result = self.sync_manager.sync_balance({})
        self.assertTrue(result, "空资金同步失败")
    
    def test_get_empty_data(self):
        """测试获取空数据"""
        # 测试获取空持仓
        positions = self.sync_manager.get_positions()
        self.assertEqual(len(positions), 0, "空持仓查询失败")
        
        # 测试获取空订单
        orders = self.sync_manager.get_orders()
        self.assertEqual(len(orders), 0, "空订单查询失败")
        
        # 测试获取空资金
        balance = self.sync_manager.get_balance()
        self.assertIsNone(balance, "空资金查询失败")


if __name__ == "__main__":
    unittest.main()
