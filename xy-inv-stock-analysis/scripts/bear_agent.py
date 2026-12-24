#!/usr/bin/env python3
"""
向阳投资大脑 — 空头Agent（Bear Agent）

功能：寻找卖出理由，生成看空论据
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
from typing import Dict, List

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from skills.xy_inv_strategy.modules.strategy.strategy_signals import generate_strategy_signals
from modules.core.db_helper import MarketKlinesDB


class BearAgent:
    """空头Agent - 寻找卖出理由"""
    
    def __init__(self):
        self.name = "空头Agent"
        self.role = "寻找卖出理由，生成看空论据"
    
    def analyze(self, symbol: str) -> Dict:
        """
        分析标的，生成看空论据
        
        Args:
            symbol: 标的代码
        
        Returns:
            {
                'arguments': List[str],  # 空头论据列表
                'strength': int,         # 空头强度（0-100）
                'confidence': float      # 置信度（0-1）
            }
        """
        arguments = []
        strength = 0
        
        # 1. 获取策略信号
        strategy = generate_strategy_signals(symbol)
        score = strategy.get('综合评分', 50)
        suggestion = strategy.get('操作建议', '观望')
        details = strategy.get('策略明细', {})
        
        # 2. 分析技术指标
        technical_args = self._analyze_technical(symbol, details)
        arguments.extend(technical_args['arguments'])
        strength += technical_args['strength']
        
        # 3. 分析评分
        score_args = self._analyze_score(score, suggestion)
        arguments.extend(score_args['arguments'])
        strength += score_args['strength']
        
        # 4. 分析风险
        risk_args = self._analyze_risk(symbol)
        arguments.extend(risk_args['arguments'])
        strength += risk_args['strength']
        
        # 限制强度范围（0-100）
        strength = min(100, max(0, strength))
        
        # 计算置信度
        confidence = min(1.0, strength / 100)
        
        return {
            'arguments': arguments[:5],  # 最多5条论据
            'strength': strength,
            'confidence': confidence
        }
    
    def _analyze_technical(self, symbol: str, details: Dict) -> Dict:
        """分析技术指标"""
        arguments = []
        strength = 0
        
        # 趋势跟踪
        trend = details.get('趋势跟踪', {})
        if '空头' in trend.get('signal', ''):
            arguments.append(f"**趋势空头排列** - 短期均线下穿长期均线，趋势向下")
            strength += 20
        
        # 均值回归
        mean = details.get('均值回归', {})
        if '超买' in mean.get('signal', '') or '高估' in mean.get('signal', ''):
            arguments.append(f"**均值回归风险** - 价格偏离均值较远，存在回调风险")
            strength += 15
        
        # 动量冲浪
        momentum = details.get('动量冲浪', {})
        if '弱势' in momentum.get('signal', '') or '跌破' in momentum.get('signal', ''):
            arguments.append(f"**动量弱势** - 近期表现弱势，动量向下")
            strength += 20
        
        # 价值抄底
        value = details.get('价值抄底', {})
        if '高估' in value.get('signal', '') or '卖出' in value.get('signal', ''):
            arguments.append(f"**价值高估** - 当前估值较高，存在下跌风险")
            strength += 15
        
        return {'arguments': arguments, 'strength': strength}
    
    def _analyze_score(self, score: float, suggestion: str) -> Dict:
        """分析评分"""
        arguments = []
        strength = 0
        
        if score <= 30:
            arguments.append(f"**评分较低** - 综合评分{score}分，系统强烈看空")
            strength += 25
        elif score <= 40:
            arguments.append(f"**评分偏空** - 综合评分{score}分，低于中性线")
            strength += 15
        elif score < 50:
            arguments.append(f"**评分中性偏空** - 综合评分{score}分，略低于中性")
            strength += 5
        
        if '卖出' in suggestion or '减仓' in suggestion:
            if not any('评分' in arg for arg in arguments):
                arguments.append(f"**系统建议** - {suggestion}，存在下跌风险")
                strength += 10
        
        return {'arguments': arguments, 'strength': strength}
    
    def _analyze_risk(self, symbol: str) -> Dict:
        """分析风险"""
        arguments = []
        strength = 0
        
        # 从数据库获取最新数据
        data = MarketKlinesDB.get_klines(symbol, limit=20)
        
        if not data or len(data) < 20:
            return {'arguments': arguments, 'strength': strength}
        
        # 计算涨跌幅
        latest = data[-1]
        prev = data[-2]
        
        change_pct = ((latest['close'] - prev['close']) / prev['close']) * 100
        
        if change_pct < -3:
            arguments.append(f"**大跌{abs(change_pct):.1f}%** - 近期表现弱势，资金流出")
            strength += 15
        elif change_pct < -1:
            arguments.append(f"**下跌{abs(change_pct):.1f}%** - 近期表现不佳")
            strength += 10
        
        # 分析RSI（超买风险）
        if 'rsi' in latest:
            rsi = latest['rsi']
            if rsi > 70:
                arguments.append(f"**RSI超买** - RSI值{rsi:.1f}，短期可能回调")
                strength += 15
            elif rsi > 65:
                arguments.append(f"**RSI偏高** - RSI值{rsi:.1f}，注意回调风险")
                strength += 10
        
        # 分析近期涨幅
        first = data[0]
        total_change = ((latest['close'] - first['close']) / first['close']) * 100
        
        if total_change > 20:
            arguments.append(f"**涨幅较大** - 近期涨幅{total_change:.1f}%，存在获利盘压力")
            strength += 15
        elif total_change > 10:
            arguments.append(f"**涨幅较多** - 近期涨幅{total_change:.1f}%，注意回调风险")
            strength += 10
        
        return {'arguments': arguments, 'strength': strength}


def main():
    """测试空头Agent"""
    print("🧪 空头Agent测试\n")
    
    agent = BearAgent()
    
    symbols = ['平安银行', 'A500ETF南方', '腾讯控股']
    
    for symbol in symbols:
        result = agent.analyze(symbol)
        
        print(f"📊 {symbol} 空头分析：")
        print(f"  强度: {result['strength']}/100")
        print(f"  置信度: {result['confidence']:.2f}")
        print(f"  论据：")
        for i, arg in enumerate(result['arguments'], 1):
            print(f"    {i}. {arg}")
        print()


if __name__ == '__main__':
    main()
