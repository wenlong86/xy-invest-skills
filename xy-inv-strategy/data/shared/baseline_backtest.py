#!/usr/bin/env python3
"""
三轨策略 · 可执行版本
A轨满仓 / B轨动态仓位 / C轨保守止损
独立实现，数据源：hermes DB（15只港股）
"""
import math
import json
import sqlite3
import os
from datetime import datetime

DB_PATH = '/home/ubuntu/xy-investment-brain/skills/xy-inv-market-data/data/hermes/investment_brain.db'
START_DATE = '2015-01-01'
END_DATE = '2026-05-29'
INITIAL = 1_000_000

DB_CODES = ['HK.00002','HK.00005','HK.00010','HK.00939','HK.01177','HK.01193',
            'HK.01109','HK.00966','HK.00291','HK.00017','HK.00658','HK.00001',
            'HK.00772','HK.00788','HK.01024']

# ── 数据加载 ──────────────────────────────────────────────────────────────

def load_data(codes):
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
        results[code] = {
            'date': [r[0] for r in rows],
            'close': [float(r[1]) for r in rows]
        }
    conn.close()
    return results

# ── 技术指标 ──────────────────────────────────────────────────────────

def MA(prices, n):
    out = []
    for i in range(len(prices)):
        out.append(None if i < n-1 else sum(prices[i-n+1:i+1]) / n)
    return out

def momentum(prices, n):
    out = []
    for i in range(len(prices)):
        out.append(None if i < n else (prices[i]-prices[i-n])/prices[i-n]*100)
    return out

def EMA(arr, n):
    k = 2/(n+1)
    out = [arr[0]]
    for v in arr[1:]:
        out.append(out[-1]*(1-k) + v*k)
    return out

def MACD(prices, fast=12, slow=26, signal=9):
    ef = EMA(prices, fast)
    es = EMA(prices, slow)
    dif = [f-s for f,s in zip(ef,es)]
    dea = EMA(dif, signal)
    hist = [(d-de)*2 for d,de in zip(dif,dea)]
    return dif, dea, hist

def RSI(prices, n=14):
    out = []
    for i in range(len(prices)):
        if i < n:
            out.append(None); continue
        gains, losses = [], []
        for j in range(i-n+1, i+1):
            d = prices[j]-prices[j-1]
            (gains if d>0 else losses).append(abs(d))
        ag = sum(gains)/n or 0
        al = sum(losses)/n or 0
        out.append(100 if al==0 else 100-100/(1+ag/al))
    return out

def Bollinger(prices, n=20, k=2):
    out = []
    for i in range(len(prices)):
        if i < n-1:
            out.append((None,None,None)); continue
        seg = prices[i-n+1:i+1]
        mb = sum(seg)/n
        sd = (sum((x-mb)**2 for x in seg)/n)**0.5
        out.append((mb, mb+k*sd, mb-k*sd))
    return out

# ── 信号判断 ──────────────────────────────────────────────────────────

def gold_cross(ma20, ma60, i):
    return (i>=1 and ma20[i] is not None and ma60[i] is not None
            and ma20[i]>ma60[i] and ma20[i-1]<=ma60[i-1])

def dead_cross(ma20, ma60, i):
    return (i>=1 and ma20[i] is not None and ma60[i] is not None
            and ma20[i]<ma60[i] and ma20[i-1]>=ma60[i-1])

def ma多头排列(ma5, ma10, ma20, ma60, i):
    return all(x[i] is not None for x in [ma5,ma10,ma20,ma60]) and \
           ma5[i]>ma10[i]>ma20[i]>ma60[i]

def 大盘评分(closes, i):
    """返回0-100分趋势评分"""
    if i < 60: return 0
    ma5  = MA(closes, 5)
    ma10 = MA(closes, 10)
    ma20 = MA(closes, 20)
    ma60 = MA(closes, 60)
    score = 0
    if ma20[i] is not None and ma60[i] is not None and ma20[i]>ma60[i]:
        score += 30
    dif,_,_ = MACD(closes)
    if dif[i] is not None and dif[i]>0:
        score += 20
    if ma多头排列(ma5,ma10,ma20,ma60,i):
        score += 20
    if all(x[i] is not None for x in [ma5,ma10,ma20,ma60]):
        if closes[i]>ma5[i]>ma10[i]>ma20[i]>ma60[i]:
            score += 15
    mom = momentum(closes, 20)
    if mom[i] is not None and mom[i]>0:
        score += 15
    return score

def 评分转仓位(score, track):
    if track == 'B':
        return [0,0,0.3,0.5,0.8,1.0][min(score//16, 5)]
    else:  # C轨保守：永远不满仓
        return [0,0,0.2,0.4,0.6,0.8][min(score//16, 5)]

# ── 主回测函数 ────────────────────────────────────────────────────────

def backtest(track, codes, data,
            short_n=20, long_n=60, mom_n=20,
            max_pos=5, stop_loss=0.05, partial_stop=None):
    """
    track: 'A'（满仓）/ 'B'（动态仓位）/ 'C'（保守止损）
    """
    loaded = list(data.keys())
    common = set(data[loaded[0]]['date'])
    for c in loaded[1:]:
        common &= set(data[c]['date'])
    dates = sorted(common)
    n = len(dates)
    warm = long_n + mom_n + 5
    if n < warm:
        return None

    d2i = {d:i for i,d in enumerate(dates)}
    hsi = data.get('HK.00001', data[loaded[0]])  # 大盘用恒指或第一只

    # 预计算所有指标
    ind = {}
    for c in loaded:
        cl = data[c]['close']
        ind[c] = {
            'ma20':  MA(cl, short_n),
            'ma60':  MA(cl, long_n),
            'ma5':   MA(cl, 5),
            'ma10':  MA(cl, 10),
            'mom':   momentum(cl, mom_n),
            'rsi':   RSI(cl, 14),
            'macd_hist': MACD(cl)[2],
            'bb':    Bollinger(cl, 20, 2),
        }

    eq_curve = {}
    pos = {}     # code -> {shares, avg_cost}
    cash = INITIAL
    trades = []
    peak = INITIAL
    max_dd = 0

    for i, date in enumerate(dates):
        if i < warm:
            continue

        # 结算持仓
        pv = sum(pos[c]['shares']*data[c]['close'][d2i[date]]
                for c in pos if c in data
                if d2i.get(date) is not None and d2i[date]<len(data[c]['close']))
        equity = cash + pv
        if equity > peak: peak = equity
        dd = (peak-equity)/peak*100
        if dd > max_dd: max_dd = dd
        eq_curve[date] = equity

        # 大盘评分→目标仓位
        hsi_closes = hsi['close']
        score = 大盘评分(hsi_closes, i)
        target_pct = (1.0 if track=='A' else 评分转仓位(score, track))
        target_pv = equity * target_pct

        # 止损检查
        for c, p in list(pos.items()):
            if c not in data: continue
            di = d2i.get(date)
            if di is None or di >= len(data[c]['close']): continue
            price = data[c]['close'][di]
            pnl = (price-p['avg_cost'])/p['avg_cost']
            # 部分止损（仅C轨）
            if partial_stop and pnl <= -partial_stop and pnl > -stop_loss:
                sell = p['shares']//2
                if sell > 0:
                    cash += sell*price
                    p['shares'] -= sell
                    trades.append({'date':date,'symbol':c,'dir':'SELL',
                        'price':price,'shares':sell,'pnl_pct':pnl*100,
                        'reason':'partial_stop'})
            elif pnl <= -stop_loss:
                pos2 = pos.pop(c)
                cash += pos2['shares']*price
                trades.append({'date':date,'symbol':c,'dir':'SELL',
                    'price':price,'shares':pos2['shares'],
                    'pnl_pct':(price-pos2['avg_cost'])/pos2['avg_cost']*100,
                    'reason':'stop_loss'})

        # 死叉检查
        for c in list(pos.keys()):
            if c not in data: continue
            di = d2i.get(date)
            if di is None or di >= len(ind[c]['ma20']): continue
            if dead_cross(ind[c]['ma20'], ind[c]['ma60'], di):
                p = pos.pop(c)
                price = data[c]['close'][di]
                cash += p['shares']*price
                trades.append({'date':date,'symbol':c,'dir':'SELL',
                    'price':price,'shares':p['shares'],
                    'pnl_pct':(price-p['avg_cost'])/p['avg_cost']*100,
                    'reason':'dead_cross'})

        # 再平衡（降仓）
        cur_pv = sum(pos[c]['shares']*data[c]['close'][d2i[date]]
                    for c in pos if c in data
                    if d2i.get(date) is not None and d2i[date]<len(data[c]['close']))
        if cur_pv > target_pv*1.1 and len(pos) > 0:
            sells = sorted([
                (c, pos[c], data[c]['close'][d2i[date]],
                 (data[c]['close'][d2i[date]]-pos[c]['avg_cost'])/pos[c]['avg_cost'])
                for c in pos if c in data and d2i.get(date) is not None
                and d2i[date]<len(data[c]['close'])
            ], key=lambda x: x[3])  # 按浮亏最差先卖
            for c, p, price, pnl in sells:
                if cur_pv <= target_pv or len(pos) <= 1:
                    break
                p2 = pos.pop(c)
                cash += p2['shares']*price
                cur_pv -= p2['shares']*price
                trades.append({'date':date,'symbol':c,'dir':'SELL',
                    'price':price,'shares':p2['shares'],
                    'pnl_pct':(price-p2['avg_cost'])/p2['avg_cost']*100,
                    'reason':f'rebalance(score={score})'})

        # 买入
        buy_budget = target_pv - sum(pos[c]['shares']*data[c]['close'][d2i[date]]
                                      for c in pos if c in data
                                      if d2i.get(date) is not None and d2i[date]<len(data[c]['close']))
        if buy_budget > 0:
            signals = []
            for c in loaded:
                if c in pos: continue
                di = d2i.get(date)
                if di is None or di >= len(ind[c]['ma20']): continue
                # baseline买入：MA20>MA60金叉 + 动量>0
                if gold_cross(ind[c]['ma20'], ind[c]['ma60'], di):
                    m = ind[c]['mom'][di]
                    if m is not None and m > 0:
                        signals.append((c, m))
            signals.sort(key=lambda x: -x[1])
            slots = max_pos - len(pos)
            for c, m in signals[:slots]:
                if c in pos: continue
                di = d2i.get(date)
                if di is None: continue
                price = data[c]['close'][di]
                alloc = buy_budget/slots if slots > 0 else 0
                shares = math.floor(alloc/price)
                if shares <= 0: continue
                cost = shares*price
                cash -= cost
                pos[c] = {'shares':shares,'avg_cost':price,'entry_date':date}
                trades.append({'date':date,'symbol':c,'dir':'BUY',
                    'price':price,'shares':shares,'pnl_pct':0,
                    'reason':f'gold_cross(mom={m:.2f})'})

    # 最终清仓
    fd = dates[-1]
    fdi = d2i.get(fd)
    for c, p in list(pos.items()):
        if c in data and fdi is not None and fdi < len(data[c]['close']):
            price = data[c]['close'][fdi]
            cash += p['shares']*price
            trades.append({'date':fd,'symbol':c,'dir':'SELL',
                'price':price,'shares':p['shares'],
                'pnl_pct':(price-p['avg_cost'])/p['avg_cost']*100,
                'reason':'final_liquidation'})
    pos.clear()

    total_ret = (cash-INITIAL)/INITIAL*100
    years = (datetime.strptime(fd,'%Y-%m-%d') -
             datetime.strptime(dates[0],'%Y-%m-%d')).days/365
    cagr = ((cash/INITIAL)**(1/years)-1)*100 if years>0 else 0

    sells = [t for t in trades if t['dir']=='SELL' and t['reason']!='final_liquidation']
    win_rate = sum(1 for t in sells if t['pnl_pct']>0)/len(sells)*100 if sells else 0

    return {
        'track': track,
        'initial': INITIAL,
        'final': cash,
        'total_return': total_ret,
        'cagr': cagr,
        'max_drawdown': max_dd,
        'win_rate': win_rate,
        'buy_trades': sum(1 for t in trades if t['dir']=='BUY'),
        'sell_trades': len(sells),
        'parameters': {
            'short_period': short_n,
            'long_period': long_n,
            'momentum_period': mom_n,
            'stop_loss_pct': stop_loss,
            'partial_stop_pct': partial_stop,
            'max_positions': max_pos,
        }
    }


# ── 主程序 ────────────────────────────────────────────────────────────

def main():
    print("加载数据...")
    data = load_data(DB_CODES)
    print(f"加载: {len(data)}只  {[c for c in data.keys()][:5]}")

    tracks = [
        ('A', {'max_pos':5,  'stop_loss':0.05, 'partial_stop':None}),
        ('B', {'max_pos':5,  'stop_loss':0.05, 'partial_stop':None}),
        ('C', {'max_pos':3,  'stop_loss':0.05, 'partial_stop':0.03}),
    ]

    results = []
    for name, cfg in tracks:
        r = backtest(name, DB_CODES, data,
                    max_pos=cfg['max_pos'],
                    stop_loss=cfg['stop_loss'],
                    partial_stop=cfg['partial_stop'])
        if r:
            results.append(r)
            print(f"  {name}轨: 总{r['total_return']:.2f}% "
                  f"年化{r['cagr']:.2f}% 回撤{r['max_drawdown']:.2f}% "
                  f"胜率{r['win_rate']:.1f}% 交易{r['buy_trades']}笔")

    # 保存
    out = '/home/ubuntu/xy-investment-brain/strategy_tracks/baseline_results.json'
    with open(out, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\n结果保存: {out}")
    return results


if __name__ == '__main__':
    main()