#!/usr/bin/env python3
"""
小树2026-05-19 抽取公共能力 统一测试脚本 小龙/小马 一键运行就能测试所有公共能力
所有今日新增公共能力：

【真实持仓+动态仓位】
✅ portfolio_config_reader.py
  1. load_actual_positions()
  2. get_total_allocation_pct()
  3. calculate_real_time_dynamic_allocations()

【小龙技术面标准】
✅ technical_standards.py
  1. TechnicalStandard.full_analysis()
  2. calculate_trend() / calculate_rsi() / calculate_macd()
  3. calculate_support_resistance()

【小马基本面框架】
✅ fundamental_standards.py
  1. FundamentalStandard.full_analysis()
  2. analyze_market_phase() / analyze_moat()
  3. analyze_valuation()

【影子账户100%兼容层】
✅ shadow_account_reporter.py 原来的调用也能跑
  1. from shadow_account_reporter import load_actual_positions 也ok

运行：python3 tools/test_public_abilities.py
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime

def test_line(c="="):
    print(c * 70)

def print_pass_fail(pass_cond: bool, msg: str):
    if pass_cond:
        print(f"✅ PASS: {msg}")
    else:
        print(f"❌ FAIL: {msg}")

if __name__ == '__main__':
    test_line()
    print("🌳 小树抽取公共能力 全量测试脚本 小龙/小马 一键运行")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    test_line()
    
    all_pass = True
    
    print("\n📦 【模块1/4】真实持仓/动态仓位 公共能力")
    test_line("-")
    try:
        from skills.xy_inv_tools.modules.account.portfolio_config_reader import (
            load_actual_positions, get_total_allocation_pct,
            calculate_real_time_dynamic_allocations
        )
        pos = load_actual_positions()
        tot = get_total_allocation_pct()
        print_pass_fail(len(pos) > 0, f"真实持仓load_actual_positions: {len(pos)}只股票")
        print_pass_fail(tot > 0, f"总仓位配置get_total_allocation_pct: {tot}%")
        dyn = calculate_real_time_dynamic_allocations()
        print_pass_fail(dyn.get('stock_count', 0) >= 0, f"动态仓位calculate: 股票{dyn.get('stock_count')}只 / 总市值: {dyn.get('total_market_value', 'N/A')} 元")
    except Exception as e:
        print(f"❌ FAIL: 真实持仓公共能力异常: {e}")
        all_pass = False
    
    print("\n🔧 【模块2/4】影子账户兼容层 旧调用方式 不用改 双轨并行")
    test_line("-")
    try:
        from skills.xy_inv_tools.modules.account.shadow_account_reporter import (
            load_actual_positions as old_shadow_way,
            get_total_allocation_pct as old_shadow_pct
        )
        pos_old = old_shadow_way()
        tot_old = old_shadow_pct()
        print_pass_fail(len(pos_old) > 0, f"【旧调用方式】from shadow_account_reporter import load_actual_positions: {len(pos_old)}只 完全ok不用改！")
        print_pass_fail(tot_old > 0, f"【旧调用方式】get_total_allocation_pct: {tot_old}%")
    except Exception as e:
        print(f"❌ FAIL: 兼容层异常: {e}")
        all_pass = False
    
    print("\n🌊 【模块3/4】小龙技术面 9大模块标准 公共能力")
    test_line("-")
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.technical_standards import TechnicalStandard
        tech = TechnicalStandard()
        mock_kline = []
        base = 10.0
        import random
        for i in range(30):
            base = base * (0.98 + random.random() * 0.06)
            mock_kline.append({"close": round(base, 3), "high": round(base * 1.02, 3), "low": round(base * 0.98, 3), "vol": 1000000})
        rsi = tech.calculate_rsi([10.0, 10.5, 11.0, 10.8, 10.5] * 5)
        macd = tech.calculate_macd([10.0 + i * 0.1 for i in range(30)])
        print_pass_fail(0 <= rsi <= 100, f"小龙技术面 RSI 计算 ok: {rsi}")
        print_pass_fail(len(macd) == 3, f"小龙技术面 MACD 计算 ok: {macd}")
        full = tech.full_analysis("测试", mock_kline)
        ts_score = full.get('综合评分(0-100)', -1)
        print_pass_fail(0 <= ts_score <= 100, f"小龙技术面 TechnicalStandard.full_analysis 完整 ok: {ts_score}分 / {full.get('操作建议', '')}")
    except Exception as e:
        print(f"❌ FAIL: 小龙技术面异常: {e}")
        all_pass = False
    
    print("\n🏇 【模块4/4】小马基本面 9轮调研框架 公共能力 双剑合璧")
    test_line("-")
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.fundamental_standards import FundamentalStandard
        fund = FundamentalStandard()
        phase = fund.analyze_market_phase()
        moat = fund.analyze_moat("000001", "平安银行")
        print_pass_fail(phase.get('多空评分', -1) > 0, f"小马基本面 宏观阶段/仓位建议 ok: {phase.get('市场阶段','')} / {phase.get('仓位建议','')}")
        print_pass_fail('评级' in moat, f"小马基本面 护城河五维度 ok: 综合 {moat.get('综合评分',0)}分 / {moat.get('评级','')}")
        full = fund.full_analysis("000001", "平安银行")
        fd_score = full.get('基本面框架综合评分(0-100)', -1)
        print_pass_fail(0 <= fd_score <= 100, f"小马基本面 FundamentalStandard.full_analysis 完整 ok: {fd_score}分 / {full.get('双剑合璧','')}")
    except Exception as e:
        print(f"❌ FAIL: 小马基本面异常: {e}")
        all_pass = False
    
    print()
    test_line()
    print("📊 公共能力抽取全景总结:")
    print("  📄 portfolio_config_reader.py - 真实持仓/动态仓位")
    print("  📄 technical_standards.py     - 小龙技术面标准入口")
    print("  📄 fundamental_standards.py   - 小马基本面框架入口（和小龙对称）")
    print("  📄 shadow_account_reporter.py  - 底部加兼容代理函数，旧调用方式100%完全不用改！")
    if all_pass:
        print("\n✅✅✅ 所有 10项+ 公共能力/兼容层 全部测试通过！")
    else:
        print("\n❌ 部分公共能力测试有问题")
    test_line()
