#!/usr/bin/env python3
"""
宏观数据模块测试

测试场景：
1. 宏观数据获取器初始化
2. 汇率数据获取
3. VIX数据获取
4. 数据库存储
5. 数据健康检查
"""

import os
import sys
import unittest
import tempfile
import sqlite3

# 添加项目根目录到sys.path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from skills.xy_inv_market_data.modules.macro.macro_data_v3 import MacroDataFetcher, DataHealthChecker


class TestMacroDataFetcher(unittest.TestCase):
    """宏观数据获取器测试"""
    
    def setUp(self):
        """测试前准备"""
        # 创建临时数据库文件
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.db_path = self.temp_db.name
        self.temp_db.close()
        
        # 创建获取器实例
        self.fetcher = MacroDataFetcher(self.db_path)
    
    def tearDown(self):
        """测试后清理"""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
    
    def test_database_initialization(self):
        """测试数据库初始化"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 检查macro_indicators表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='macro_indicators'")
        self.assertIsNotNone(cursor.fetchone(), "macro_indicators表未创建")
        
        # 检查data_health表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='data_health'")
        self.assertIsNotNone(cursor.fetchone(), "data_health表未创建")
        
        conn.close()
    
    def test_fetch_indicators(self):
        """测试获取宏观指标"""
        data = self.fetcher.fetch_macro_indicators()
        
        # 检查基本结构
        self.assertIn("date", data)
        self.assertIn("last_update", data)
        self.assertIn("indicators", data)
        self.assertIn("composite_score", data)
        self.assertIn("macro_label", data)
        
        # 检查指标数量
        self.assertGreaterEqual(len(data["indicators"]), 7)
        
        # 检查综合评分范围
        self.assertGreaterEqual(data["composite_score"], 0)
        self.assertLessEqual(data["composite_score"], 100)
    
    def test_save_to_database(self):
        """测试保存到数据库"""
        data = self.fetcher.fetch_macro_indicators()
        result = self.fetcher.save_to_database(data)
        
        self.assertTrue(result, "保存数据失败")
        
        # 验证数据是否保存成功
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM macro_indicators WHERE date = ?', (data["date"],))
        count = cursor.fetchone()[0]
        
        conn.close()
        
        self.assertGreater(count, 0, "数据未保存到数据库")
    
    def test_get_latest_data(self):
        """测试获取历史数据"""
        # 先保存一些数据
        data = self.fetcher.fetch_macro_indicators()
        self.fetcher.save_to_database(data)
        
        # 获取数据
        latest_data = self.fetcher.get_latest_data(days=7)
        
        self.assertGreaterEqual(len(latest_data), 1, "未能获取历史数据")
    
    def test_save_to_project_db(self):
        """测试保存到项目主数据库（双写模式）"""
        # 创建项目主数据库临时文件
        project_temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        project_db_path = project_temp_db.name
        project_temp_db.close()
        
        try:
            # 创建支持双写的获取器
            fetcher = MacroDataFetcher(self.db_path, project_db_path)
            
            # 获取并保存数据
            data = fetcher.fetch_macro_indicators()
            result = fetcher.save_to_database(data)
            
            self.assertTrue(result, "保存数据失败")
            
            # 验证数据是否保存到项目主数据库
            conn = sqlite3.connect(project_db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM macro_indicators WHERE date = ?', (data["date"],))
            count = cursor.fetchone()[0]
            
            conn.close()
            
            self.assertGreater(count, 0, "数据未保存到项目主数据库")
        finally:
            if os.path.exists(project_db_path):
                os.remove(project_db_path)


class TestDataHealthChecker(unittest.TestCase):
    """数据健康检查器测试"""
    
    def setUp(self):
        """测试前准备"""
        self.checker = DataHealthChecker()
    
    def test_check_macro_data(self):
        """测试检查宏观数据"""
        result = self.checker.check_macro_data()
        
        self.assertIn("item", result)
        self.assertIn("status", result)
        self.assertIn("message", result)
        
        # 状态应该是ok, warning或error之一
        self.assertIn(result["status"], ["ok", "warning", "error"])
    
    def test_check_push_queue(self):
        """测试检查推送队列"""
        result = self.checker.check_push_queue()
        
        self.assertIn("item", result)
        self.assertIn("status", result)
        self.assertEqual(result["item"], "push_queue")
    
    def test_run_all_checks(self):
        """测试运行所有检查"""
        result = self.checker.run_all_checks()
        
        self.assertIn("check_time", result)
        self.assertIn("checks", result)
        self.assertIn("summary", result)
        
        # 检查汇总数据
        summary = result["summary"]
        self.assertIn("ok", summary)
        self.assertIn("warning", summary)
        self.assertIn("error", summary)


if __name__ == "__main__":
    unittest.main()
