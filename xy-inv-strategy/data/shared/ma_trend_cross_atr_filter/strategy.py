#!/usr/bin/env python3
"""
MA(20,60) 趋势策略 - ATR市场过滤器版
========================================
市场环境判断：用 ATR(14) / close 衡量波动率
  - ATR比率 > 2% → 高波动，不新开仓（震荡/熊市）
  - ATR比率 ≤ 2% → 正常市场，按规则开仓

买入：金叉 + 动量 > 0 + ATR过滤器通过
止损：5%
卖出：死叉或止损

作者：小马 | 2026-05-22
"""

import sys, os, json
from typing import Dict, List, Optional
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def calc_ma(prices: List[float], period: int) -> List[Optional[float]]:
    result = []
    for i in range(len(prices)):
        if i < period - 1:
            result.append(sum(prices[:i+1]) / (i+1))
        else:
            result.append(sum(prices[i-period+1:i+1]) / period)
    return result


def calc_momentum(prices: List[float], period: int) -> List[Optional[float]]:
    result = [None] * min(period, len(prices))
    for i in range(period, len(prices)):
        ret = (prices[i] - prices[i-period]) / prices[i-period]
        result.append(ret)
    return result


def calc_atr(highs: List[float], lows: List[float], closes: List[float],
             period: int = 14) -> List[Optional[float]]:
    """计算ATR（Average True Range）"""
    n = len(closes)
    tr_list = [0.0] * n
    for i in range(1, n):
        high_low = highs[i] - lows[i]
        high_close = abs(highs[i] - closes[i-1])
        low_close = abs(lows[i] - closes[i-1])
        tr_list[i] = max(high_low, high_close, low_close)

    atr = [None] * n
    # 初始ATR用简单平均
    valid_tr = [t for t in tr_list[1:period+1] if t > 0]
    if valid_tr:
        atr[period] = sum(valid_tr) / len(valid_tr)
    for i in range(period + 1, n):
        if atr[i-1] is not None:
            atr[i] = (atr[i-1] * (period - 1) + tr_list[i]) / period
    return atr


def backtest_atr_filter(symbol: str, klines: List[Dict],
                        short: int = 20, long: int = 60,
                        momentum_period: int = 20,
                        stop_loss_pct: float = 0.05,
                        atr_period: int = 14,
                        atr_regime_threshold: float = 0.02) -> Dict:
    """
    ATR市场过滤版趋势策略回测

    核心逻辑：
    - ATR_ratio = ATR(14) / close
    - ATR_ratio > 2% → 高波动市场，不新开仓，已有持仓收紧止损
    - ATR_ratio ≤ 2% → 正常市场，按规则开仓
    """
    if len(klines) < long + atr_period + 2:
        return {'symbol': symbol, 'total_trades': 0, 'error': '数据不足'}

    closes = [k['close'] for k in klines]
    dates = [k['date'] for k in klines]
    highs = [k['high'] for k in klines]
    lows = [k['low'] for k in klines]

    ma20 = calc_ma(closes, short)
    ma60 = calc_ma(closes, long)
    momentum = calc_momentum(closes, momentum_period)
    atr = calc_atr(highs, lows, closes, atr_period)

    capital = 100000.0
    position = 0.0
    entry_price = 0.0
    entry_date = ''
    entry_idx = 0
    stop_loss_price = 0.0

    trades = []
    regime_skips = 0  # 被ATR过滤掉的交易日计数

    for i in range(long, len(klines)):
        curr_bullish = ma20[i] > ma60[i]
        prev_bullish = ma20[i-1] > ma60[i-1]
        golden_cross = curr_bullish and not prev_bullish
        dead_cross = not curr_bullish and prev_bullish

        # ATR市场环境判断
        atr_val = atr[i]
        close_i = closes[i]
        atr_ratio = atr_val / close_i if atr_val and close_i > 0 else 0
        high_volatility = atr_ratio > atr_regime_threshold

        # 止损检查
        hit_stop = False
        close_for_pnl = 0.0

        if position > 0:
            if lows[i] <= stop_loss_price:
                hit_stop = True
                close_for_pnl = stop_loss_price
            elif (entry_price - closes[i]) / entry_price >= stop_loss_pct:
                hit_stop = True
                close_for_pnl = closes[i]
            elif high_volatility and dead_cross:
                # 高波动+死叉，双重信号，双倍确认退出
                hit_stop = True
                close_for_pnl = closes[i]

        if hit_stop:
            pnl_pct = (close_for_pnl - entry_price) / entry_price * 100
            capital = position * close_for_pnl
            hold_days = i - entry_idx
            trades.append({
                'symbol': symbol,
                'entry_date': entry_date,
                'exit_date': dates[i],
                'entry_price': round(entry_price, 4),
                'exit_price': round(close_for_pnl, 4),
                'return_pct': round(pnl_pct, 2),
                'hold_days': hold_days,
                'reason': 'stop_loss',
                'atr_ratio': round(atr_ratio * 100, 3) if atr_ratio else None
            })
            position = 0.0

        # 死叉平仓（无持仓变化时不重复平仓）
        elif dead_cross and position > 0:
            pnl_pct = (closes[i] - entry_price) / entry_price * 100
            capital = position * closes[i]
            hold_days = i - entry_idx
            trades.append({
                'symbol': symbol,
                'entry_date': entry_date,
                'exit_date': dates[i],
                'entry_price': round(entry_price, 4),
                'exit_price': round(closes[i], 4),
                'return_pct': round(pnl_pct, 2),
                'hold_days': hold_days,
                'reason': 'dead_cross',
                'atr_ratio': round(atr_ratio * 100, 3) if atr_ratio else None
            })
            position = 0.0

        # 金叉买入（ATR过滤）
        elif golden_cross and position == 0:
            if high_volatility:
                regime_skips += 1
                continue  # 高波动市场，跳过不开仓
            mom = momentum[i]
            if mom is not None and mom <= 0:
                continue  # 动量为负
            position = capital / closes[i]
            entry_price = closes[i]
            entry_date = dates[i]
            entry_idx = i
            stop_loss_price = closes[i] * (1 - stop_loss_pct)

    # 平最后持仓
    if position > 0:
        last_close = closes[-1]
        last_date = dates[-1]
        atr_ratio = atr[-1] / last_close if atr[-1] and last_close > 0 else 0
        pnl_pct = (last_close - entry_price) / entry_price * 100
        capital = position * last_close
        trades.append({
            'symbol': symbol,
            'entry_date': entry_date,
            'exit_date': last_date,
            'entry_price': round(entry_price, 4),
            'exit_price': round(last_close, 4),
            'return_pct': round(pnl_pct, 2),
            'hold_days': len(klines) - entry_idx,
            'reason': 'end_of_data',
            'atr_ratio': round(atr_ratio * 100, 3) if atr_ratio else None
        })

    n = len(trades)
    if n == 0:
        return {
            'symbol': symbol, 'total_trades': 0, 'win_count': 0, 'loss_count': 0,
            'win_rate': 0.0, 'total_return_pct': 0.0, 'max_drawdown_pct': 0.0,
            'avg_hold_days': 0.0, 'avg_return': 0.0,
            'stop_loss_count': 0, 'dead_cross_count': 0,
            'regime_skips': regime_skips,
            'trades': []
        }

    rets = [t['return_pct'] for t in trades]
    wins = [r for r in rets if r > 0]
    losses = [r for r in rets if r <= 0]
    stop_loss_count = sum(1 for t in trades if t['reason'] == 'stop_loss')
    dead_cross_count = sum(1 for t in trades if t['reason'] == 'dead_cross')

    equity = 100000.0
    peak = equity
    max_dd = 0.0
    for t in trades:
        equity *= (1 + t['return_pct'] / 100)
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak * 100
        if dd > max_dd:
            max_dd = dd

    return {
        'symbol': symbol,
        'total_trades': n,
        'win_count': len(wins),
        'loss_count': len(losses),
        'win_rate': round(len(wins) / n * 100, 2),
        'total_return_pct': round((capital - 100000) / 100000 * 100, 2),
        'max_drawdown_pct': round(max_dd, 2),
        'avg_hold_days': round(sum(t['hold_days'] for t in trades) / n, 1),
        'avg_return': round(sum(rets) / n, 2),
        'stop_loss_count': stop_loss_count,
        'dead_cross_count': dead_cross_count,
        'regime_skips': regime_skips,
        'trades': trades
    }


def main():
    import sqlite3

    DB = 'futu_local/cache/futu_cache_full.db'
    OUTPUT_DIR = 'strategy_rules/ma_trend_cross_atr_filter/results'

    if not os.path.exists(DB):
        DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), DB)

    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from futu_local.sync_all_my_codes import MY_CODES
        codes = MY_CODES
    except Exception:
        codes = []

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    all_results = []
    trade_records = []

    for i, code in enumerate(codes, 1):
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("""
            SELECT trade_date, open, high, low, close, volume
            FROM futu_klines
            WHERE code=? AND ktype='K_DAY'
            ORDER BY trade_date ASC
        """, (code,))
        rows = c.fetchall()
        conn.close()

        if not rows:
            print(f"[{i}] ⚠️ 无数据: {code}")
            continue

        klines = [{'date': r[0], 'open': r[1], 'high': r[2],
                   'low': r[3], 'close': r[4], 'volume': r[5]} for r in rows]

        result = backtest_atr_filter(code, klines)
        all_results.append(result)

        if result.get('trades'):
            trade_records.extend(result['trades'])

        skips = result.get('regime_skips', 0)
        print(f"[{i}] ✅ {code}: {result['total_trades']}笔, "
              f"{result['total_return_pct']:+.2f}%, 回撤{result['max_drawdown_pct']:.2f}%, "
              f"ATR跳过{skips}次")

    summary = {
        'strategy_key': 'ma_trend_cross_atr_filter',
        'params': {
            'short_period': 20, 'long_period': 60,
            'momentum_period': 20, 'stop_loss_pct': 0.05,
            'atr_period': 14, 'atr_regime_threshold': 0.02
        },
        'results_summary': [
            {k: v for k, v in r.items() if k != 'trades'}
            for r in all_results
        ]
    }
    with open(os.path.join(OUTPUT_DIR, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    if trade_records:
        import pandas as pd
        df = pd.DataFrame(trade_records)
        df.to_csv(os.path.join(OUTPUT_DIR, 'detailed_trades.csv'), index=False)

    print(f"\n🏁 完成: {len(all_results)}只标的, {len(trade_records)}笔交易")
    print(f"📁 结果: {OUTPUT_DIR}/summary.json + detailed_trades.csv")


if __name__ == '__main__':
    main()
