#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
持仓历史数据分析工具
用于查询和分析历史持仓数据
"""
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List
from collections import defaultdict

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)

from skills.xy_inv_market_data.modules.data.portfolio_history import PortfolioHistoryDB, HoldingSnapshot


def analyze_weight_trend(db: PortfolioHistoryDB, symbol: str, days: int = 30):
    """
    分析某个持仓的权重变化趋势
    
    Args:
        db: 数据库对象
        symbol: 股票/ETF名称
        days: 分析天数
    """
    print(f"\n📈 {symbol} - 权重变化趋势（近{days}天）")
    print("=" * 80)
    
    history = db.get_holding_history(symbol)
    if not history:
        print(f"❌ 没有找到 {symbol} 的历史数据")
        return
    
    # 过滤最近N天的数据
    cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    recent_history = [h for h in history if h.date >= cutoff_date]
    
    if not recent_history:
        print(f"⚠️ 近{days}天没有数据")
        return
    
    print(f"\n{'日期':12} | {'动态权重':8} | {'原始权重':8} | {'价格':10} | {'涨跌幅':8}")
    print("-" * 80)
    
    for h in reversed(recent_history):
        pnl_color = "✅" if h.pnl_pct >= 0 else "❌"
        print(f"{h.date:12} | {h.dynamic_allocation:8.2f}% | {h.allocation:8.2f}% | {h.current_price:10.3f} | {pnl_color} {h.pnl_pct:+7.2f}%")
    
    # 计算变化
    first = recent_history[-1]
    last = recent_history[0]
    
    weight_change = last.dynamic_allocation - first.dynamic_allocation
    price_change = ((last.current_price / first.current_price) - 1) * 100
    
    print("\n" + "-" * 80)
    print(f"变化总结:")
    print(f"  权重变化: {weight_change:+.2f}% ({first.dynamic_allocation:.2f}% -> {last.dynamic_allocation:.2f}%)")
    print(f"  价格变化: {price_change:+.2f}% ({first.current_price:.3f} -> {last.current_price:.3f})")
    print(f"  数据点: {len(recent_history)} 天")


def compare_two_dates(db: PortfolioHistoryDB, date1: str, date2: str):
    """对比两个日期的持仓情况"""
    print(f"\n📊 持仓对比 - {date1} vs {date2}")
    print("=" * 80)
    
    portfolio1, holdings1 = db.get_snapshot(date1)
    portfolio2, holdings2 = db.get_snapshot(date2)
    
    if not portfolio1 or not portfolio2:
        print("❌ 数据不完整")
        return
    
    print(f"\n整体对比:")
    print(f"  {date1}: 仓位 {portfolio1.total_allocation:.1f}% | 现金 {portfolio1.cash_ratio:.1f}% | 总盈亏 {portfolio1.total_pnl:+.2f}%")
    print(f"  {date2}: 仓位 {portfolio2.total_allocation:.1f}% | 现金 {portfolio2.cash_ratio:.1f}% | 总盈亏 {portfolio2.total_pnl:+.2f}%")
    
    # 对比单个持仓
    holdings1_dict = {h.symbol: h for h in holdings1}
    holdings2_dict = {h.symbol: h for h in holdings2}
    
    all_symbols = set(list(holdings1_dict.keys()) + list(holdings2_dict.keys()))
    
    print(f"\n持仓变化:")
    print(f"{'股票':15} | {'权重变化':10} | {'价格变化':10} | {'状态':10}")
    print("-" * 80)
    
    for symbol in sorted(all_symbols):
        in1 = symbol in holdings1_dict
        in2 = symbol in holdings2_dict
        
        if in1 and in2:
            h1 = holdings1_dict[symbol]
            h2 = holdings2_dict[symbol]
            weight_change = h2.dynamic_allocation - h1.dynamic_allocation
            price_change = ((h2.current_price / h1.current_price) - 1) * 100
            
            status = "不变"
            if abs(weight_change) > 0.5:
                status = "加仓" if weight_change > 0 else "减仓"
            
            print(f"{symbol:15} | {weight_change:+10.2f}% | {price_change:+10.2f}% | {status:10}")
        elif in1:
            print(f"{symbol:15} | {'已清仓':10} | {'N/A':10} | {'已清仓':10}")
        else:
            h2 = holdings2_dict[symbol]
            print(f"{symbol:15} | {'新增':10} | {h2.pnl_pct:+10.2f}% | {'新建仓':10}")


def analyze_category_distribution(db: PortfolioHistoryDB, date: str):
    """分析某个日期的持仓类别分布"""
    print(f"\n📂 持仓类别分布 - {date}")
    print("=" * 80)
    
    portfolio, holdings = db.get_snapshot(date)
    if not portfolio:
        print("❌ 没有数据")
        return
    
    categories = defaultdict(float)
    for h in holdings:
        categories[h.category] += h.dynamic_allocation
    
    print(f"\n{'类别':10} | {'权重':8} | {'持仓数':6}")
    print("-" * 80)
    
    for category, weight in sorted(categories.items(), key=lambda x: -x[1]):
        count = sum(1 for h in holdings if h.category == category)
        print(f"{category:10} | {weight:8.2f}% | {count:6}")
    
    total_weight = sum(categories.values())
    print(f"\n  总权重: {total_weight:.2f}%")


def main():
    """主函数"""
    print("=" * 80)
    print("🔍 持仓历史数据分析工具")
    print("=" * 80)
    
    db = PortfolioHistoryDB()
    
    dates = db.get_available_dates()
    if not dates:
        print("\n❌ 没有历史数据")
        print("💡 先运行日报生成器来保存数据")
        return
    
    print(f"\n📋 可用日期: {', '.join(dates)}")
    
    # 显示最新数据
    if dates:
        print(f"\n📅 最新数据: {dates[0]}")
        db.print_snapshot(dates[0])
    
    # 示例分析
    if len(dates) >= 1:
        # 类别分布分析
        analyze_category_distribution(db, dates[0])
        
        # 某个持仓的趋势分析（取第一个持仓）
        _, holdings = db.get_snapshot(dates[0])
        if holdings:
            symbol = holdings[0].symbol
            analyze_weight_trend(db, symbol, days=30)
    
    # 如果有两天以上数据，做对比
    if len(dates) >= 2:
        compare_two_dates(db, dates[-1], dates[0])
    
    print("\n" + "=" * 80)
    print("✅ 分析完成")
    print("=" * 80)


if __name__ == "__main__":
    main()