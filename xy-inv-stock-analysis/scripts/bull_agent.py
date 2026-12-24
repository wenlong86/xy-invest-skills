#!/usr/bin/env python3
"""
向阳投资大脑 — 多头Agent（Bull Agent）

功能：寻找买入理由，生成看多论据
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


class BullAgent:
    """多头Agent - 寻找买入理由"""
    
    def __init__(self):
        self.name = "多头Agent"
        self.role = "寻找买入理由，生成看多论据"
    
    def analyze(self, symbol: str) -> Dict:
        """
        分析标的，生成看多论据
        
        Args:
            symbol: 标的代码
        
        Returns:
            {
                'arguments': List[str],  # 多头论据列表
                'strength': int,         # 多头强度（0-100）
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
        
        # 4. 分析趋势
        trend_args = self._analyze_trend(symbol)
        arguments.extend(trend_args['arguments'])
        strength += trend_args['strength']
        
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
        if '多头' in trend.get('signal', ''):
            arguments.append(f"**趋势多头排列** - 短期均线上穿长期均线，趋势向上")
            strength += 20
        
        # 均值回归
        mean = details.get('均值回归', {})
        if '超卖' in mean.get('signal', '') or '低估' in mean.get('signal', ''):
            arguments.append(f"**均值回归机会** - 价格偏离均值较远，存在回归机会")
            strength += 15
        
        # 动量冲浪
        momentum = details.get('动量冲浪', {})
        if '强势' in momentum.get('signal', '') or '突破' in momentum.get('signal', ''):
            arguments.append(f"**动量强势** - 近期表现强势，动量向上")
            strength += 20
        
        # 价值抄底
        value = details.get('价值抄底', {})
        if '低估' in value.get('signal', '') or '买入' in value.get('signal', ''):
            arguments.append(f"**价值低估** - 当前估值较低，具备投资价值")
            strength += 15
        
        return {'arguments': arguments, 'strength': strength}
    
    def _analyze_score(self, score: float, suggestion: str) -> Dict:
        """分析评分"""
        arguments = []
        strength = 0
        
        if score >= 70:
            arguments.append(f"**评分较高** - 综合评分{score}分，系统强烈看好")
            strength += 25
        elif score >= 60:
            arguments.append(f"**评分良好** - 综合评分{score}分，高于中性线")
            strength += 15
        elif score >= 50:
            arguments.append(f"**评分中性偏多** - 综合评分{score}分，略高于中性")
            strength += 5
        
        if '买入' in suggestion or '强买' in suggestion or '持有' in suggestion:
            if not any('评分' in arg for arg in arguments):
                arguments.append(f"**系统建议** - {suggestion}，具备持有价值")
                strength += 10
        
        return {'arguments': arguments, 'strength': strength}
    
    def _analyze_trend(self, symbol: str) -> Dict:
        """分析趋势"""
        arguments = []
        strength = 0
        
        # 从数据库获取最新数据
        data = MarketKlinesDB.get_klines(symbol, limit=5)
        
        if not data or len(data) < 5:
            return {'arguments': arguments, 'strength': strength}
        
        # 计算涨跌幅
        latest = data[-1]
        prev = data[-2]
        
        change_pct = ((latest['close'] - prev['close']) / prev['close']) * 100
        
        if change_pct > 3:
            arguments.append(f"**大涨{change_pct:.1f}%** - 近期表现强势，资金流入")
            strength += 15
        elif change_pct > 1:
            arguments.append(f"**上涨{change_pct:.1f}%** - 近期表现良好")
            strength += 10
        
        # 分析成交量（如果有）
        if 'volume' in latest and latest['volume'] > 0:
            avg_volume = sum([d.get('volume', 0) for d in data[-5:]]) / 5
            if latest['volume'] > avg_volume * 1.5:
                arguments.append(f"**成交量放大** - 近期成交量明显放大，资金关注度高")
                strength += 10
        
        return {'arguments': arguments, 'strength': strength}


def main():
    """测试多头Agent"""
    print("🧪 多头Agent测试\n")
    
    agent = BullAgent()
    
    symbols = ['平安银行', 'A500ETF南方', '腾讯控股']
    
    for symbol in symbols:
        result = agent.analyze(symbol)
        
        print(f"📊 {symbol} 多头分析：")
        print(f"  强度: {result['strength']}/100")
        print(f"  置信度: {result['confidence']:.2f}")
        print(f"  论据：")
        for i, arg in enumerate(result['arguments'], 1):
            print(f"    {i}. {arg}")
        print()


if __name__ == '__main__':
    main()
