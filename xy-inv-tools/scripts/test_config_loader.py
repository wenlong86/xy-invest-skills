#!/usr/bin/env python3
"""
config_loader.py 单元测试
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from modules.config_loader import config, ConfigLoader


class TestConfigLoader(unittest.TestCase):
    """配置加载器测试"""
    
    def test_singleton(self):
        """测试单例模式"""
        config1 = ConfigLoader()
        config2 = ConfigLoader()
        self.assertIs(config1, config2)
    
    def test_get_risk_config(self):
        """测试获取风控配置"""
        risk_config = config.get_risk_config()
        self.assertIsInstance(risk_config, dict)
        self.assertIn('stop_loss', risk_config)
        self.assertIn('concentration', risk_config)
    
    def test_get_strategy_config(self):
        """测试获取策略配置"""
        strategy_config = config.get_strategy_config()
        self.assertIsInstance(strategy_config, dict)
        self.assertIn('value', strategy_config)
        self.assertIn('trend', strategy_config)
    
    def test_get_nested_key(self):
        """测试获取嵌套配置项"""
        stop_loss_pct = config.get('risk.stop_loss.default_pct')
        self.assertIsInstance(stop_loss_pct, float)
        self.assertEqual(stop_loss_pct, 0.08)
    
    def test_default_value(self):
        """测试默认值返回"""
        non_existent = config.get('non.existent.key', 'default')
        self.assertEqual(non_existent, 'default')
    
    def test_allocation_config(self):
        """测试仓位配置"""
        allocation = config.get_allocation_config()
        self.assertIsInstance(allocation, dict)
        self.assertIn('levels', allocation)


if __name__ == '__main__':
    unittest.main()
