#!/usr/bin/env python3
"""
自选股管理器单元测试
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import unittest
from unittest.mock import patch, MagicMock

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from modules.watchlist.watchlist_manager import WatchlistManager


class TestWatchlistManager(unittest.TestCase):
    """自选股管理器测试类"""

    def setUp(self):
        """测试前准备"""
        # 使用临时配置文件路径进行测试
        self.test_symbols = {
            "宁德时代": {"type": "stock", "code": "300750"},
            "腾讯控股": {"type": "tencent", "code": "hk00700"},
            "VOO标普500": {"type": "us", "symbol": "VOO"},
        }
        # 保存原始配置路径
        self.original_config_path = WatchlistManager._get_config_path

    def tearDown(self):
        """测试后清理"""
        # 恢复原始配置路径
        WatchlistManager._get_config_path = self.original_config_path

    def test_add_symbol_success(self):
        """测试添加标的成功"""
        # Mock配置路径到临时文件
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            # 确保测试文件不存在
            if os.path.exists('/tmp/test_symbols.json'):
                os.remove('/tmp/test_symbols.json')
            
            success, msg = WatchlistManager.add_symbol('测试股票A', 'stock', '600001')
            self.assertTrue(success)
            self.assertEqual(msg, "✅ 成功添加 '测试股票A' 到自选股")
            
            # 验证文件已创建
            self.assertTrue(os.path.exists('/tmp/test_symbols.json'))
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_add_symbol_duplicate(self):
        """测试添加重复标的"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            # 创建测试文件
            import json
            with open('/tmp/test_symbols.json', 'w') as f:
                json.dump({"测试股票A": {"type": "stock", "code": "600001"}}, f)
            
            success, msg = WatchlistManager.add_symbol('测试股票A', 'stock', '600001')
            self.assertFalse(success)
            self.assertEqual(msg, "⚠️ 标的 '测试股票A' 已在自选股中")
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_remove_symbol_success(self):
        """测试移除标的成功"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            import json
            with open('/tmp/test_symbols.json', 'w') as f:
                json.dump({"测试股票A": {"type": "stock", "code": "600001"}}, f)
            
            success, msg = WatchlistManager.remove_symbol('测试股票A')
            self.assertTrue(success)
            self.assertEqual(msg, "✅ 成功从自选股移除 '测试股票A'")
            
            # 验证文件内容为空
            with open('/tmp/test_symbols.json', 'r') as f:
                data = json.load(f)
                self.assertEqual(data, {})
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_remove_symbol_not_exists(self):
        """测试移除不存在的标的"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            import json
            with open('/tmp/test_symbols.json', 'w') as f:
                json.dump({"测试股票A": {"type": "stock", "code": "600001"}}, f)
            
            success, msg = WatchlistManager.remove_symbol('不存在的股票')
            self.assertFalse(success)
            self.assertEqual(msg, "⚠️ 标的 '不存在的股票' 不在自选股中")
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_get_symbol_count(self):
        """测试获取自选股数量"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            import json
            with open('/tmp/test_symbols.json', 'w') as f:
                json.dump({
                    "股票A": {"type": "stock", "code": "000001"},
                    "股票B": {"type": "stock", "code": "000002"},
                    "股票C": {"type": "stock", "code": "000003"}
                }, f)
            
            count = WatchlistManager.get_symbol_count()
            self.assertEqual(count, 3)
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_is_in_watchlist(self):
        """测试检查标的是否在自选股中"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            import json
            with open('/tmp/test_symbols.json', 'w') as f:
                json.dump({"宁德时代": {"type": "stock", "code": "300750"}}, f)
            
            self.assertTrue(WatchlistManager.is_in_watchlist('宁德时代'))
            self.assertFalse(WatchlistManager.is_in_watchlist('比亚迪'))
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_add_symbols_batch(self):
        """测试批量添加标的"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            if os.path.exists('/tmp/test_symbols.json'):
                os.remove('/tmp/test_symbols.json')
            
            symbols_list = [
                {"name": "股票A", "type": "stock", "code": "000001"},
                {"name": "股票B", "type": "etf", "code": "510050"},
                {"name": "股票C", "type": "us", "code": "AAPL"},
            ]
            
            added_count, messages = WatchlistManager.add_symbols(symbols_list)
            self.assertEqual(added_count, 3)
            self.assertEqual(len(messages), 3)
            
            # 验证所有消息都是成功的
            for msg in messages:
                self.assertIn("成功添加", msg)
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_add_symbols_without_name(self):
        """测试添加缺少名称的标的"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            if os.path.exists('/tmp/test_symbols.json'):
                os.remove('/tmp/test_symbols.json')
            
            symbols_list = [
                {"type": "stock", "code": "000001"},  # 缺少name
                {"name": "股票B", "type": "stock", "code": "000002"},
            ]
            
            added_count, messages = WatchlistManager.add_symbols(symbols_list)
            self.assertEqual(added_count, 1)
            self.assertIn("缺少标的名称", messages[0])
            self.assertIn("成功添加", messages[1])
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_get_symbol_info(self):
        """测试获取标的详细信息"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            import json
            with open('/tmp/test_symbols.json', 'w') as f:
                json.dump({"腾讯控股": {"type": "tencent", "code": "hk00700"}}, f)
            
            info = WatchlistManager.get_symbol_info('腾讯控股')
            self.assertIsNotNone(info)
            self.assertEqual(info['type'], 'tencent')
            self.assertEqual(info['code'], 'hk00700')
            
            # 测试不存在的标的
            info = WatchlistManager.get_symbol_info('不存在的股票')
            self.assertIsNone(info)
            
            # 清理
            os.remove('/tmp/test_symbols.json')

    def test_get_symbols_by_type(self):
        """测试按类型筛选自选股"""
        with patch.object(WatchlistManager, '_get_config_path', return_value='/tmp/test_symbols.json'):
            import json
            with open('/tmp/test_symbols.json', 'w') as f:
                json.dump({
                    "股票A": {"type": "stock", "code": "000001"},
                    "ETF": {"type": "etf", "code": "510050"},
                    "股票B": {"type": "stock", "code": "000002"},
                    "美股": {"type": "us", "code": "AAPL"},
                }, f)
            
            stocks = WatchlistManager.get_symbols_by_type('stock')
            self.assertEqual(len(stocks), 2)
            self.assertIn('股票A', stocks)
            self.assertIn('股票B', stocks)
            
            etfs = WatchlistManager.get_symbols_by_type('etf')
            self.assertEqual(len(etfs), 1)
            self.assertIn('ETF', etfs)
            
            # 清理
            os.remove('/tmp/test_symbols.json')


if __name__ == '__main__':
    unittest.main()
