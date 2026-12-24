#!/usr/bin/env python3
"""
向阳投资大脑 — 辩论引擎

功能：协调多头Agent、空头Agent和评委Agent，生成辩论报告
"""

import os
import sys
from typing import Dict, List

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from skills.xy_inv_communication.modules.debate.bull_agent import BullAgent
from skills.xy_inv_communication.modules.debate.bear_agent import BearAgent
from skills.xy_inv_communication.modules.debate.judge_agent import JudgeAgent


class DebateEngine:
    """辩论引擎 - 协调多空辩论"""
    
    def __init__(self):
        self.bull = BullAgent()
        self.bear = BearAgent()
        self.judge = JudgeAgent()
    
    def debate(self, symbol: str) -> Dict:
        """
        对标的进行多空辩论
        
        Args:
            symbol: 标的代码
        
        Returns:
            辩论结果字典
        """
        # 多头分析
        bull_result = self.bull.analyze(symbol)
        
        # 空头分析
        bear_result = self.bear.analyze(symbol)
        
        # 评委裁决
        judgment = self.judge.judge(bull_result, bear_result, symbol)
        
        return judgment
    
    def generate_debate_report(self, symbol: str) -> str:
        """
        生成辩论报告
        
        Args:
            symbol: 标的代码
        
        Returns:
            辩论报告文本
        """
        judgment = self.debate(symbol)
        return self.judge.generate_report(judgment, symbol)
    
    def batch_debate(self, symbols: List[str]) -> List[Dict]:
        """
        批量辩论
        
        Args:
            symbols: 标的列表
        
        Returns:
            辩论结果列表
        """
        results = []
        
        for symbol in symbols:
            judgment = self.debate(symbol)
            results.append(judgment)
        
        return results


def main():
    """测试辩论引擎"""
    print("🧪 辩论引擎测试\n")
    
    engine = DebateEngine()
    
    symbols = ['平安银行', 'A500ETF南方', '腾讯控股']
    
    for symbol in symbols:
        report = engine.generate_debate_report(symbol)
        print(report)
        print("\n" + "="*60 + "\n")


if __name__ == '__main__':
    main()
