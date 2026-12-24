#!/usr/bin/env python3
"""
风险控制模块测试

测试场景：
1. 风险等级计算
2. ATR计算
"""

import os
import sys
import unittest

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from skills.xy_inv_compliance.modules.risk.risk_manager import RiskManager, calc_atr


class TestRiskManager(unittest.TestCase):
    """风险管理器测试"""
    
    def setUp(self):
        """测试前准备"""
        self.risk_manager = RiskManager()
    
    def test_calc_risk_level(self):
        """测试风险等级计算"""
        result = self.risk_manager.calc_risk_level("腾讯控股", 0.10)
        
        self.assertIn("level", result)
        self.assertIn("score", result)
        self.assertIn("alerts", result)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
    
    def test_calc_atr(self):
        """测试ATR计算"""
        klines = [
            {"high": 105, "low": 95, "close": 100, "open": 102},
            {"high": 108, "low": 98, "close": 105, "open": 100},
            {"high": 110, "low": 100, "close": 108, "open": 105},
            {"high": 106, "low": 96, "close": 100, "open": 108},
            {"high": 102, "low": 92, "close": 98, "open": 100},
        ]
        
        atr = calc_atr(klines, period=4)
        
        self.assertGreater(atr, 0)
        self.assertLess(atr, 20)


if __name__ == "__main__":
    unittest.main()
