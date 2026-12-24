#!/usr/bin/env python3
"""
信号确认模块测试

测试场景：
1. 添加待确认信号
2. 确认信号
3. 拒绝信号
4. 列出待确认信号
"""

import os
import sys
import unittest
import tempfile
import shutil

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from skills.xy_inv_strategy.modules.strategy.signal_confirm import SignalConfirmation


class TestSignalConfirmation(unittest.TestCase):
    """信号确认系统测试"""
    
    def setUp(self):
        """测试前准备"""
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """测试后清理"""
        shutil.rmtree(self.temp_dir)
    
    def test_add_signal(self):
        """测试添加待确认信号"""
        sc = SignalConfirmation(queue_dir=self.temp_dir)
        signal_id = sc.add_signal("腾讯控股", "trend", "buy", "MA金叉", 80)
        
        self.assertIsNotNone(signal_id)
        self.assertTrue(signal_id.startswith("SIG"))
        self.assertEqual(len(sc.pending), 1)
    
    def test_confirm_signal(self):
        """测试确认信号"""
        sc = SignalConfirmation(queue_dir=self.temp_dir)
        signal_id = sc.add_signal("腾讯控股", "trend", "buy", "MA金叉", 80)
        
        result = sc.confirm_signal(signal_id)
        
        self.assertIsNotNone(result)
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(len(sc.pending), 0)
        self.assertEqual(len(sc.confirmed), 1)
    
    def test_reject_signal(self):
        """测试拒绝信号"""
        sc = SignalConfirmation(queue_dir=self.temp_dir)
        signal_id = sc.add_signal("腾讯控股", "trend", "buy", "MA金叉", 80)
        
        result = sc.reject_signal(signal_id, "信号质量不足")
        
        self.assertTrue(result)
        self.assertEqual(len(sc.pending), 0)
        self.assertEqual(len(sc.rejected), 1)
    
    def test_list_pending(self):
        """测试列出待确认信号"""
        sc = SignalConfirmation(queue_dir=self.temp_dir)
        sc.add_signal("腾讯控股", "trend", "buy", "MA金叉", 80)
        sc.add_signal("小米集团", "value", "sell", "估值过高", 75)
        
        pending = sc.list_pending()
        
        self.assertEqual(len(pending), 2)
    
    def test_get_stats(self):
        """测试获取统计信息"""
        sc = SignalConfirmation(queue_dir=self.temp_dir)
        sc.add_signal("腾讯控股", "trend", "buy", "MA金叉", 80)
        sc.add_signal("小米集团", "value", "sell", "估值过高", 75)
        
        stats = sc.get_stats()
        
        self.assertIn("pending", stats)
        self.assertIn("confirmed_today", stats)
        self.assertIn("total_confirmed", stats)
        self.assertIn("total_rejected", stats)
        self.assertEqual(stats["pending"], 2)


if __name__ == "__main__":
    unittest.main()
