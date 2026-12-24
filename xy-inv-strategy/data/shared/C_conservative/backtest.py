#!/usr/bin/env python3
"""
C轨：保守止损策略
在B轨基础上加入更严格的仓位上限，最大回撤优先
最高仓位80%，止损触发更早（3%降仓）
"""
import math
import json
from datetime import datetime

DB_PATH = '/home/ubuntu/xy-investment-brain/skills/xy-inv-market-data/data/hermes/investment_brain.db'
START_DATE = '2015-01-01'
END_DATE = '2026-05-29'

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
        dates = [r[0] for r in rows]
        closes = [float(r[1]) for r in rows]
        results[code] = {'date': dates, 'close': closes}
    conn.close()
    return results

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

def trend_score(closes, idx):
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

def score_to_position_c(score):
    """C轨保守仓位映射"""
    if score <= 30:   return 0.00
    elif score <= 50: return 0.20
    elif score <= 65: return 0.40
    elif score <= 80: return 0.60
    else:             return 0.80

def gold_cross(ma20, ma60, i):
    if i < 1 or ma20[i] is None or ma60[i] is None:
        return False
    return ma20[i] > ma60[i] and ma20[i-1] <= ma60[i-1]

def dead_cross(ma20, ma60, i):
    if i < 1 or ma20[i] is None or ma60[i] is None:
        return False
    return ma20[i] < ma60[i] and ma20[i-1] >= ma60[i-1]

def backtest_c(codes, initial=1_000_000,
               short_n=20, long_n=60, mom_n=20, max_pos=3):
    
    data = load_data(codes)
    if not data:
        return None
    
    loaded_codes = list(data.keys())
    if len(loaded_codes) < 2:
        return None
    
    common_dates = set(data[loaded_codes[0]]['date'])
    for code in loaded_codes[1:]:
        if code in data:
            common_dates &= set(data[code]['date'])
    sorted_dates = sorted(common_dates)
    n_dates = len(sorted_dates)
    warm = long_n + mom_n + 5
    
    if n_dates < warm:
        return None
    
    date_to_idx = {d: i for i, d in enumerate(sorted_dates)}
    
    stock_ind = {}
    for code in loaded_codes:
        closes = data[code]['close']
        stock_ind[code] = {
            'ma20': calc_ma(closes, short_n),
            'ma60': calc_ma(closes, long_n),
            'mom': calc_momentum(closes, mom_n),
        }
    
    hsi_code = None
    for c in loaded_codes:
        if 'HSI' in c or '恒生' in c:
            hsi_code = c
            break
    if not hsi_code:
        hsi_code = loaded_codes[0]
    
    equity_curve = {}
    positions = {}
    cash = initial
    trades = []
    peak = initial
    max_dd = 0
    
    for i, date in enumerate(sorted_dates):
        if i < warm:
            continue
        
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
        
        hsi_closes = data[hsi_code]['close']
        score = trend_score(hsi_closes, i)
        target_pct = score_to_position_c(score)
        target_pos_value = equity * target_pct
        
        # ──止损（3%降仓50%，5%清仓）─
        for code, pos in list(positions.items()):
            if code not in data:
                continue
            di = date_to_idx.get(date)
            if di is None or di >= len(data[code]['close']):
                continue
            price = data[code]['close'][di]
            pnl = (price - pos['avg_cost']) / pos['avg_cost']
            if pnl <= -0.03 and pnl > -0.05:
                # 3%降仓一半
                sell_shares = pos['shares'] // 2
                if sell_shares > 0:
                    proceeds = sell_shares * price
                    cash += proceeds
                    pos['shares'] -= sell_shares
                    trades.append({
                        'date': date, 'symbol': code, 'dir': 'SELL',
                        'price': price, 'shares': sell_shares,
                        'pnl_pct': pnl * 100,
                        'reason': 'partial_stop_3pct'
                    })
            elif pnl <= -0.05:
                pos2 = positions.pop(code)
                cash += pos2['shares'] * price
                trades.append({
                    'date': date, 'symbol': code, 'dir': 'SELL',
                    'price': price, 'shares': pos2['shares'],
                    'pnl_pct': (price - pos2['avg_cost']) / pos2['avg_cost'] * 100,
                    'reason': 'stop_loss_5pct'
                })
        
        # ──死叉─
        for code in list(positions.keys()):
            if code not in data:
                continue
            ind = stock_ind.get(code)
            if not ind:
                continue
            di = date_to_idx.get(date)
            if di is None or di >= len(ind['ma20']):
                continue
            if dead_cross(ind['ma20'], ind['ma60'], di):
                pos = positions.pop(code)
                price = data[code]['close'][di]
                cash += pos['shares'] * price
                trades.append({
                    'date': date, 'symbol': code, 'dir': 'SELL',
                    'price': price, 'shares': pos['shares'],
                    'pnl_pct': (price - pos['avg_cost']) / pos['avg_cost'] * 100,
                    'reason': 'dead_cross'
                })
        
        # ──再平衡降仓─
        current_pos_value = sum(
            pos['shares'] * data[code]['close'][date_to_idx[date]]
            for code, pos in positions.items()
            if code in data and date_to_idx.get(date) is not None and date_to_idx.get(date) < len(data[code]['close'])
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
                trades.append({
                    'date': date, 'symbol': code, 'dir': 'SELL',
                    'price': price, 'shares': pos2['shares'],
                    'pnl_pct': (price - pos2['avg_cost']) / pos2['avg_cost'] * 100,
                    'reason': f'rebalance(score={score})'
                })
        
        # ──买入─
        buy_budget = target_pos_value - sum(
            pos['shares'] * data[code]['close'][date_to_idx[date]]
            for code, pos in positions.items()
            if code in data and date_to_idx.get(date) is not None and date_to_idx.get(date) < len(data[code]['close'])
        )
        if buy_budget > 0:
            buy_signals = []
            for code in loaded_codes:
                if code in positions:
                    continue
                ind = stock_ind.get(code)
                if not ind:
                    continue
                di = date_to_idx.get(date)
                if di is None or di >= len(ind['ma20']):
                    continue
                if gold_cross(ind['ma20'], ind['ma60'], di) and ind['mom'][di] is not None and ind['mom'][di] > 0:
                    buy_signals.append((code, ind['mom'][di]))
            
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
                positions[code] = {'shares': shares, 'avg_cost': price, 'entry_date': date}
                trades.append({
                    'date': date, 'symbol': code, 'dir': 'BUY',
                    'price': price, 'shares': shares,
                    'pnl_pct': 0, 'reason': f'gold_cross(mom={mom_val:.2f},score={score})'
                })
    
    final_date = sorted_dates[-1]
    final_di = date_to_idx.get(final_date)
    for code, pos in list(positions.items()):
        if code in data and final_di is not None and final_di < len(data[code]['close']):
            price = data[code]['close'][final_di]
            cash += pos['shares'] * price
            trades.append({
                'date': final_date, 'symbol': code, 'dir': 'SELL',
                'price': price, 'shares': pos['shares'],
                'pnl_pct': (price - pos['avg_cost']) / pos['avg_cost'] * 100,
                'reason': 'final_liquidation'
            })
    positions.clear()
    
    total_return = (cash - initial) / initial * 100
    years = (datetime.strptime(final_date, '%Y-%m-%d') -
             datetime.strptime(sorted_dates[0], '%Y-%m-%d')).days / 365
    cagr = ((cash / initial) ** (1/years) - 1) * 100 if years > 0 else 0
    
    return {
        'track': 'C',
        'initial': initial,
        'final': cash,
        'total_return': total_return,
        'cagr': cagr,
        'max_drawdown': max_dd,
        'trades': len(trades),
        'buy_trades': sum(1 for t in trades if t['dir'] == 'BUY'),
        'sell_trades': sum(1 for t in trades if t['dir'] == 'SELL'),
        'equity_curve': equity_curve,
        'parameters': {
            'short_period': short_n, 'long_period': long_n,
            'momentum_period': mom_n, 'stop_loss_pct': 0.03,
            'max_positions': max_pos
        }
    }


if __name__ == '__main__':
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    # DB中实际有的15只股票（2015年至今）
    db_codes = ['HK.00002','HK.00005','HK.00010','HK.00939','HK.01177','HK.01193',
                'HK.01109','HK.00966','HK.00291','HK.00017','HK.00658','HK.00001',
                'HK.00772','HK.00788','HK.01024']
    
    result = backtest_c(db_codes)
    
    if result:
        print(f"C轨 回测结果：")
        print(f"  总收益率：{result['total_return']:.2f}%")
        print(f"  年化收益：{result['cagr']:.2f}%")
        print(f"  最大回撤：{result['max_drawdown']:.2f}%")
        print(f"  买入笔数：{result['buy_trades']}")
        print(f"  卖出笔数：{result['sell_trades']}")
        
        with open('/home/ubuntu/xy-investment-brain/strategy_tracks/C_conservative/backtest_result.json', 'w') as f:
            json.dump(result, f, indent=2, default=str)
    else:
        print("C轨：数据不足，跳过")