#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试动态权重计算逻辑
"""
import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))

# 添加项目路径
import sys
sys.path.insert(0, SKILL_DIR)

from skills.xy_inv_report.modules.report.report_engine import calculate_dynamic_weights

def test_dynamic_weights():
    """测试动态权重计算"""
    print("=" * 80)
    print("📊 动态权重计算测试")
    print("=" * 80)
    print()
    
    # 读取配置文件
    config_path = os.path.join(SKILL_DIR, "config", "unified_config.json")
    
    if not os.path.exists(config_path):
        print(f"❌ 配置文件不存在: {config_path}")
        return
    
    with open(config_path, 'r', encoding='utf-8') as f:
        unified_config = json.load(f)
    
    portfolio_list = unified_config.get("portfolio", {}).get("portfolio", [])
    
    if not portfolio_list:
        print("❌ 没有找到持仓配置")
        return
    
    # 打印原始配置
    print("📋 原始持仓配置（当时权重）:")
    print("-" * 80)
    original_total = 0
    for category in portfolio_list:
        print(f"\n{category.get('category', '未知')}:")
        for holding in category.get("holdings", []):
            symbol = holding.get("symbol", "")
            allocation = holding.get("allocation", 0)
            current_price = holding.get("current_price", 0)
            cost_price = holding.get("cost_price", 0)
            pnl_pct = holding.get("pnl_pct", 0)
            original_total += allocation
            print(f"  {symbol:15} | 当时权重: {allocation:5.2f}% | 成本: {cost_price:8.3f} | 当前: {current_price:8.3f} | 涨跌幅: {pnl_pct:+.2f}%")
    print(f"\n  原始总权重: {original_total:.2f}%")
    print()
    
    # 计算动态权重
    print("🔄 计算动态权重...")
    dynamic_weights = calculate_dynamic_weights(portfolio_list)
    print()
    
    # 打印动态权重结果
    print("📈 动态权重结果（考虑价格变动后）:")
    print("-" * 80)
    dynamic_total = 0
    for symbol, weight in sorted(dynamic_weights.items(), key=lambda x: -x[1]):
        dynamic_total += weight
        print(f"  {symbol:15} | 动态权重: {weight:6.3f}%")
    print(f"\n  动态总权重: {dynamic_total:.2f}%")
    print()
    
    # 对比变化
    print("📊 权重变化对比:")
    print("-" * 80)
    print(f"  {'股票':15} | {'当时权重':8} | {'动态权重':8} | {'变化':8} | {'涨跌幅':8}")
    print("-" * 80)
    
    # 获取原始权重字典
    original_allocation = {}
    for category in portfolio_list:
        for holding in category.get("holdings", []):
            symbol = holding.get("symbol", "")
            allocation = holding.get("allocation", 0)
            pnl_pct = holding.get("pnl_pct", 0)
            original_allocation[symbol] = (allocation, pnl_pct)
    
    for symbol, (original_alloc, pnl_pct) in sorted(original_allocation.items()):
        dynamic_weight = dynamic_weights.get(symbol, 0)
        change = dynamic_weight - original_alloc
        print(f"  {symbol:15} | {original_alloc:8.2f}% | {dynamic_weight:8.2f}% | {change:+.2f}% | {pnl_pct:+8.2f}%")
    
    print()
    print("✅ 动态权重计算测试完成!")
    print("=" * 80)

if __name__ == "__main__":
    test_dynamic_weights()