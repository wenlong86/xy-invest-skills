#!/usr/bin/env python3
"""
小树执行 MA(20,60) 趋势策略回测
按小马要求：75只自选股，2015-01-01起，输出逐笔交易明细
"""
import sqlite3
import os
import sys
import json
import csv
from datetime import datetime
from typing import Dict, List, Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

STRATEGY_PARAMS = {
    "short_period": 20,
    "long_period": 60,
    "momentum_period": 20,
    "stop_loss_pct": 0.05,
}

def load_klines_from_db(code: str, db_path: str) -> List[Dict]:
    """从数据库加载单只标的的日线K线"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT trade_date, open, high, low, close, volume
        FROM futu_klines 
        WHERE code = ? AND ktype = 'K_DAY'
        ORDER BY trade_date ASC
    """, (code,))
    
    rows = cursor.fetchall()
    conn.close()
    
    klines = []
    for r in rows:
        klines.append({
            "time_key": r["trade_date"],
            "open": float(r["open"]),
            "high": float(r["high"]),
            "low": float(r["low"]),
            "close": float(r["close"]),
            "volume": int(r["volume"])
        })
    return klines

def calculate_ma(prices: List[float], period: int) -> List[float]:
    """计算移动均线"""
    result = []
    for i in range(len(prices)):
        if i < period - 1:
            result.append(None)
        else:
            result.append(sum(prices[i-period+1:i+1]) / period)
    return result

def run_single_backtest(code: str, klines: List[Dict], start_date: str = "2015-01-01") -> Dict:
    """对单只标的执行MA策略回测"""
    
    filtered_klines = [k for k in klines if k["time_key"] >= start_date]
    if len(filtered_klines) < 100:
        return {"trades": [], "metrics": {}, "code": code, "error": "insufficient_data"}
    
    closes = [k["close"] for k in filtered_klines]
    ma20 = calculate_ma(closes, STRATEGY_PARAMS["short_period"])
    ma60 = calculate_ma(closes, STRATEGY_PARAMS["long_period"])
    
    trades = []
    position = None
    highest_price_after_entry = 0
    
    for i, k in enumerate(filtered_klines):
        if ma20[i] is None or ma60[i] is None:
            continue
        
        current_price = k["close"]
        current_date = k["time_key"]
        
        if position is None:
            if ma20[i] > ma60[i]:
                momentum_start_idx = max(0, i - STRATEGY_PARAMS["momentum_period"])
                momentum = (closes[i] - closes[momentum_start_idx]) / closes[momentum_start_idx]
                
                if momentum > 0:
                    position = {
                        "entry_date": current_date,
                        "entry_price": current_price,
                    }
                    highest_price_after_entry = current_price
        else:
            highest_price_after_entry = max(highest_price_after_entry, current_price)
            loss_from_high = (current_price - highest_price_after_entry) / highest_price_after_entry
            
            stop_loss_triggered = loss_from_high <= -STRATEGY_PARAMS["stop_loss_pct"]
            
            if ma20[i] < ma60[i] or stop_loss_triggered:
                entry_price = position["entry_price"]
                return_pct = (current_price - entry_price) / entry_price * 100
                hold_days = (
                    datetime.strptime(current_date, "%Y-%m-%d") - 
                    datetime.strptime(position["entry_date"], "%Y-%m-%d")
                ).days
                
                reason = "stop_loss" if stop_loss_triggered else "dead_cross"
                
                trades.append({
                    "symbol": code,
                    "entry_date": position["entry_date"],
                    "exit_date": current_date,
                    "entry_price": round(entry_price, 4),
                    "exit_price": round(current_price, 4),
                    "return_pct": round(return_pct, 2),
                    "hold_days": hold_days,
                    "reason": reason
                })
                position = None
    
    if position is not None:
        entry_price = position["entry_price"]
        current_price = closes[-1]
        return_pct = (current_price - entry_price) / entry_price * 100
        hold_days = (
            datetime.strptime(filtered_klines[-1]["time_key"], "%Y-%m-%d") - 
            datetime.strptime(position["entry_date"], "%Y-%m-%d")
        ).days
        
        trades.append({
            "symbol": code,
            "entry_date": position["entry_date"],
            "exit_date": filtered_klines[-1]["time_key"],
            "entry_price": round(entry_price, 4),
            "exit_price": round(current_price, 4),
            "return_pct": round(return_pct, 2),
            "hold_days": hold_days,
            "reason": "end_of_data"
        })
    
    returns = [t["return_pct"] for t in trades]
    win_trades = [t for t in trades if t["return_pct"] > 0]
    loss_trades = [t for t in trades if t["return_pct"] <= 0]
    
    total_return = sum(returns) if returns else 0
    win_rate = len(win_trades) / len(trades) * 100 if trades else 0
    
    max_runup, max_drawdown = 0, 0
    if len(returns) > 0:
        cumulative = 0
        peak, trough = 0, 0
        for r in returns:
            cumulative += r
            if cumulative > peak:
                peak = cumulative
            if cumulative < trough:
                trough = cumulative
        max_runup = peak
        max_drawdown = trough if trough < 0 else 0
    
    return {
        "code": code,
        "total_trades": len(trades),
        "win_count": len(win_trades),
        "loss_count": len(loss_trades),
        "win_rate": round(win_rate, 2),
        "total_return_pct": round(total_return, 2),
        "max_runup_pct": round(max_runup, 2),
        "max_drawdown_pct": round(max_drawdown, 2),
        "avg_hold_days": round(sum(t["hold_days"] for t in trades) / len(trades), 1) if trades else 0,
        "trades": trades
    }

def main():
    print("="*60)
    print("小树执行 MA(20,60) 趋势策略回测")
    print("="*60)
    
    db_path = os.path.join('futu_local', 'cache', 'futu_cache_full.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT code FROM futu_klines WHERE ktype='K_DAY'")
    all_codes = [r[0] for r in cursor.fetchall()]
    conn.close()
    
    print(f"\n📊 开始回测标的总数: {len(all_codes)} 只")
    print(f"⏱️   开始时间: {datetime.now().strftime('%H:%M:%S')}")
    print("-"*60)
    
    all_results = []
    all_trades = []
    
    for idx, code in enumerate(all_codes):
        klines = load_klines_from_db(code, db_path)
        print(f"  [{idx+1:3d}/{len(all_codes)}] {code:15} | K线数量: {len(klines):5d}", end="")
        
        result = run_single_backtest(code, klines, "2015-01-01")
        if "error" not in result:
            print(f" | 交易次数: {result['total_trades']:3d} | 胜率: {result['win_rate']:5.1f}% | 总收益: {result['total_return_pct']:8.1f}%")
            all_results.append(result)
            all_trades.extend(result["trades"])
        else:
            print(f" | 跳过: {result['error']}")
    
    print("-"*60)
    print(f"⏱️   结束时间: {datetime.now().strftime('%H:%M:%S')}")
    
    output_dir = os.path.join('futu_local', 'cache')
    
    json_path = os.path.join(output_dir, 'ma_trend_backtest_results.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({
            "params": STRATEGY_PARAMS,
            "results_summary": [{k: v for k, v in r.items() if k != "trades"} for r in all_results],
            "total_trades_count": len(all_trades)
        }, f, ensure_ascii=False, indent=2)
    
    csv_path = os.path.join(output_dir, 'ma_trend_backtest_detailed_trades.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        if all_trades:
            writer = csv.DictWriter(f, fieldnames=all_trades[0].keys())
            writer.writeheader()
            writer.writerows(all_trades)
    
    print(f"\n✅ 回测完成！")
    print(f"   - 有交易结果标的: {len(all_results)} 只")
    print(f"   - 所有标的总交易次数: {len(all_trades)} 次")
    print(f"\n📤 输出文件:")
    print(f"   1. 汇总结果 (JSON): {json_path}")
    print(f"   2. 逐笔明细 (CSV):  {csv_path}")

if __name__ == "__main__":
    main()
