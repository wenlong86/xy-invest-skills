#!/usr/bin/env python3
"""
向阳投资大脑 — 统一评分模块

功能：
1. 提供统一的评分逻辑
2. 报告引擎和影子账户都使用同一套评分系统
3. 避免评分不一致的问题
"""

import os
import sys
from typing import Dict, Tuple

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_strategy.modules.strategy.strategy_signals import generate_strategy_signals


def get_unified_score(symbol: str) -> Tuple[float, str, Dict]:
    """
    获取统一评分
    
    Args:
        symbol: 标的代码
    
    Returns:
        (score, suggestion, details): (评分, 建议, 详细信息)
    """
    try:
        # 策略信号
        strategy = generate_strategy_signals(symbol)
        
        # 综合评分
        score = strategy.get('综合评分', 50)
        
        # 操作建议
        suggestion = strategy.get('操作建议', '观望')
        
        # 策略明细
        details = strategy.get('策略明细', {})
        
        return score, suggestion, details
    
    except Exception as e:
        print(f"❌ 获取{symbol}评分失败: {e}")
        return 50.0, '观望', {}


def convert_score_to_signal(score: float, suggestion: str) -> str:
    """
    转换评分为买入/卖出信号
    
    Args:
        score: 综合评分（0-100）
        suggestion: 操作建议
    
    Returns:
        信号（buy, sell, hold）
    """
    # 根据评分判断（阈值：60买入，40卖出）
    if score >= 60:
        return 'buy'
    elif score <= 40:
        return 'sell'
    
    # 根据建议判断
    if '买入' in suggestion or '强买' in suggestion or '持有' in suggestion:
        return 'buy'
    elif '卖出' in suggestion or '减仓' in suggestion:
        return 'sell'
    
    return 'hold'


def main():
    """测试统一评分模块"""
    print("🧪 统一评分模块测试\n")
    
    symbols = ['平安银行', 'A500ETF南方', '腾讯控股', '海尔智家', '盈富基金']
    
    print(f"📊 评分测试（{len(symbols)}只标的）：\n")
    
    for symbol in symbols:
        score, suggestion, details = get_unified_score(symbol)
        signal = convert_score_to_signal(score, suggestion)
        
        print(f"  {symbol}:")
        print(f"    评分: {score}分")
        print(f"    建议: {suggestion}")
        print(f"    信号: {signal}")
        print()


if __name__ == '__main__':
    main()
