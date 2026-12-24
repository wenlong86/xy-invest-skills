#!/usr/bin/env python3
"""
机会挖掘引擎集成测试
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
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.analysis.opportunity_miner import add_to_watchlist
from modules.opportunities.hotspot_engine import Opportunity


class TestOpportunityMinerIntegration(unittest.TestCase):
    """机会挖掘集成测试类"""

    def setUp(self):
        """测试前准备"""
        # 创建模拟机会数据
        self.mock_opportunities = [
            Opportunity(
                id="opp-001",
                name="AI芯片机会",
                type="breakout",
                time_frame="short",
                stocks=["XXX科技", "YYY半导体"],
                reason="AI芯片板块技术面突破，英伟达发布新芯片",
                confidence=0.75,
                risk_level="medium"
            ),
            Opportunity(
                id="opp-002",
                name="消费复苏机会",
                type="reversal",
                time_frame="medium",
                stocks=["ZZZ消费"],
                reason="消费板块估值修复，消费刺激政策出台",
                confidence=0.80,
                risk_level="low"
            ),
        ]

    def test_add_to_watchlist_empty(self):
        """测试空机会列表"""
        with patch('scripts.analysis.opportunity_miner.WatchlistManager') as mock_watchlist:
            mock_watchlist.is_in_watchlist.return_value = False
            
            add_to_watchlist([])
            
            # 不应调用添加方法
            mock_watchlist.add_symbols.assert_not_called()

    def test_add_to_watchlist_with_opportunities(self):
        """测试添加机会标的到自选股"""
        with patch('scripts.analysis.opportunity_miner.WatchlistManager') as mock_watchlist:
            mock_watchlist.is_in_watchlist.return_value = False
            mock_watchlist.add_symbols.return_value = (3, [
                "✅ 成功添加 'XXX科技' 到自选股",
                "✅ 成功添加 'YYY半导体' 到自选股", 
                "✅ 成功添加 'ZZZ消费' 到自选股"
            ])
            
            add_to_watchlist(self.mock_opportunities)
            
            # 验证调用
            mock_watchlist.add_symbols.assert_called_once()
            call_args = mock_watchlist.add_symbols.call_args[0][0]
            
            # 验证标的列表
            self.assertEqual(len(call_args), 3)
            self.assertEqual(call_args[0]["name"], "XXX科技")
            self.assertEqual(call_args[1]["name"], "YYY半导体")
            self.assertEqual(call_args[2]["name"], "ZZZ消费")

    def test_add_to_watchlist_skip_existing(self):
        """测试跳过已存在的标的"""
        with patch('scripts.analysis.opportunity_miner.WatchlistManager') as mock_watchlist:
            # 模拟XXX科技已在自选股中
            def is_in_watchlist_side_effect(name):
                return name == "XXX科技"
            
            mock_watchlist.is_in_watchlist.side_effect = is_in_watchlist_side_effect
            mock_watchlist.add_symbols.return_value = (2, [
                "✅ 成功添加 'YYY半导体' 到自选股",
                "✅ 成功添加 'ZZZ消费' 到自选股"
            ])
            
            add_to_watchlist(self.mock_opportunities)
            
            # 验证只添加了2个新标的
            mock_watchlist.add_symbols.assert_called_once()
            call_args = mock_watchlist.add_symbols.call_args[0][0]
            self.assertEqual(len(call_args), 2)
            
            # XXX科技不应在添加列表中
            names = [item["name"] for item in call_args]
            self.assertNotIn("XXX科技", names)
            self.assertIn("YYY半导体", names)
            self.assertIn("ZZZ消费", names)

    def test_add_to_watchlist_all_existing(self):
        """测试所有标的都已存在"""
        with patch('scripts.analysis.opportunity_miner.WatchlistManager') as mock_watchlist:
            mock_watchlist.is_in_watchlist.return_value = True
            
            add_to_watchlist(self.mock_opportunities)
            
            # 不应调用添加方法
            mock_watchlist.add_symbols.assert_not_called()


if __name__ == '__main__':
    unittest.main()
