#!/usr/bin/env python3
"""
归因分析模块测试

测试场景：
1. 技术面归因分析
2. 归因分析器初始化
"""

import os
import sys
import unittest

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from skills.xy_inv_strategy.modules.attribution.attribution_analyzer import AttributionAnalyzer, calc_macd, calc_rsi, calc_ma


class TestAttributionAnalyzer(unittest.TestCase):
    """归因分析器测试"""
    
    def setUp(self):
        """测试前准备"""
        self.analyzer = AttributionAnalyzer("腾讯控股")
    
    def test_analyzer_initialization(self):
        """测试分析器初始化"""
        self.assertEqual(self.analyzer.symbol, "腾讯控股")
    
    def test_analyze_technical_factors(self):
        """测试技术面归因分析"""
        result = self.analyzer.analyze_technical_factors()
        
        self.assertIn("score", result)
        self.assertIn("factors", result)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
    
    def test_calc_macd(self):
        """测试MACD计算"""
        prices = [i for i in range(40)]
        
        result = calc_macd(prices)
        
        self.assertIsInstance(result, list)
        if len(result) > 0:
            self.assertEqual(len(result[0]), 3)  # (DIF, DEA, MACD)
    
    def test_calc_rsi(self):
        """测试RSI计算"""
        prices = [100, 102, 98, 105, 108, 103, 99, 101, 104, 106, 109, 112, 107, 105]
        
        result = calc_rsi(prices, 14)
        
        self.assertIsInstance(result, list)
        if len(result) > 0:
            self.assertGreaterEqual(result[-1], 0)
            self.assertLessEqual(result[-1], 100)
    
    def test_calc_ma(self):
        """测试均线计算"""
        prices = [100, 101, 102, 103, 104, 105, 106, 107, 108, 109]
        
        result = calc_ma(prices, 5)
        
        self.assertIsInstance(result, list)
        if len(result) > 0:
            self.assertGreater(result[-1], 0)


if __name__ == "__main__":
    unittest.main()
