#!/usr/bin/env python3
"""
多因子策略回测引擎
A/B/C三轨 × N个因子variant，并行回测
"""
import math
import json
import os
from datetime import datetime
from itertools import product

DB_PATH = '/home/ubuntu/xy-investment-brain/skills/xy-inv-market-data/data/hermes/investment_brain.db'
START_DATE = '2015-01-01'
END_DATE = '2026-05-29'

# DB中实际有的15只股票
DB_CODES = ['HK.00002','HK.00005','HK.00010','HK.00939','HK.01177','HK.01193',
            'HK.01109','HK.00966','HK.00291','HK.00017','HK.00658','HK.00001',
            'HK.00772','HK.00788','HK.01024']

# ── 数据加载 ──────────────────────────────────────────────────────────────

def load_data(codes):
    import sqlite3
    conn = sqlite3.connect(DB_PATH)
    curs = conn.cursor()
    results = {}
    for code in codes:
        rows = curs.execute("""
            SELECT trade_date, close FROM market_klines
            WHERE code = ? AND trade_date >= ? AND trade_date <= ?
            ORDER BY trade_date
        """, (code, START_DATE, END_DATE)).fetchall()
        if len(rows) < 120:
            continue
        results[code] = {'date': [r[0] for r in rows], 'close': [float(r[1]) for r in rows]}
    conn.close()
    return results

# ── 技术指标 ──────────────────────────────────────────────────────────────

def calc_ma(prices, n):
    result = []
    for i in range(len(prices)):
        if i < n - 1:
            result.append(None)
        else:
            result.append(sum(prices[i-n+1:i+1]) / n)
    return result

def calc_momentum(prices, n):
    result = []
    for i in range(len(prices)):
        if i < n:
            result.append(None)
        else:
            result.append((prices[i] - prices[i-n]) / prices[i-n] * 100)
    return result

def calc_macd(prices, fast=12, slow=26, signal=9):
    def ema(arr, n):
        k = 2 / (n + 1)
        result = [arr[0]]
        for v in arr[1:]:
            result.append(result[-1] * (1-k) + v * k)
        return result
    ema_fast = ema(prices, fast)
    ema_slow = ema(prices, slow)
    dif = [f - s for f, s in zip(ema_fast, ema_slow)]
    dea = ema(dif, signal)
    macd_hist = [(d - de) * 2 for d, de in zip(dif, dea)]
    return dif, dea, macd_hist

def calc_rsi(prices, n=14):
    result = []
    for i in range(len(prices)):
        if i < n:
            result.append(None)
            continue
        gains = []
        losses = []
        for j in range(i-n+1, i+1):
            diff = prices[j] - prices[j-1]
            if diff > 0:
                gains.append(diff)
            else:
                losses.append(-diff)
        avg_gain = sum(gains) / n if gains else 0
        avg_loss = sum(losses) / n if losses else 0
        if avg_loss == 0:
            result.append(100)
        else:
            rs = avg_gain / avg_loss
            result.append(100 - 100 / (1 + rs))
    return result

def calc_bollinger(prices, n=20, k=2):
    result = []
    for i in range(len(prices)):
        if i < n - 1:
            result.append((None, None, None))
        else:
            segment = prices[i-n+1:i+1]
            sma = sum(segment) / n
            variance = sum((x - sma) ** 2 for x in segment) / n
            sd = variance ** 0.5
            result.append((sma, sma + k * sd, sma - k * sd))
    return result

# ── 信号函数 ──────────────────────────────────────────────────────────────

def gold_cross(ma20, ma60, i):
    if i < 1 or ma20[i] is None or ma60[i] is None:
        return False
    return ma20[i] > ma60[i] and ma20[i-1] <= ma60[i-1]

def dead_cross(ma20, ma60, i):
    if i < 1 or ma20[i] is None or ma60[i] is None:
        return False
    return ma20[i] < ma60[i] and ma20[i-1] >= ma60[i-1]

def ma_bullish_arrangement(closes, i, ma5, ma10, ma20, ma60):
    """均线多头排列：MA5>MA10>MA20>MA60"""
    if i < 60:
        return False
    return (ma5[i] > ma10[i] > ma20[i] > ma60[i] and
            all(x is not None for x in [ma5[i], ma10[i], ma20[i], ma60[i]]))

def trend_score(closes, idx):
    """大盘趋势评分（0-100分）"""
    if idx < 60:
        return 0
    score = 0
    ma5 = calc_ma(closes, 5)
    ma10 = calc_ma(closes, 10)
    ma20 = calc_ma(closes, 20)
    ma60 = calc_ma(closes, 60)
    if ma20[idx] is not None and ma60[idx] is not None and ma20[idx] > ma60[idx]:
        score += 30
    dif, dea, macd_hist = calc_macd(closes)
    if dif[idx] is not None and dif[idx] > 0:
        score += 20
    if all(x is not None for x in [ma5[idx], ma10[idx], ma20[idx], ma60[idx]]):
        if ma5[idx] > ma10[idx] > ma20[idx] > ma60[idx]:
            score += 20
    if all(x is not None for x in [ma5[idx], ma10[idx], ma20[idx], ma60[idx]]):
        if closes[idx] > ma5[idx] > ma10[idx] > ma20[idx] > ma60[idx]:
            score += 15
    mom = calc_momentum(closes, 20)
    if mom[idx] is not None and mom[idx] > 0:
        score += 15
    return score

def score_to_position(score, track):
    """评分转仓位"""
    if track == 'B':
        if score <= 30:   return 0.00
        elif score <= 50: return 0.30
        elif score <= 65: return 0.50
        elif score <= 80: return 0.80
        else:             return 1.00
    elif track == 'C':
        if score <= 30:   return 0.00
        elif score <= 50: return 0.20
        elif score <= 65: return 0.40
        elif score <= 80: return 0.60
        else:             return 0.80
    else:  # A轨：始终满仓
        return 1.00

# ── 因子variant定义 ──────────────────────────────────────────────────────

class FactorVariant:
    """一个因子组合的买入/卖出信号判断"""
    
    def __init__(self, name, short_n=20, long_n=60, mom_n=20,
                 rsi_filter=None, macd_confirm=False,
                 ma_arrangement=False, bollinger_breakout=False,
                 stop_loss=0.05, partial_stop=None):
        self.name = name
        self.short_n = short_n
        self.long_n = long_n
        self.mom_n = mom_n
        self.rsi_filter = rsi_filter          # RSI上限，如70；None表示不过滤
        self.macd_confirm = macd_confirm      # 是否需要MACD柱向上
        self.ma_arrangement = ma_arrangement  # 是否要求均线多头排列
        self.bollinger_breakout = bollinger_breakout  # 是否要求布林带下轨反弹
        self.stop_loss = stop_loss            # 止损%
        self.partial_stop = partial_stop      # 部分止损%，如0.03降仓
    
    def buy_signal(self, ind, di, closes):
        """返回(code, score)或None"""
        if gold_cross(ind['ma20'], ind['ma60'], di):
            # RSI过滤
            if self.rsi_filter is not None:
                if ind['rsi'][di] is None or ind['rsi'][di] > self.rsi_filter:
                    return False
            # MACD柱方向确认
            if self.macd_confirm:
                if ind['macd_hist'][di] is None or ind['macd_hist'][di] <= 0:
                    return False
            # 均线多头排列
            if self.ma_arrangement:
                if not ma_bullish_arrangement(closes, di, ind['ma5'], ind['ma10'],
                                             ind['ma20'], ind['ma60']):
                    return False
            # 布林带下轨反弹
            if self.bollinger_breakout:
                bb = ind['bb'][di]
                if bb[2] is None or closes[di] > bb[2]:
                    return False  # 价格不在下轨或以下
            # 动量过滤
            if ind['mom'][di] is not None and ind['mom'][di] > 0:
                return True
        return False
    
    def sell_signal(self, ind, di, pos, closes, price):
        """返回'stop_loss'/'partial_stop'/'dead_cross'/False"""
        pnl = (price - pos['avg_cost']) / pos['avg_cost']
        if self.partial_stop and pnl <= -self.partial_stop and pnl > -self.stop_loss:
            return 'partial_stop'
        if pnl <= -self.stop_loss:
            return 'stop_loss'
        if dead_cross(ind['ma20'], ind['ma60'], di):
            return 'dead_cross'
        return False


# ── 预计算所有指标 ──────────────────────────────────────────────────────

def precompute_indicators(data, short_n, long_n, mom_n):
    """一次性预计算所有股票的指标"""
    stock_ind = {}
    for code in data:
        closes = data[code]['close']
        stock_ind[code] = {
            'ma20': calc_ma(closes, short_n),
            'ma60': calc_ma(closes, long_n),
            'ma5':  calc_ma(closes, 5),
            'ma10': calc_ma(closes, 10),
            'mom':  calc_momentum(closes, mom_n),
            'rsi':  calc_rsi(closes, 14),
            'macd_hist': calc_macd(closes)[2],
            'bb':   calc_bollinger(closes, 20, 2),
        }
    return stock_ind

# ── 回测引擎 ─────────────────────────────────────────────────────────────

def run_backtest(track, variant, codes, data, stock_ind,
                 initial=1_000_000, max_pos=5):
    
    loaded = list(data.keys())
    common_dates = set(data[loaded[0]]['date'])
    for code in loaded[1:]:
        common_dates &= set(data[code]['date'])
    sorted_dates = sorted(common_dates)
    n_dates = len(sorted_dates)
    warm = variant.long_n + variant.mom_n + 5
    
    if n_dates < warm:
        return None
    
    date_to_idx = {d: i for i, d in enumerate(sorted_dates)}
    
    # 大盘指数用恒生指数（HK.00001）或第一只
    hsi_code = 'HK.00001' if 'HK.00001' in data else loaded[0]
    
    equity_curve = {}
    positions = {}
    cash = initial
    trades = []
    peak = initial
    max_dd = 0
    
    for i, date in enumerate(sorted_dates):
        if i < warm:
            continue
        
        # ──结算─
        pos_value = 0
        for code, pos in list(positions.items()):
            if code in data:
                di = date_to_idx.get(date)
                if di is not None and di < len(data[code]['close']):
                    pos_value += pos['shares'] * data[code]['close'][di]
        
        equity = cash + pos_value
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak * 100
        if dd > max_dd:
            max_dd = dd
        equity_curve[date] = equity
        
        # ──大盘评分→仓位─
        hsi_closes = data[hsi_code]['close']
        score = trend_score(hsi_closes, i)
        target_pct = score_to_position(score, track)
        target_pos_value = equity * target_pct
        
        # ──止损/部分止损─
        for code, pos in list(positions.items()):
            if code not in data:
                continue
            di = date_to_idx.get(date)
            if di is None or di >= len(data[code]['close']):
                continue
            price = data[code]['close'][di]
            sig = variant.sell_signal(stock_ind[code], di, pos,
                                      data[code]['close'], price)
            if sig == 'stop_loss':
                pos2 = positions.pop(code)
                cash += pos2['shares'] * price
                trades.append({'date': date, 'symbol': code, 'dir': 'SELL',
                    'price': price, 'shares': pos2['shares'],
                    'pnl_pct': (price-pos2['avg_cost'])/pos2['avg_cost']*100,
                    'reason': 'stop_loss'})
            elif sig == 'partial_stop':
                sell_shares = pos['shares'] // 2
                if sell_shares > 0:
                    proceeds = sell_shares * price
                    cash += proceeds
                    pos['shares'] -= sell_shares
                    trades.append({'date': date, 'symbol': code, 'dir': 'SELL',
                        'price': price, 'shares': sell_shares,
                        'pnl_pct': (price-pos['avg_cost'])/pos['avg_cost']*100,
                        'reason': 'partial_stop'})
        
        # ──死叉─
        for code in list(positions.keys()):
            if code not in data:
                continue
            di = date_to_idx.get(date)
            if di is None or di >= len(stock_ind[code]['ma20']):
                continue
            if dead_cross(stock_ind[code]['ma20'], stock_ind[code]['ma60'], di):
                pos = positions.pop(code)
                price = data[code]['close'][di]
                cash += pos['shares'] * price
                trades.append({'date': date, 'symbol': code, 'dir': 'SELL',
                    'price': price, 'shares': pos['shares'],
                    'pnl_pct': (price-pos['avg_cost'])/pos['avg_cost']*100,
                    'reason': 'dead_cross'})
        
        # ──再平衡降仓─
        current_pos_value = sum(
            pos['shares'] * data[code]['close'][date_to_idx[date]]
            for code, pos in positions.items()
            if code in data and
               (di := date_to_idx.get(date)) is not None and di < len(data[code]['close'])
        )
        diff = target_pos_value - current_pos_value
        
        if diff < -current_pos_value * 0.1 and len(positions) > 0:
            sell_list = []
            for code, pos in positions.items():
                di = date_to_idx.get(date)
                if code not in data or di is None or di >= len(data[code]['close']):
                    continue
                price = data[code]['close'][di]
                pnl = (price - pos['avg_cost']) / pos['avg_cost']
                sell_list.append((code, pos, price, pnl))
            sell_list.sort(key=lambda x: x[3])
            for code, pos, price, pnl in sell_list:
                if target_pos_value <= 0 or len(positions) <= 1:
                    break
                pos2 = positions.pop(code)
                cash += pos2['shares'] * price
                trades.append({'date': date, 'symbol': code, 'dir': 'SELL',
                    'price': price, 'shares': pos2['shares'],
                    'pnl_pct': (price-pos2['avg_cost'])/pos2['avg_cost']*100,
                    'reason': f'rebalance(score={score})'})
        
        # ──买入─
        buy_budget = target_pos_value - sum(
            pos['shares'] * data[code]['close'][date_to_idx[date]]
            for code, pos in positions.items()
            if code in data and
               (di := date_to_idx.get(date)) is not None and di < len(data[code]['close'])
        )
        if buy_budget > 0:
            buy_signals = []
            for code in loaded:
                if code in positions:
                    continue
                di = date_to_idx.get(date)
                if di is None or di >= len(stock_ind[code]['ma20']):
                    continue
                if variant.buy_signal(stock_ind[code], di, data[code]['close']):
                    buy_signals.append((code, stock_ind[code]['mom'][di]))
            
            buy_signals.sort(key=lambda x: -x[1])
            slots = max_pos - len(positions)
            
            for code, mom_val in buy_signals[:slots]:
                if code in positions:
                    continue
                di = date_to_idx.get(date)
                if di is None:
                    continue
                price = data[code]['close'][di]
                alloc = buy_budget / slots if slots > 0 else 0
                shares = math.floor(alloc / price)
                if shares <= 0:
                    continue
                cost = shares * price
                cash -= cost
                positions[code] = {'shares': shares, 'avg_cost': price,
                                   'entry_date': date}
                trades.append({'date': date, 'symbol': code, 'dir': 'BUY',
                    'price': price, 'shares': shares,
                    'pnl_pct': 0, 'reason': f'gold_cross(mom={mom_val:.2f})'})
    
    # 清仓
    final_date = sorted_dates[-1]
    final_di = date_to_idx.get(final_date)
    for code, pos in list(positions.items()):
        if code in data and final_di is not None and final_di < len(data[code]['close']):
            price = data[code]['close'][final_di]
            cash += pos['shares'] * price
            trades.append({'date': final_date, 'symbol': code, 'dir': 'SELL',
                'price': price, 'shares': pos['shares'],
                'pnl_pct': (price-pos['avg_cost'])/pos['avg_cost']*100,
                'reason': 'final_liquidation'})
    positions.clear()
    
    total_return = (cash - initial) / initial * 100
    years = (datetime.strptime(final_date, '%Y-%m-%d') -
             datetime.strptime(sorted_dates[0], '%Y-%m-%d')).days / 365
    cagr = ((cash / initial) ** (1/years) - 1) * 100 if years > 0 else 0
    
    # 计算胜率
    sell_trades = [t for t in trades if t['dir'] == 'SELL' and t['reason'] != 'final_liquidation']
    win_rate = sum(1 for t in sell_trades if t['pnl_pct'] > 0) / len(sell_trades) * 100 if sell_trades else 0
    
    return {
        'track': track,
        'variant': variant.name,
        'initial': initial,
        'final': cash,
        'total_return': total_return,
        'cagr': cagr,
        'max_drawdown': max_dd,
        'win_rate': win_rate,
        'total_trades': len(trades),
        'buy_trades': sum(1 for t in trades if t['dir'] == 'BUY'),
        'sell_trades': len(sell_trades),
        'parameters': {
            'short_period': variant.short_n,
            'long_period': variant.long_n,
            'momentum_period': variant.mom_n,
            'stop_loss_pct': variant.stop_loss,
            'rsi_filter': variant.rsi_filter,
            'macd_confirm': variant.macd_confirm,
            'ma_arrangement': variant.ma_arrangement,
            'bollinger_breakout': variant.bollinger_breakout,
        }
    }


# ── 主程序：跑所有组合 ──────────────────────────────────────────────────

def main():
    print("加载数据...")
    data = load_data(DB_CODES)
    loaded = list(data.keys())
    print(f"加载: {len(loaded)}只, {[loaded[:5]]}")
    
    # 定义所有variant
    variants = [
        FactorVariant('baseline', rsi_filter=None,
                      macd_confirm=False, ma_arrangement=False,
                      bollinger_breakout=False, stop_loss=0.05),
        FactorVariant('rsi70', rsi_filter=70,
                      macd_confirm=False, ma_arrangement=False,
                      bollinger_breakout=False, stop_loss=0.05),
        FactorVariant('macd_confirm', rsi_filter=None,
                      macd_confirm=True, ma_arrangement=False,
                      bollinger_breakout=False, stop_loss=0.05),
        FactorVariant('ma_arrange', rsi_filter=None,
                      macd_confirm=False, ma_arrangement=True,
                      bollinger_breakout=False, stop_loss=0.05),
        FactorVariant('bb_lower', rsi_filter=None,
                      macd_confirm=False, ma_arrangement=False,
                      bollinger_breakout=True, stop_loss=0.05),
        FactorVariant('combo1', rsi_filter=70,
                      macd_confirm=True, ma_arrangement=False,
                      bollinger_breakout=False, stop_loss=0.05),
    ]
    
    tracks = {
        'A': {'pos_fn': lambda s: 1.0, 'max_pos': 5},
        'B': {'pos_fn': lambda s: score_to_position(s, 'B'), 'max_pos': 5},
        'C': {'pos_fn': lambda s: score_to_position(s, 'C'), 'max_pos': 3,
              'partial_stop': 0.03, 'stop_loss': 0.05},
    }
    
    results = []
    for track_name, track_cfg in tracks.items():
        print(f"\n{'='*50}")
        print(f"  {track_name}轨 回测中...")
        print(f"{'='*50}")
        
        for var in variants:
            # C轨用更严止损
            if track_name == 'C':
                v = FactorVariant(
                    name=var.name,
                    short_n=var.short_n, long_n=var.long_n, mom_n=var.mom_n,
                    rsi_filter=var.rsi_filter, macd_confirm=var.macd_confirm,
                    ma_arrangement=var.ma_arrangement,
                    bollinger_breakout=var.bollinger_breakout,
                    stop_loss=0.05, partial_stop=0.03
                )
            else:
                v = var
            
            stock_ind = precompute_indicators(data, v.short_n, v.long_n, v.mom_n)
            r = run_backtest(track_name, v, DB_CODES, data, stock_ind,
                             max_pos=track_cfg['max_pos'])
            if r:
                results.append(r)
                print(f"  {track_name}+{v.name:20s}  "
                      f"年化{r['cagr']:6.2f}%  回撤{r['max_drawdown']:5.2f}%  "
                      f"胜率{r['win_rate']:5.1f}%  交易{r['buy_trades']:3d}笔")
    
    # 排序输出
    print(f"\n{'='*60}")
    print("  综合排名（按年化收益）：")
    print(f"{'='*60}")
    results.sort(key=lambda x: -x['cagr'])
    for r in results:
        print(f"  {r['track']}+{r['variant']:20s}  "
              f"年化{r['cagr']:6.2f}%  回撤{r['max_drawdown']:5.2f}%  "
              f"胜率{r['win_rate']:5.1f}%  总交易{r['buy_trades']:3d}笔")
    
    # 保存结果
    out_dir = '/home/ubuntu/xy-investment-brain/strategy_tracks/results'
    os.makedirs(out_dir, exist_ok=True)
    with open(f'{out_dir}/multi_track_results.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\n结果已保存: {out_dir}/multi_track_results.json")


if __name__ == '__main__':
    main()