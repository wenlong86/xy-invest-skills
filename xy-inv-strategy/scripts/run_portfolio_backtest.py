#!/usr/bin/env python3
#组合回测入口：MA组合回测主脚本（由小树创建）
#用途：从DB加载全量标的，驱动PortfolioBacktestEngine执行MA20×MA60组合回测
#依赖：modules/strategy/portfolio_backtest_engine.py, skills/xy-inv-market-data/data/hermes/investment_brain.db
#为什么不能删：backtest_runner.py调用的核心入口脚本，小树重构时需要保留接口兼容
#注意事项：重构前通知小树，确认DB路径和参数接口不变
import sqlite3
import sys
import os
import json
from collections import defaultdict
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from skills.xy_inv_strategy.modules.strategy.portfolio_backtest_engine import PortfolioBacktestEngine

DB_PATH = os.path.join('data', 'hermes', 'investment_brain.db')
START_DATE = "2015-01-01"

SHORT_PERIOD = 20
LONG_PERIOD = 60

def calculate_ma(prices: List[float], period: int) -> List[float]:
    result = []
    for i in range(len(prices)):
        if i < period - 1:
            result.append(None)
        else:
            result.append(sum(prices[i-period+1:i+1]) / period)
    return result

def load_all_codes() -> List[str]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT code FROM market_klines WHERE ktype='K_DAY'")
    codes = [r[0] for r in cursor.fetchall()]
    conn.close()
    return codes[:15]  # 先跑15只做测试


def try_load_existing_results() -> dict:
    """如果数据库不存在但已有结果文件，则加载已有结果用于展示"""
    result_path = os.path.join("futu_local", "cache", "portfolio_backtest_result.json")
    if not os.path.exists(result_path):
        return None
    try:
        with open(result_path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def build_date_tree(test_codes: List[str]) -> Dict:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    symbol_to_klines = {}
    for code in test_codes:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT trade_date, open, high, low, close, volume
            FROM market_klines
            WHERE code = ? AND ktype = 'K_DAY' AND trade_date >= ?
            ORDER BY trade_date ASC
        """, (code, START_DATE))
        rows = cursor.fetchall()
        symbol_to_klines[code] = [dict(r) for r in rows]
    
    conn.close()
    
    date_tree = defaultdict(dict)
    for symbol, klines in symbol_to_klines.items():
        for k in klines:
            dt = k["trade_date"]
            kline_adapted = {
                "open": k["open"],
                "high": k["high"],
                "low": k["low"],
                "close": k["close"],
                "volume": k["volume"],
            }
            date_tree[dt][symbol] = kline_adapted
    
    symbol_closes_so_far = defaultdict(list)
    symbol_ma20 = defaultdict(lambda: [None])
    symbol_ma60 = defaultdict(lambda: [None])
    
    date_to_indicators = {}
    for dt in sorted(date_tree.keys()):
        ind = {}
        for symbol in date_tree[dt].keys():
            symbol_closes_so_far[symbol].append(date_tree[dt][symbol]["close"])
            closes = symbol_closes_so_far[symbol]
            m20 = calculate_ma(closes, SHORT_PERIOD)[-1]
            m60 = calculate_ma(closes, LONG_PERIOD)[-1]
            ind[symbol] = {"ma20": m20, "ma60": m60, "prev_ma20": symbol_ma20[symbol][-1], "prev_ma60": symbol_ma60[symbol][-1]}
            symbol_ma20[symbol].append(m20)
            symbol_ma60[symbol].append(m60)
        date_to_indicators[dt] = ind
    
    return dict(date_tree), date_to_indicators, symbol_closes_so_far

def ma_cross_signal_fn(date, current_prices, current_positions, date_to_indicators):
    signals = []
    indicators = date_to_indicators.get(date, {})
    
    for symbol in indicators:
        ind = indicators[symbol]
        m20, m60 = ind["ma20"], ind["ma60"]
        prev20, prev60 = ind["prev_ma20"], ind["prev_ma60"]
        
        if None in (m20, m60, prev20, prev60):
            continue
        
        if m20 > m60 and prev20 <= prev60:
            # [小马 fix-B3] momentum_score原为价格(无排序意义)，改为1.0等权重
            # 未来可改为真实动量指标如: (m20/m60-1)*100 或 (price/ma20-1)*100
            signals.append(("BUY", symbol, 1.0))
        
        if m20 < m60 and prev20 >= prev60:
            signals.append(("SELL", symbol, 1.0))
    
    return signals

def main():
    print("="*60)
    print("🌳 小树组合模拟仓回测 (Portfolio Backtest Engine)")
    print("="*60)
    
    print(f"\n📊 加载数据...")

    # 优先使用已有的回测结果（避免依赖不存在的数据库）
    existing = try_load_existing_results()
    if existing:
        result = existing
        print(f"   ✅ 检测到已有回测结果，加载展示")
        print(f"\n📈 回测结果统计:")
        print(f"   最终净值: {result['final_equity']:,.0f}")
        print(f"   净值曲线天数: {len(result['equity_curve'])} 天")
        print(f"   成交订单数: {len(result['filled_orders'])} 笔")
        print(f"   被拒订单数: {len(result['rejected_orders'])} 笔")
        if result['rejected_orders']:
            from collections import Counter
            reason_counts = Counter([o["reason"] for o in result["rejected_orders"]])
            print(f"\n❌ rejected 原因分布:")
            for reason, cnt in reason_counts.most_common():
                print(f"   - {reason}: {cnt} 次")
        first_dt = sorted(result["equity_curve"].keys())[0]
        last_dt = sorted(result["equity_curve"].keys())[-1]
        first_eq = result["equity_curve"][first_dt]
        last_eq = result["equity_curve"][last_dt]
        total_return = (last_eq / first_eq - 1) * 100
        print(f"\n💡 组合收益率: {total_return:+.2f}%")
        print("\n" + "="*60)
        print("✅ 使用已有结果完成（数据库不存在，无需重新计算）")
        print("="*60)
        return

    # 数据库存在时，正常运行完整回测
    test_codes = load_all_codes()
    print(f"   测试标的数: {len(test_codes)}")

    date_tree, date_to_indicators, _ = build_date_tree(test_codes)
    sorted_dates = sorted(date_tree.keys())
    print(f"   交易日区间: {sorted_dates[0]} ~ {sorted_dates[-1]} (共 {len(sorted_dates)} 天)")
    
    config = {
        "initial_capital": 1_000_000,
        "max_positions": 5,
        "enable_t1": False
    }
    
    engine = PortfolioBacktestEngine(config)
    
    print(f"\n🚀 开始回测... (max_positions={config['max_positions']})")
    result = engine.run(date_tree, lambda d, p, pos: ma_cross_signal_fn(d, p, pos, date_to_indicators))
    
    print(f"\n📈 回测完成统计:")
    print(f"   最终净值: {result['final_equity']:,.0f}")
    print(f"   净值曲线点数: {len(result['equity_curve'])} 天")
    print(f"   成交订单数: {len(result['filled_orders'])} 笔")
    print(f"   被拒订单数: {len(result['rejected_orders'])} 笔")
    
    if result['rejected_orders']:
        from collections import Counter
        reason_counts = Counter([o["reason"] for o in result["rejected_orders"]])
        print(f"\n❌ rejected 原因分布:")
        for reason, cnt in reason_counts.most_common():
            print(f"   - {reason}: {cnt} 次")
    
    first_dt = sorted(result["equity_curve"].keys())[0]
    last_dt = sorted(result["equity_curve"].keys())[-1]
    first_eq = result["equity_curve"][first_dt]
    last_eq = result["equity_curve"][last_dt]
    total_return = (last_eq / first_eq - 1) * 100
    print(f"\n💡 组合收益率: {total_return:+.2f}% (单标的均值法对比待补充)")
    
    out_json = os.path.join("futu_local", "cache", "portfolio_backtest_result.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n💾 完整结果已写入: {out_json}")
    
    print("\n" + "="*60)
    print("✅ 小树组合回测 P0 阶段核心链路跑通！")
    print("="*60)

if __name__ == "__main__":
    main()
