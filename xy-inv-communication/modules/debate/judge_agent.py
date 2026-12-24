#!/usr/bin/env python3
"""
向阳投资大脑 — 评委Agent（Judge Agent）

功能：综合多空论据，做出最终裁决
"""

import os
import sys
from typing import Dict, List

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class JudgeAgent:
    """评委Agent - 综合裁决"""
    
    def __init__(self):
        self.name = "评委Agent"
        self.role = "综合多空论据，做出最终裁决"
    
    def judge(self, bull_result: Dict, bear_result: Dict, symbol: str) -> Dict:
        """
        综合多空论据，做出裁决
        
        Args:
            bull_result: 多头Agent的分析结果
            bear_result: 空头Agent的分析结果
            symbol: 标的代码
        
        Returns:
            {
                'verdict': str,          # 裁决（买入/卖出/持有）
                'bull_strength': int,    # 多头强度（0-100）
                'bear_strength': int,    # 空头强度（0-100）
                'confidence': float,     # 置信度（0-1）
                'reasoning': str,        # 裁决理由
                'bull_args': List[str],  # 多头论据
                'bear_args': List[str]   # 空头论据
            }
        """
        bull_strength = bull_result.get('strength', 0)
        bear_strength = bear_result.get('strength', 0)
        
        bull_args = bull_result.get('arguments', [])
        bear_args = bear_result.get('arguments', [])
        
        # 计算强度差异
        strength_diff = bull_strength - bear_strength
        
        # 根据强度差异做出裁决
        if strength_diff >= 30:
            verdict = '买入'
            confidence = min(0.9, 0.6 + (strength_diff - 30) / 100)
            reasoning = f"多头论据明显更强，建议买入。多头强度{bull_strength}分远高于空头强度{bear_strength}分。"
        elif strength_diff >= 15:
            verdict = '持有'
            confidence = min(0.8, 0.5 + (strength_diff - 15) / 50)
            reasoning = f"多头论据较强，建议持有。多头强度{bull_strength}分高于空头强度{bear_strength}分。"
        elif strength_diff >= -15:
            verdict = '观望'
            confidence = 0.5
            reasoning = f"多空力量均衡，建议观望。多头强度{bull_strength}分，空头强度{bear_strength}分，差异不大。"
        elif strength_diff >= -30:
            verdict = '减仓'
            confidence = min(0.8, 0.5 + (abs(strength_diff) - 15) / 50)
            reasoning = f"空头论据较强，建议减仓。空头强度{bear_strength}分高于多头强度{bull_strength}分。"
        else:
            verdict = '卖出'
            confidence = min(0.9, 0.6 + (abs(strength_diff) - 30) / 100)
            reasoning = f"空头论据明显更强，建议卖出。空头强度{bear_strength}分远高于多头强度{bull_strength}分。"
        
        return {
            'verdict': verdict,
            'bull_strength': bull_strength,
            'bear_strength': bear_strength,
            'confidence': confidence,
            'reasoning': reasoning,
            'bull_args': bull_args,
            'bear_args': bear_args
        }
    
    def generate_report(self, judgment: Dict, symbol: str) -> str:
        """
        生成辩论报告
        
        Args:
            judgment: 裁决结果
            symbol: 标的代码
        
        Returns:
            报告文本
        """
        lines = []
        
        lines.append(f"## ⚖️ 多空辩论：{symbol}")
        lines.append("")
        
        # 多头论据
        lines.append("### 🐂 多头论据")
        if judgment['bull_args']:
            for i, arg in enumerate(judgment['bull_args'], 1):
                lines.append(f"{i}. {arg}")
        else:
            lines.append("无明确多头论据")
        lines.append("")
        
        # 空头论据
        lines.append("### 🐻 空头论据")
        if judgment['bear_args']:
            for i, arg in enumerate(judgment['bear_args'], 1):
                lines.append(f"{i}. {arg}")
        else:
            lines.append("无明确空头论据")
        lines.append("")
        
        # 评委裁决
        lines.append("### ⚖️ 评委裁决")
        lines.append(f"- **多头强度**: {'⭐' * min(5, judgment['bull_strength'] // 20)} ({judgment['bull_strength']}/100)")
        lines.append(f"- **空头强度**: {'⭐' * min(5, judgment['bear_strength'] // 20)} ({judgment['bear_strength']}/100)")
        lines.append(f"- **最终裁决**: **{judgment['verdict']}**")
        lines.append(f"- **置信度**: {judgment['confidence']:.0%}")
        lines.append("")
        lines.append(f"**建议**: {judgment['reasoning']}")
        
        return "\n".join(lines)


def main():
    """测试评委Agent"""
    print("🧪 评委Agent测试\n")
    
    from bull_agent import BullAgent
    from bear_agent import BearAgent
    
    bull = BullAgent()
    bear = BearAgent()
    judge = JudgeAgent()
    
    symbols = ['平安银行', 'A500ETF南方', '腾讯控股']
    
    for symbol in symbols:
        # 多空分析
        bull_result = bull.analyze(symbol)
        bear_result = bear.analyze(symbol)
        
        # 裁决
        judgment = judge.judge(bull_result, bear_result, symbol)
        
        # 生成报告
        report = judge.generate_report(judgment, symbol)
        
        print(report)
        print("\n" + "="*60 + "\n")


if __name__ == '__main__':
    main()
