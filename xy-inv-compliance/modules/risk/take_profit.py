#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L0止盈机制
三级止盈机制，防止盈利回吐

Author: AI Assistant
Date: 2026-05-06
"""

import logging
from typing import Dict, Optional, Tuple
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TakeProfitSystem:
    """L0止盈机制"""
    
    # 三级止盈配置
    TAKE_PROFIT_LEVELS = {
        "level_1": {
            "name": "第一级止盈",
            "profit_threshold": 0.15,  # 15%
            "sell_ratio": 0.33,       # 卖出1/3
            "emoji": "📈",
            "action": "卖出1/3，锁定部分利润"
        },
        "level_2": {
            "name": "第二级止盈",
            "profit_threshold": 0.30,  # 30%
            "sell_ratio": 0.50,       # 卖出1/2
            "emoji": "💰",
            "action": "卖出1/2，锁定更多利润"
        },
        "level_3": {
            "name": "第三级止盈",
            "profit_threshold": 0.50,  # 50%
            "sell_ratio": 1.00,       # 全部卖出
            "emoji": "🎉",
            "action": "全部卖出，锁定所有利润"
        }
    }
    
    def __init__(self):
        """初始化止盈机制"""
        logger.info("初始化止盈机制")
    
    def calculate_profit_pct(self, cost_price: float, current_price: float) -> float:
        """
        计算当前盈利百分比
        
        Args:
            cost_price: 成本价
            current_price: 当前价格
        
        Returns:
            float: 盈利百分比（负数表示亏损）
        """
        try:
            if cost_price <= 0 or current_price <= 0:
                logger.warning("价格参数无效")
                return 0.0
            
            return (current_price - cost_price) / cost_price
            
        except Exception as e:
            logger.error(f"计算盈利百分比失败: {e}")
            return 0.0
    
    def determine_take_profit_level(self, cost_price: float, current_price: float) -> Dict:
        """
        判断是否需要止盈
        
        Args:
            cost_price: 成本价
            current_price: 当前价格
        
        Returns:
            Dict: 止盈建议
        """
        try:
            # 计算盈利百分比
            profit_pct = self.calculate_profit_pct(cost_price, current_price)
            
            if profit_pct <= 0:
                return {
                    "needs_take_profit": False,
                    "profit_pct": profit_pct,
                    "message": "未盈利，无需止盈",
                    "emoji": "⚠️"
                }
            
            # 检查是否达到止盈级别（找到最高级别的止盈条件）
            matched_level = None
            for level_key, level_config in sorted(
                self.TAKE_PROFIT_LEVELS.items(), 
                key=lambda x: x[1]["profit_threshold"]
            ):
                if profit_pct >= level_config["profit_threshold"]:
                    matched_level = {"level_key": level_key, "level_config": level_config}
                else:
                    break  # 因为是排序的，后面的级别会更高，所以直接break
            
            if matched_level:
                level_key = matched_level["level_key"]
                level_config = matched_level["level_config"]
                
                suggested_action = {
                    "needs_take_profit": True,
                    "profit_pct": profit_pct,
                    "level": level_key,
                    "level_config": level_config,
                    "suggested_sell_ratio": level_config["sell_ratio"],
                    "message": (
                        f"已触发{level_config['name']}（盈利{profit_pct:.1%}），"
                        f"{level_config['action']}"
                    ),
                    "emoji": level_config["emoji"]
                }
                logger.info(f"{suggested_action['message']}")
                return suggested_action
            
            # 未达到任何止盈级别
            remaining_to_level1 = (self.TAKE_PROFIT_LEVELS["level_1"]["profit_threshold"] - profit_pct) * 100
            return {
                "needs_take_profit": False,
                "profit_pct": profit_pct,
                "message": (
                    f"当前盈利{profit_pct:.1%}，距离第一级止盈还有{remaining_to_level1:.1f}%"
                ),
                "emoji": "✅"
            }
            
        except Exception as e:
            logger.error(f"判断止盈失败: {e}")
            return {
                "needs_take_profit": False,
                "profit_pct": 0,
                "message": "无法判断止盈",
                "emoji": "❌"
            }
    
    def calculate_target_price(self, cost_price: float, level: str) -> float:
        """
        计算目标止盈价格
        
        Args:
            cost_price: 成本价
            level: 止盈级别（level_1/level_2/level_3）
        
        Returns:
            float: 目标止盈价格
        """
        try:
            level_config = self.TAKE_PROFIT_LEVELS.get(level)
            if not level_config:
                logger.warning(f"无效的止盈级别: {level}")
                return 0.0
            
            return cost_price * (1 + level_config["profit_threshold"])
            
        except Exception as e:
            logger.error(f"计算目标止盈价格失败: {e}")
            return 0.0
    
    def format_take_profit_report(self, symbol: str, cost_price: float, 
                                 current_price: float, report_type: str = "brief") -> str:
        """
        格式化止盈报告
        
        Args:
            symbol: 股票代码
            cost_price: 成本价
            current_price: 当前价格
            report_type: 报告类型（brief/detail）
        
        Returns:
            str: 格式化的止盈报告
        """
        try:
            result = self.determine_take_profit_level(cost_price, current_price)
            
            lines = []
            
            if report_type == "brief":
                lines.append(f"**{result['emoji']} 止盈建议**")
                lines.append(f"- {result['message']}")
            else:
                lines.append(f"## {result['emoji']} {symbol} 止盈分析")
                lines.append("")
                
                lines.append(f"**当前价格**: {current_price:.2f}")
                lines.append(f"**成本价**: {cost_price:.2f}")
                lines.append(f"**盈利**: {result['profit_pct']:.1%}")
                lines.append("")
                
                lines.append(f"**止盈建议**: {result['message']}")
                lines.append("")
                
                if result.get("needs_take_profit"):
                    level_config = result.get("level_config", {})
                    lines.append(f"**建议卖出比例**: {level_config.get('sell_ratio', 0) * 100:.0f}%")
                else:
                    # 显示目标止盈价格
                    lines.append("**三级止盈目标价**:")
                    for level_key, level_config in sorted(
                        self.TAKE_PROFIT_LEVELS.items(), 
                        key=lambda x: x[1]["profit_threshold"]
                    ):
                        target_price = self.calculate_target_price(cost_price, level_key)
                        lines.append(
                            f"- {level_config['emoji']} {level_config['name']} "
                            f"({level_config['profit_threshold'] * 100:.0f}%): "
                            f"{target_price:.2f}"
                        )
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"格式化止盈报告失败: {e}")
            return f"❌ 止盈分析失败: {e}"


def test_take_profit_system():
    """测试止盈系统"""
    print("=" * 60)
    print("止盈机制测试")
    print("=" * 60)
    
    # 创建止盈系统实例
    system = TakeProfitSystem()
    
    # 测试场景1：成本价10元，当前价10元
    print("\n【测试1：成本价10元，当前价10元】")
    result = system.determine_take_profit_level(10, 10)
    print(f"{result['emoji']} {result['message']}")
    
    # 测试场景2：成本价10元，当前价11元
    print("\n【测试2：成本价10元，当前价11元】")
    result = system.determine_take_profit_level(10, 11)
    print(f"{result['emoji']} {result['message']}")
    
    # 测试场景3：成本价10元，当前价12元
    print("\n【测试3：成本价10元，当前价12元】")
    result = system.determine_take_profit_level(10, 12)
    print(f"{result['emoji']} {result['message']}")
    
    # 测试场景4：成本价10元，当前价11.5元（15%）
    print("\n【测试4：成本价10元，当前价11.5元】")
    result = system.determine_take_profit_level(10, 11.5)
    print(f"{result['emoji']} {result['message']}")
    if result.get("needs_take_profit"):
        print(f"建议卖出比例: {result.get('suggested_sell_ratio', 0) * 100:.0f}%")
    
    # 测试场景5：成本价10元，当前价13元（30%）
    print("\n【测试5：成本价10元，当前价13元】")
    result = system.determine_take_profit_level(10, 13)
    print(f"{result['emoji']} {result['message']}")
    if result.get("needs_take_profit"):
        print(f"建议卖出比例: {result.get('suggested_sell_ratio', 0) * 100:.0f}%")
    
    # 测试场景6：成本价10元，当前价15元（50%）
    print("\n【测试6：成本价10元，当前价15元】")
    result = system.determine_take_profit_level(10, 15)
    print(f"{result['emoji']} {result['message']}")
    if result.get("needs_take_profit"):
        print(f"建议卖出比例: {result.get('suggested_sell_ratio', 0) * 100:.0f}%")
    
    # 测试场景7：成本价10元，当前价16元（60%）
    print("\n【测试7：成本价10元，当前价16元】")
    result = system.determine_take_profit_level(10, 16)
    print(f"{result['emoji']} {result['message']}")
    if result.get("needs_take_profit"):
        print(f"建议卖出比例: {result.get('suggested_sell_ratio', 0) * 100:.0f}%")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    test_take_profit_system()
