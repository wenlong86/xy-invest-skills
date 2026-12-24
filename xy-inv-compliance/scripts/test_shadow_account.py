#!/usr/bin/env python3
"""
影子账户管理模块测试

测试场景：
1. 账户初始化
2. 数据库表初始化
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

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from modules.account.shadow_account import ShadowAccount


class TestShadowAccount(unittest.TestCase):
    """影子账户测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.db_path = self.temp_db.name
        self.temp_db.close()
        
        self.account = ShadowAccount(db_path=self.db_path)
    
    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
    
    def test_account_initialization(self):
        """测试账户初始化"""
        self.assertIsNotNone(self.account)
        self.assertEqual(self.account.db_path, self.db_path)
        self.assertEqual(self.account.initial_capital, 100000)
        self.assertEqual(self.account.current_capital, 100000)
    
    def test_database_connection(self):
        """测试数据库连接"""
        self.assertIsNotNone(self.account.conn)
    
    def test_positions_dict(self):
        """测试持仓字典初始化"""
        self.assertIsInstance(self.account.positions, dict)
        self.assertEqual(len(self.account.positions), 0)
    
    def test_transactions_list(self):
        """测试交易记录列表初始化"""
        self.assertIsInstance(self.account.transactions, list)
        self.assertEqual(len(self.account.transactions), 0)


if __name__ == "__main__":
    unittest.main()
