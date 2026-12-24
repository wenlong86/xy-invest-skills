#!/usr/bin/env python3
"""
向阳投资大脑 — 影子账户管理器 V2

改进：
1. 使用报告引擎的统一评分逻辑
2. 确保评分一致性
3. 自动跟踪系统信号
"""

import os
import sys
import json
from datetime import datetime
from typing import Dict, List

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_tools.modules.account.shadow_account import ShadowAccount
from skills.xy_inv_tools.modules.core.db_helper import MarketKlinesDB


class ShadowAccountManagerV2:
    """影子账户管理器V2 - 使用统一评分"""
    
    def __init__(self, db_path: str = None):
        """初始化影子账户管理器"""
        self.shadow_account = ShadowAccount(db_path)
        self.db_path = db_path or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data', 'investment_brain.db')
    
    def process_report_scores(self, report_analyses: List[Dict]):
        """
        处理报告中的评分数据，更新影子账户
        
        Args:
            report_analyses: 报告中的分析数据列表
                格式: [{'symbol': '平安银行', 'score': 62.5, 'suggestion': '持有', ...}, ...]
        """
        print(f"📊 处理 {len(report_analyses)} 只标的的系统信号...")
        
        for item in report_analyses:
            symbol = item.get('symbol')
            score = item.get('score', 50)
            suggestion = item.get('suggestion', '观望')
            
            # 转换为信号
            signal = self._convert_score_to_signal(score, suggestion)
            
            # 获取当前价格
            current_price = self._get_current_price(symbol)
            
            if current_price and signal != 'hold':
                # 执行信号
                reason = f"综合评分:{score}分, {suggestion}"
                self.shadow_account.execute_signal(
                    symbol=symbol,
                    signal=signal,
                    price=current_price,
                    signal_strength=score - 50,
                    reason=reason
                )
                print(f"  ✅ {symbol}: {signal} @ {current_price:.3f} (评分:{score}分)")
    
    def _convert_score_to_signal(self, score: float, suggestion: str) -> str:
        """转换评分为买入/卖出信号"""
        if score >= 60:
            return 'buy'
        elif score <= 40:
            return 'sell'
        
        if '买入' in suggestion or '强买' in suggestion or '持有' in suggestion:
            return 'buy'
        elif '卖出' in suggestion or '减仓' in suggestion:
            return 'sell'
        
        return 'hold'
    
    def _get_current_price(self, symbol: str) -> float:
        """获取当前价格"""
        data = MarketKlinesDB.get_klines(symbol, limit=1)
        if data:
            return data[0].get('close', 0)
        return 0
    
    def update_prices(self):
        """更新所有持仓的当前价格"""
        symbols = list(self.shadow_account.positions.keys())
        prices = {}
        
        for symbol in symbols:
            price = self._get_current_price(symbol)
            if price > 0:
                prices[symbol] = price
        
        self.shadow_account.update_prices(prices)
        print(f"✅ 已更新 {len(prices)} 只持仓的价格")
    
    def generate_report(self) -> str:
        """生成影子账户报告"""
        self.update_prices()
        perf = self.shadow_account.get_performance()
        actual_positions = self._load_actual_positions()
        comparison = self.shadow_account.generate_comparison_report(actual_positions)
        
        lines = []
        lines.append("## 🎭 影子账户报告")
        lines.append("")
        lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append("")
        lines.append("### 📊 影子账户业绩")
        lines.append("")
        lines.append(f"- **初始资金**: {perf['initial_capital']:,.2f}")
        lines.append(f"- **当前资金**: {perf['current_capital']:,.2f}")
        lines.append(f"- **持仓市值**: {perf['total_market_value']:,.2f}")
        lines.append(f"- **总资产**: {perf['total_assets']:,.2f}")
        lines.append(f"- **总收益率**: {perf['total_return']:.2f}%")
        lines.append(f"- **持仓数量**: {perf['position_count']}只")
        lines.append("")
        
        if self.shadow_account.positions:
            lines.append("### 📋 影子账户持仓")
            lines.append("")
            lines.append("| 标的 | 数量 | 成本价 | 现价 | 盈亏率 |")
            lines.append("|------|------|--------|------|--------|")
            
            for symbol, pos in self.shadow_account.positions.items():
                lines.append(f"| {symbol} | {pos.quantity:.2f} | {pos.avg_cost:.3f} | {pos.current_price:.3f} | {pos.pnl_pct:.2f}% |")
            
            lines.append("")
        
        if comparison['differences']:
            lines.append("### 🔍 对比分析")
            lines.append("")
            for diff in comparison['differences']:
                lines.append(f"- **{diff['symbol']}**: {diff['type']} (建议: {diff['action']})")
            lines.append("")
        
        return "\n".join(lines)
    
    def _load_actual_positions(self) -> Dict:
        """【2026-05-19 统一调用公共工具】真实持仓读取迁移到公共工具"""
        from skills.xy_inv_tools.modules.account.portfolio_config_reader import load_actual_positions
        return load_actual_positions()
    
    def close(self):
        """关闭资源"""
        self.shadow_account.close()


def main():
    """测试影子账户管理器V2"""
    print("🧪 影子账户管理器V2测试\n")
    
    manager = ShadowAccountManagerV2()
    
    # 模拟报告中的评分数据
    report_analyses = [
        {'symbol': '平安银行', 'score': 62.5, 'suggestion': '持有'},
        {'symbol': 'A500ETF南方', 'score': 57.5, 'suggestion': '持有'},
        {'symbol': '腾讯控股', 'score': 37.5, 'suggestion': '减仓'},
    ]
    
    manager.process_report_scores(report_analyses)
    
    print("\n" + "="*60)
    report = manager.generate_report()
    print(report)
    print("="*60)
    
    manager.close()
    print("\n✅ 测试完成")


if __name__ == '__main__':
    main()
