#!/usr/bin/env python3
"""
向阳投资大脑 — 辩论报告生成器

功能：生成辩论报告，集成到投资报告中
"""

import os
import sys
from typing import List

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from skills.xy_inv_communication.modules.debate.debate_engine import DebateEngine


def generate_debate_section(symbols: List[str], top_n: int = 5) -> str:
    """
    生成辩论报告部分
    
    Args:
        symbols: 标的列表
        top_n: 生成前N只标的的辩论报告
    
    Returns:
        辩论报告文本
    """
    try:
        engine = DebateEngine()
        
        lines = []
        lines.append("---")
        lines.append("")
        lines.append("## ⚖️ 多空辩论")
        lines.append("")
        
        # 只生成前N只标的的辩论报告
        for symbol in symbols[:top_n]:
            judgment = engine.debate(symbol)
            
            # 简化显示
            lines.append(f"### {symbol}")
            lines.append("")
            
            # 多头论据（只显示前3条）
            lines.append("**🐂 多头论据**：")
            if judgment['bull_args']:
                for i, arg in enumerate(judgment['bull_args'][:3], 1):
                    lines.append(f"  {i}. {arg}")
            else:
                lines.append("  无明确多头论据")
            lines.append("")
            
            # 空头论据（只显示前3条）
            lines.append("**🐻 空头论据**：")
            if judgment['bear_args']:
                for i, arg in enumerate(judgment['bear_args'][:3], 1):
                    lines.append(f"  {i}. {arg}")
            else:
                lines.append("  无明确空头论据")
            lines.append("")
            
            # 裁决
            lines.append(f"**⚖️ 裁决**: {judgment['verdict']} (多头{judgment['bull_strength']}分 vs 空头{judgment['bear_strength']}分)")
            lines.append("")
            lines.append("---")
            lines.append("")
        
        return "\n".join(lines)
    
    except Exception as e:
        print(f"❌ 生成辩论报告失败: {e}")
        return ""


def main():
    """测试辩论报告生成器"""
    print("🧪 辩论报告生成器测试\n")
    
    symbols = ['平安银行', 'A500ETF南方', '腾讯控股', '海尔智家', '盈富基金']
    
    report = generate_debate_section(symbols, top_n=3)
    
    print(report)


if __name__ == '__main__':
    main()
