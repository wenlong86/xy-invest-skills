#!/usr/bin/env python3
"""
向阳投资大脑 — 影子账户报告生成器

文件名与职责完全匹配：仅做影子账户（模拟盘）数据库相关功能
- 数据库路径：data/investment_brain.db
- 数据库表：shadow_positions

【2026-05-19 小树规范拆分】
真实持仓配置读取职责，已拆分到独立公共工具文件：
✅ 新文件：modules/account/portfolio_config_reader.py
✅ 只负责读真实配置config/shared/unified_config.json
✅ 文件名=功能=职责，一看就懂无歧义

真实持仓读取统一写法：
from skills.xy_inv_tools.modules.account.portfolio_config_reader import load_actual_positions, get_total_allocation_pct, get_portfolio_config
"""

import os
import sys
import sqlite3
from datetime import datetime
from typing import Dict, List

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class ShadowAccountReporter:
    """影子账户报告生成器 - 仅负责从SQLite数据库读取影子账户（模拟盘）数据
    
    真实持仓读取已经拆分出去，用独立的公共工具文件：
    portfolio_config_reader.load_actual_positions() 读公共配置
    """
    
    def __init__(self, db_path: str = None):
        """
        初始化影子账户报告生成器
        
        Args:
            db_path: SQLite数据库路径
        """
        self.db_path = db_path or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data', 'investment_brain.db')
        self.name_mapping = self.load_name_mapping()
    
    def load_name_mapping(self) -> Dict:
        """
        加载股票名称映射表
        
        Returns:
            名称映射字典
        """
        mapping_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data', 'symbol_name_mapping.json')
        
        try:
            import json
            with open(mapping_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️  无法加载名称映射表: {e}")
            return {}
    
    def get_display_name(self, symbol: str) -> str:
        """
        获取股票的显示名称（中文名 + 代码）
        
        Args:
            symbol: 股票代码
            
        Returns:
            显示名称
        """
        # 从映射表查找
        if symbol in self.name_mapping:
            return self.name_mapping[symbol]
        
        # 如果映射表中没有，直接返回原代码
        return symbol
    
    def get_positions(self) -> List[Dict]:
        """
        从数据库读取影子账户持仓
        
        Returns:
            持仓列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT symbol, quantity, avg_cost
                FROM shadow_positions
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            positions = []
            for row in rows:
                positions.append({
                    'symbol': row[0],
                    'quantity': row[1],
                    'avg_cost': row[2],
                    'current_price': row[2],  # 使用成本价作为当前价格
                    'pnl': 0,
                    'pnl_pct': 0
                })
            
            return positions
        
        except Exception as e:
            print(f"❌ 读取影子账户持仓失败: {e}")
            return []
    
    def get_performance(self) -> Dict:
        """
        计算影子账户业绩
        
        Returns:
            业绩数据
        """
        positions = self.get_positions()
        
        # 初始资金（固定值）
        initial_capital = 100000.0
        
        # 计算持仓市值
        total_market_value = sum([pos['quantity'] * pos['current_price'] for pos in positions])
        
        # 当前资金（假设为初始资金减去持仓成本）
        total_cost = sum([pos['quantity'] * pos['avg_cost'] for pos in positions])
        current_capital = initial_capital - total_cost
        
        # 总资产
        total_assets = current_capital + total_market_value
        
        # 总收益率
        total_return = ((total_assets / initial_capital) - 1) * 100
        
        return {
            'initial_capital': initial_capital,
            'current_capital': current_capital,
            'total_market_value': total_market_value,
            'total_assets': total_assets,
            'total_return': total_return,
            'position_count': len(positions)
        }
    
    def load_actual_positions(self) -> Dict:
        """【兼容方法100%兼容旧调用公共工具：统一真实持仓读取

        新代码推荐直接用：from modules.account.portfolio_config_reader公共工具
        统一真实持仓公共工具，文件名与职责匹配
        """
        try:
            from modules.account.portfolio_config_reader import load_actual_positions as _load_local
            return _load_local()
        except (ImportError, ModuleNotFoundError):
            # 兼容旧调用点：scripts/shadow_account_report.py 用 skills.xy_inv_tools 导入
            from skills.xy_inv_tools.modules.account.portfolio_config_reader import load_actual_positions as _load_public
            return _load_public()
    
    def generate_comparison_report(self) -> Dict:
        """
        生成对比报告
        
        Returns:
            对比数据
        """
        shadow_positions = self.get_positions()
        actual_positions = self.load_actual_positions()
        
        shadow_symbols = set([pos['symbol'] for pos in shadow_positions])
        actual_symbols = set(actual_positions.keys())
        
        # 影子账户独有
        only_in_shadow = shadow_symbols - actual_symbols
        
        # 实际账户独有
        only_in_actual = actual_symbols - shadow_symbols
        
        # 共同持有
        common = shadow_symbols & actual_symbols
        
        # 生成差异列表
        differences = []
        
        for symbol in only_in_shadow:
            pos_data = next((pos for pos in shadow_positions if pos['symbol'] == symbol), None)
            if pos_data:
                differences.append({
                    'symbol': symbol,
                    'type': '影子账户独有',
                    'action': '考虑买入',
                    'pnl_pct': pos_data['pnl_pct']
                })
        
        for symbol in only_in_actual:
            differences.append({
                'symbol': symbol,
                'type': '实际账户独有',
                'action': '未收到买入信号',
                'pnl_pct': 0.0
            })
        
        return {
            'differences': differences,
            'only_in_shadow': list(only_in_shadow),
            'only_in_actual': list(only_in_actual),
            'common': list(common)
        }
    
    def generate_report(self) -> str:
        """
        生成影子账户报告
        
        Returns:
            报告文本
        """
        perf = self.get_performance()
        positions = self.get_positions()
        comparison = self.generate_comparison_report()
        
        lines = []
        lines.append("## 🎭 影子账户报告")
        lines.append("")
        lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append("")
        
        # 业绩概览
        lines.append("### 📊 影子账户业绩")
        lines.append("")
        lines.append(f"- **初始资金**: {perf['initial_capital']:,.2f}")
        lines.append(f"- **当前资金**: {perf['current_capital']:,.2f}")
        lines.append(f"- **持仓市值**: {perf['total_market_value']:,.2f}")
        lines.append(f"- **总资产**: {perf['total_assets']:,.2f}")
        lines.append(f"- **总收益率**: {perf['total_return']:.2f}%")
        lines.append(f"- **持仓数量**: {perf['position_count']}只")
        lines.append("")
        
        # 持仓明细
        if positions:
            lines.append("### 📋 影子账户持仓")
            lines.append("")
            lines.append("| 标的 | 仓位 | 成本价 | 现价 | 盈亏率 | 数量 |")
            lines.append("|------|------|--------|------|--------|------|")
            
            # 加载实际持仓数据（获取仓位信息）
            actual_positions = self.load_actual_positions()
            
            for pos in positions:
                # 使用映射表获取完整名称
                display_name = self.get_display_name(pos['symbol'])
                
                # 获取仓位（从配置文件中读取，已经乘以65%转换为占总资金的比例）
                allocation = actual_positions.get(pos['symbol'], {}).get('allocation', 0)
                
                lines.append(f"| {display_name} | {allocation:.2f}% | {pos['avg_cost']:.3f} | {pos['current_price']:.3f} | {pos['pnl_pct']:.2f}% | {pos['quantity']:.2f} |")
            
            lines.append("")
        
        # 对比分析
        lines.append("### 🔍 对比分析")
        lines.append("")
        
        if comparison['differences']:
            for diff in comparison['differences']:
                # 使用映射表获取完整名称
                display_name = self.get_display_name(diff['symbol'])
                lines.append(f"- **{display_name}**: {diff['type']} (建议: {diff['action']})")
            
            lines.append("")
        
        return "\n".join(lines)


def load_actual_positions() -> Dict:
    """
    【2026-05-19 兼容层】原来的模块级函数，代理到新文件portfolio_config_reader
    所有旧调用点、旧引用点100%完全兼容无需改动！
    推荐新写法：from skills.xy_inv_tools.modules.account.portfolio_config_reader import load_actual_positions
    """
    try:
        from skills.xy_inv_tools.modules.account.portfolio_config_reader import load_actual_positions as proxy_func
        return proxy_func()
    except Exception:
        return {}


def get_total_allocation_pct() -> int:
    """
    【兼容层】原来的模块级函数，代理到新文件portfolio_config_reader
    """
    try:
        from skills.xy_inv_tools.modules.account.portfolio_config_reader import get_total_allocation_pct as proxy_func
        return proxy_func()
    except Exception:
        return 100


def main():
    """测试影子账户报告生成器"""
    print("🧪 影子账户报告生成器测试\n")
    
    reporter = ShadowAccountReporter()
    
    report = reporter.generate_report()
    
    print(report)


if __name__ == '__main__':
    main()
