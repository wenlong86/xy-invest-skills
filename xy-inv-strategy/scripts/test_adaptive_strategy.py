#!/usr/bin/env python3
"""
adaptive_strategy.py 单元测试
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from skills.xy_inv_strategy.modules.strategy.adaptive_strategy import AdaptiveStrategy


class TestAdaptiveStrategy(unittest.TestCase):
    """自适应策略测试"""
    
    def setUp(self):
        """测试前设置"""
        self.strategy = AdaptiveStrategy()
    
    def test_initial_state(self):
        """测试初始状态"""
        self.assertEqual(self.strategy.current_regime, 'range')
    
    def test_detect_bull_market(self):
        """测试牛市检测"""
        market_data = {
            'ma20': 105,
            'ma60': 100,
            'rsi14': 60,
            'volatility': 0.2,
            'trend_strength': 0.03
        }
        regime = self.strategy.detect_regime(market_data)
        self.assertEqual(regime, 'bull')
    
    def test_detect_bear_market(self):
        """测试熊市检测"""
        market_data = {
            'ma20': 95,
            'ma60': 100,
            'rsi14': 40,
            'volatility': 0.2,
            'trend_strength': -0.03
        }
        regime = self.strategy.detect_regime(market_data)
        self.assertEqual(regime, 'bear')
    
    def test_detect_range_market(self):
        """测试震荡市检测"""
        market_data = {
            'ma20': 100,
            'ma60': 100,
            'rsi14': 50,
            'volatility': 0.2,
            'trend_strength': 0.0
        }
        regime = self.strategy.detect_regime(market_data)
        self.assertEqual(regime, 'range')
    
    def test_get_params(self):
        """测试参数获取"""
        params = self.strategy.get_params('bull')
        self.assertIsInstance(params, dict)
        self.assertIn('value', params)
        self.assertIn('trend', params)
    
    def test_get_strategy_weight(self):
        """测试策略权重获取"""
        self.strategy.current_regime = 'bull'
        self.strategy.params = self.strategy.get_params('bull')  # 更新参数
        weight = self.strategy.get_strategy_weight('value')
        self.assertEqual(weight, 0.4)
    
    def test_regime_description(self):
        """测试状态描述"""
        descriptions = {
            'bull': '🟢 牛市',
            'bear': '🔴 熊市',
            'range': '🟡 震荡市'
        }
        for regime, expected in descriptions.items():
            self.strategy.current_regime = regime
            desc = self.strategy.get_regime_description()
            self.assertIn(expected, desc)


if __name__ == '__main__':
    unittest.main()
