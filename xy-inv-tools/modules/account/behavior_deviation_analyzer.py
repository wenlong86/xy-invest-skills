#!/usr/bin/env python3
"""
向阳投资大脑 — 行为偏差分析器

功能：
1. 分析过早卖出（影子账户持有但实际账户已卖出）
2. 分析错过买入（影子账户买入但实际账户未买入）
3. 分析持有差异（影子账户卖出但实际账户仍持有）
4. 生成行为偏差报告
"""

import os
import sys
from datetime import datetime
from typing import Dict, List

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_tools.modules.account.shadow_account import ShadowAccount
from skills.xy_inv_tools.modules.core.db_helper import MarketKlinesDB


class BehaviorDeviationAnalyzer:
    """行为偏差分析器"""
    
    def __init__(self, db_path: str = None):
        """
        初始化行为偏差分析器
        
        Args:
            db_path: SQLite数据库路径
        """
        self.shadow_account = ShadowAccount(db_path)
        self.db_path = db_path or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data', 'investment_brain.db')
    
    def analyze(self) -> Dict:
        """
        分析行为偏差
        
        Returns:
            {
                'premature_sells': List,  # 过早卖出
                'missed_buys': List,      # 错过买入
                'holding_diffs': List,    # 持有差异
                'performance_gap': Dict   # 业绩差距
            }
        """
        # 获取影子账户持仓
        shadow_positions = set(self.shadow_account.positions.keys())
        
        # 获取实际持仓
        actual_positions = self._load_actual_positions()
        actual_symbols = set(actual_positions.keys())
        
        # 分析过早卖出（影子账户持有，实际账户已卖出）
        premature_sells = []
        for symbol in shadow_positions - actual_symbols:
            pos = self.shadow_account.positions.get(symbol)
            if pos:
                # 计算如果继续持有的收益
                current_price = self._get_current_price(symbol)
                potential_pnl = (current_price - pos.avg_cost) * pos.quantity
                potential_pnl_pct = ((current_price / pos.avg_cost) - 1) * 100
                
                premature_sells.append({
                    'symbol': symbol,
                    'sell_reason': '实际账户已卖出',
                    'potential_pnl': potential_pnl,
                    'potential_pnl_pct': potential_pnl_pct
                })
        
        # 分析错过买入（影子账户买入，实际账户未买入）
        missed_buys = []
        for symbol in shadow_positions - actual_symbols:
            pos = self.shadow_account.positions.get(symbol)
            if pos:
                missed_buys.append({
                    'symbol': symbol,
                    'buy_reason': f'影子账户在{pos.avg_cost:.3f}买入',
                    'current_pnl': pos.pnl,
                    'current_pnl_pct': pos.pnl_pct
                })
        
        # 分析持有差异（影子账户卖出，实际账户仍持有）
        holding_diffs = []
        for symbol in actual_symbols - shadow_positions:
            # 检查影子账户是否曾经持有并卖出
            transactions = self._get_sell_transactions(symbol)
            
            if transactions:
                # 计算如果继续持有的损失
                current_price = self._get_current_price(symbol)
                avg_sell_price = sum([t['price'] for t in transactions]) / len(transactions)
                avoided_loss = (avg_sell_price - current_price) / avg_sell_price * 100
                
                holding_diffs.append({
                    'symbol': symbol,
                    'hold_reason': '影子账户已卖出，实际账户仍持有',
                    'avg_sell_price': avg_sell_price,
                    'current_price': current_price,
                    'avoided_loss_pct': avoided_loss
                })
        
        # 计算业绩差距
        performance_gap = self._calculate_performance_gap(shadow_positions, actual_positions)
        
        return {
            'premature_sells': premature_sells,
            'missed_buys': missed_buys,
            'holding_diffs': holding_diffs,
            'performance_gap': performance_gap
        }
    
    def _load_actual_positions(self) -> Dict:
        """【2026-05-19 统一调用公共工具】真实持仓读取迁移到公共工具"""
        from skills.xy_inv_tools.modules.account.portfolio_config_reader import load_actual_positions
        return load_actual_positions()
    
    def _get_current_price(self, symbol: str) -> float:
        """获取当前价格"""
        data = MarketKlinesDB.get_klines(symbol, limit=1)
        if data:
            return data[0].get('close', 0)
        return 0
    
    def _get_sell_transactions(self, symbol: str) -> List:
        """获取卖出交易记录"""
        import sqlite3
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM shadow_transactions 
                WHERE symbol = ? AND action = 'sell'
                ORDER BY timestamp DESC
            """, (symbol,))
            
            rows = cursor.fetchall()
            conn.close()
            
            transactions = []
            for row in rows:
                transactions.append({
                    'symbol': row[1],
                    'signal': row[2],
                    'price': row[3],
                    'quantity': row[4],
                    'timestamp': row[5]
                })
            
            return transactions
        except Exception as e:
            print(f"❌ 获取卖出记录失败: {e}")
            return []
    
    def _calculate_performance_gap(self, shadow_positions: set, actual_positions: set) -> Dict:
        """计算业绩差距"""
        shadow_perf = self.shadow_account.get_performance()
        
        # 计算实际账户业绩（简化版，仅计算持仓市值）
        actual_market_value = 0
        for symbol in actual_positions:
            price = self._get_current_price(symbol)
            actual_market_value += price * 100  # 假设每只持仓100股
        
        return {
            'shadow_return': shadow_perf['total_return'],
            'shadow_positions': len(shadow_positions),
            'actual_positions': len(actual_positions),
            'position_diff': len(shadow_positions) - len(actual_positions)
        }
    
    def generate_report(self) -> str:
        """
        生成行为偏差报告
        
        Returns:
            报告文本
        """
        analysis = self.analyze()
        
        lines = []
        lines.append("## 🔍 行为偏差分析报告")
        lines.append("")
        lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append("")
        
        # 过早卖出
        if analysis['premature_sells']:
            lines.append("### 📉 过早卖出分析")
            lines.append("")
            lines.append("以下标的影子账户持有，但实际账户已卖出：")
            lines.append("")
            
            for item in analysis['premature_sells']:
                lines.append(f"- **{item['symbol']}**: 如果继续持有，潜在收益 {item['potential_pnl_pct']:.2f}%")
            
            lines.append("")
        
        # 错过买入
        if analysis['missed_buys']:
            lines.append("### 📈 错过买入分析")
            lines.append("")
            lines.append("以下标的影子账户买入，但实际账户未买入：")
            lines.append("")
            
            for item in analysis['missed_buys']:
                lines.append(f"- **{item['symbol']}**: {item['buy_reason']}，当前收益 {item['current_pnl_pct']:.2f}%")
            
            lines.append("")
        
        # 持有差异
        if analysis['holding_diffs']:
            lines.append("### ⚖️ 持有差异分析")
            lines.append("")
            lines.append("以下标的影子账户已卖出，但实际账户仍持有：")
            lines.append("")
            
            for item in analysis['holding_diffs']:
                if item['avoided_loss_pct'] > 0:
                    lines.append(f"- **{item['symbol']}**: 影子账户在{item['avg_sell_price']:.3f}卖出，避免损失 {item['avoided_loss_pct']:.2f}%")
                else:
                    lines.append(f"- **{item['symbol']}**: 影子账户在{item['avg_sell_price']:.3f}卖出，错失收益 {abs(item['avoided_loss_pct']):.2f}%")
            
            lines.append("")
        
        # 业绩差距
        perf = analysis['performance_gap']
        lines.append("### 📊 业绩对比")
        lines.append("")
        lines.append(f"- **影子账户收益率**: {perf['shadow_return']:.2f}%")
        lines.append(f"- **影子账户持仓数**: {perf['shadow_positions']}只")
        lines.append(f"- **实际账户持仓数**: {perf['actual_positions']}只")
        lines.append(f"- **持仓差异**: {perf['position_diff']}只")
        lines.append("")
        
        return "\n".join(lines)
    
    def close(self):
        """关闭资源"""
        self.shadow_account.close()


def main():
    """测试行为偏差分析器"""
    print("🧪 行为偏差分析器测试\n")
    
    analyzer = BehaviorDeviationAnalyzer()
    
    report = analyzer.generate_report()
    
    print(report)
    
    analyzer.close()


if __name__ == '__main__':
    main()
