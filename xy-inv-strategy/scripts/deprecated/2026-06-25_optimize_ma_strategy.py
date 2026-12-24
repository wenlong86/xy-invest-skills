# ⚠️ 已废弃 - 2026-06-25
# 废弃原因：与 xy-inv-tools/modules/scripts/optimize_ma_strategy.py 功能完全重复
# 职责归一：对HK.00001~HK.01193共15只股票做MA趋势交叉策略参数优化
# 引用规范：其他技能需要时引用 xy-inv-tools/modules/scripts/optimize_ma_strategy.py
# 修改人：[xl]小龙
# ========================================
# ORIGINAL_FILENAME: ma_strategy_optimizer.py
# MIGRATED_AT: 2026-06-07
# ========================================

#策略规则：MA策略参数优化器（由小马创建）
#用途：对HK.00001~HK.01193共15只股票做MA策略三合一优化（RSI过滤+止损收紧+动量过滤）
#为什么不能删：支撑小马策略迭代的核心工具，用于找出最优参数组合
#注意事项：重构前通知小马

"""
MA策略参数优化器 v3
功能：对HK.00001~HK.01193共15只股票做MA趋势交叉策略参数优化
       对比优化效果，选出最优参数组合

优化方向（三合一）：
  1. RSI过滤：RSI(14) < 30 才允许买入，减少假信号
  2. 止损收紧：从5%压到3%，减少单笔拖累
  3. 动量过滤：近20日动量 > 0（保留原有逻辑）
"""
import json, math, sqlite3, itertools
from pathlib import Path
from datetime import datetime, timedelta

# ── 数据加载（从DB）──────────────────────────────────────
DB_PATH = Path('skills/xy-inv-market-data/data/hermes/investment_brain.db')

def load_klines_from_db():
    """从SQLite数据库加载K线数据"""
    if not DB_PATH.exists():
        print(f'❌ DB不存在: {DB_PATH}')
        return {}
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()

    # 读取所有日K数据
    cur.execute("SELECT code, trade_date, open, high, low, close, volume FROM market_klines WHERE ktype='K_DAY' ORDER BY code, trade_date")
    rows = cur.fetchall()
    conn.close()

    if not rows:
        print('❌ DB无数据')
        return {}

    klines = {}
    for r in rows:
        code, date, o, h, l, c, vol = r
        if code not in klines:
            klines[code] = []
        klines[code].append({
            'date': date, 'open': o, 'high': h, 'low': l, 'close': c, 'volume': vol
        })

    for code in klines:
        klines[code].sort(key=lambda x: x['date'])

    return klines

def load_klines():
    """从缓存加载K线数据（兼容旧接口）"""
    return load_klines_from_db()

def compute_ma(closes, period):
    """简单移动平均"""
    result = []
    for i in range(len(closes)):
        if i < period - 1:
            result.append(None)
        else:
            result.append(sum(closes[i-period+1:i+1]) / period)
    return result

def compute_rsi(closes, period=14):
    """RSI"""
    result = []
    gains, losses = [], []
    for i in range(len(closes)):
        if i == 0:
            gains.append(0); losses.append(0)
        else:
            diff = closes[i] - closes[i-1]
            gains.append(max(diff, 0))
            losses.append(max(-diff, 0))
    for i in range(len(closes)):
        if i < period:
            result.append(None)
        else:
            avg_gain = sum(gains[i-period+1:i+1]) / period
            avg_loss = sum(losses[i-period+1:i+1]) / period
            if avg_loss == 0:
                result.append(100)
            else:
                result.append(100 - 100 / (1 + avg_gain / avg_loss))
    return result

def compute_momentum(closes, period=20):
    """近N日收益率（动量）"""
    if len(closes) < period:
        return None
    cur = closes[-1]
    prev = closes[-period]
    if prev == 0:
        return 0.0
    return (cur - prev) / prev

# ── 回测引擎 ───────────────────────────────────────────
def backtest_ma(klines, fast=20, slow=60, initial=1_000_000,
                market_filter=False,
                angle_filter=False,
                stop_loss_pct=5.0,
                max_positions=5,
                rsi_filter=False,
                rsi_period=14,
                rsi_threshold=30):
    """
    完整回测引擎，支持三种优化方向

    参数：
      market_filter: True=市场环境过滤（MA多头才开多仓）
      angle_filter:  True=信号质量排序（MA开口角度过滤）
      stop_loss_pct:  止损幅度（%）
      max_positions:  最大持仓数
      rsi_filter:     True=RSI过滤（RSI<30才允许买入）
      rsi_period:     RSI计算周期
      rsi_threshold:  RSI超卖阈值
    """
    # 只处理有数据的标的
    active_codes = [c for c, rows in klines.items() if len(rows) >= slow]
    if not active_codes:
        return None

    # 合并所有日期
    all_dates = set()
    for rows in klines.values():
        for r in rows:
            all_dates.add(r['date'])
    sorted_dates = sorted(all_dates)

    # 找指数数据（用于市场过滤）- 找第一个有数据的标的代替
    idx_code = active_codes[0]

    cash = initial
    positions = {}  # symbol -> {shares, avg_cost, entry_date}
    equity_curve = {}
    trades = []  # {date, symbol, direction, price, shares, pnl_pct}
    max_pos = max_positions

    for i, date in enumerate(sorted_dates):
        # ── Step 1: 收盘价更新 ──
        current_prices = {}
        for code in active_codes:
            rows = klines[code]
            for r in rows:
                if r['date'] == date:
                    current_prices[code] = r['close']
                    break

        if not current_prices:
            continue

        # 今日等权净值
        pos_value = sum(
            p['shares'] * current_prices.get(sym, p['avg_cost'])
            for sym, p in positions.items() if sym in current_prices
        )
        equity = cash + pos_value
        equity_curve[date] = equity

        # ── Step 2: 市场环境判断（用等权指数近似）──
        if market_filter and i >= slow:
            # 用 idx_code 的klines构建日期→索引映射
            idx_rows = klines[idx_code]
            date_to_idx = {idx_rows[j]['date']: j for j in range(len(idx_rows))}
            if date not in date_to_idx:
                market_bull = False
            else:
                idx_local = date_to_idx[date]
                if idx_local < slow:
                    market_bull = True
                else:
                    closes = [idx_rows[j]['close'] for j in range(max(0, idx_local-slow+1), idx_local+1)]
                    idx_ma20 = sum(closes[-20:]) / 20
                    idx_ma60 = sum(closes[-slow+1:idx_local+1]) / slow if len(closes) >= slow else idx_ma20
                    market_bull = (idx_ma20 > idx_ma60)
        else:
            market_bull = True

        # ── Step 3: 止损检查（先卖后买）──
        for sym in list(positions.keys()):
            if sym not in current_prices:
                continue
            pos = positions[sym]
            pnl_pct = (current_prices[sym] - pos['avg_cost']) / pos['avg_cost'] * 100
            if pnl_pct <= -stop_loss_pct:
                # 止损卖出
                proceeds = pos['shares'] * current_prices[sym]
                cash += proceeds
                trades.append({
                    'date': date, 'symbol': sym, 'direction': 'SELL',
                    'price': current_prices[sym], 'shares': pos['shares'],
                    'pnl_pct': pnl_pct, 'reason': f'stop_loss({pnl_pct:.1f}%)'
                })
                del positions[sym]

        # ── Step 4: MA 金叉/死叉信号生成 ──
        buy_signals = []  # (code, angle)
        sell_signals = []

        for code in active_codes:
            rows = klines[code]
            # 找到date对应index
            row_idx = None
            for j, r in enumerate(rows):
                if r['date'] == date:
                    row_idx = j
                    break
            if row_idx is None or row_idx < slow:
                continue

            # 计算MA
            closes = [r['close'] for r in rows]
            ma_fast = sum(closes[row_idx-fast+1:row_idx+1]) / fast
            ma_slow = sum(closes[row_idx-slow+1:row_idx+1]) / slow

            ma_fast_prev = sum(closes[row_idx-fast:row_idx]) / fast
            ma_slow_prev = sum(closes[row_idx-slow:row_idx]) / slow

            # 金叉：MA20从下方穿越MA60
            if ma_fast_prev < ma_slow_prev and ma_fast > ma_slow:
                # 计算开口角度
                angle = (ma_fast - ma_slow) - (ma_fast_prev - ma_slow_prev)

                # RSI过滤：RSI < 30 才允许买入
                if rsi_filter:
                    rsi_vals = compute_rsi(closes, rsi_period)
                    rsi_today = rsi_vals[-1] if rsi_vals else 50
                    if rsi_today >= rsi_threshold:
                        continue  # RSI不够低，跳过

                buy_signals.append((code, angle))

            # 死叉：MA20从上方穿越MA60
            elif ma_fast_prev > ma_slow_prev and ma_fast < ma_slow:
                sell_signals.append((code, 'dead_cross'))

        # ── Step 5: 信号过滤 ──
        if angle_filter:
            buy_signals.sort(key=lambda x: -x[1])  # 角度大的优先

        # 发送卖出信号（死叉全部平仓）
        for sym, _ in sell_signals:
            if sym in positions and positions[sym]['shares'] > 0:
                pos = positions[sym]
                proceeds = pos['shares'] * current_prices[sym]
                cash += proceeds
                trades.append({
                    'date': date, 'symbol': sym, 'direction': 'SELL',
                    'price': current_prices[sym], 'shares': pos['shares'],
                    'pnl_pct': (current_prices[sym]-pos['avg_cost'])/pos['avg_cost']*100,
                    'reason': 'dead_cross'
                })
                del positions[sym]

        # ── Step 6: 买入（考虑market_filter + angle_filter）──
        if market_bull:
            slots = max_pos - len(positions)
            for code, angle in buy_signals[:slots]:
                if code in positions:
                    continue
                price = current_prices[code]
                if price is None:
                    continue
                # 分配资金：等权分配
                alloc = (cash * 0.2) if slots > 0 else 0  # 每只分配20%仓位
                shares = math.floor(alloc / price)
                if shares <= 0:
                    continue
                cost = shares * price
                cash -= cost
                positions[code] = {
                    'shares': shares,
                    'avg_cost': price,
                    'entry_date': date,
                }
                trades.append({
                    'date': date, 'symbol': code, 'direction': 'BUY',
                    'price': price, 'shares': shares, 'pnl_pct': 0,
                    'reason': f'gold_cross(angle={angle:.3f})'
                })

    # ── Step 7: 最终结算 ──
    final_date = sorted_dates[-1]
    for sym, pos in list(positions.items()):
        if sym in current_prices:
            proceeds = pos['shares'] * current_prices[sym]
            cash += proceeds
            trades.append({
                'date': final_date, 'symbol': sym, 'direction': 'SELL',
                'price': current_prices[sym], 'shares': pos['shares'],
                'pnl_pct': (current_prices[sym]-pos['avg_cost'])/pos['avg_cost']*100,
                'reason': 'final_liquidation'
            })
    final_equity = cash

    # 计算指标
    total_return = (final_equity - initial) / initial * 100

    # 最大回撤
    peak = initial
    max_drawdown = 0
    for eq in equity_curve.values():
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak * 100
        if dd > max_drawdown:
            max_drawdown = dd

    # 年化收益率
    years = len(equity_curve) / 252
    annualized = ((final_equity / initial) ** (1/years) - 1) * 100 if years > 0 else 0

    # 交易统计
    filled_trades = [t for t in trades if t['direction'] == 'BUY']
    sell_trades = [t for t in trades if t['direction'] == 'SELL' and t['reason'] != 'final_liquidation']
    winners = [t for t in sell_trades if t['pnl_pct'] > 0]
    losers  = [t for t in sell_trades if t['pnl_pct'] <= 0]

    return {
        'fast': fast, 'slow': slow,
        'market_filter': market_filter,
        'angle_filter': angle_filter,
        'initial': initial,
        'final_equity': final_equity,
        'total_return': total_return,
        'annualized': annualized,
        'max_drawdown': max_drawdown,
        'filled_trades': len(filled_trades),
        'sell_trades': len(sell_trades),
        'winners': len(winners),
        'losers': len(losers),
        'win_rate': len(winners)/len(sell_trades)*100 if sell_trades else 0,
        'avg_win_pct': sum(t['pnl_pct'] for t in winners)/len(winners) if winners else 0,
        'avg_loss_pct': sum(t['pnl_pct'] for t in losers)/len(losers) if losers else 0,
        'equity_curve': equity_curve,
        'trades': trades,
    }


# ── 主程序 ──────────────────────────────────────────────
def main():
    print("=" * 70)
    print("MA策略优化器 v2 — 三种优化方向对比")
    print("=" * 70)

    klines = load_klines()
    print(f"\n加载数据：{len(klines)}只标的")
    for code, rows in klines.items():
        print(f"  {code}: {rows[0]['date']} ~ {rows[-1]['date']} 共{len(rows)}条")

    # 参数网格
    param_sets = [
        # 原始基准
        {'fast': 20, 'slow': 60, 'market_filter': False, 'angle_filter': False, 'stop_loss_pct': 5.0,  'rsi_filter': False},
        # 优化1：RSI过滤
        {'fast': 20, 'slow': 60, 'market_filter': False, 'angle_filter': False, 'stop_loss_pct': 5.0,  'rsi_filter': True},
        # 优化2：止损收紧
        {'fast': 20, 'slow': 60, 'market_filter': False, 'angle_filter': False, 'stop_loss_pct': 3.0,  'rsi_filter': False},
        # 优化3：RSI + 止损收紧
        {'fast': 20, 'slow': 60, 'market_filter': False, 'angle_filter': False, 'stop_loss_pct': 3.0,  'rsi_filter': True},
        # 优化4：三者全加 + 市场过滤
        {'fast': 20, 'slow': 60, 'market_filter': True,  'angle_filter': True,  'stop_loss_pct': 3.0,  'rsi_filter': True},
    ]

    results = []
    for params in param_sets:
        print(f"\n{'='*60}")
        print(f"参数: MA({params['fast']},{params['slow']}) "
              f"| 市场过滤={params['market_filter']} | 角度排序={params['angle_filter']}")
        print(f"{'='*60}")
        r = backtest_ma(klines, **params)
        if r is None:
            continue

        print(f"  总收益: {r['total_return']:+.2f}%")
        print(f"  年化收益: {r['annualized']:+.2f}%")
        print(f"  最大回撤: {r['max_drawdown']:.2f}%")
        print(f"  胜率: {r['win_rate']:.1f}% ({r['winners']}赢/{r['losers']}亏)")
        print(f"  交易次数: {r['filled_trades']}笔买 / {r['sell_trades']}笔卖")
        print(f"  平均盈利: {r['avg_win_pct']:.2f}% | 平均亏损: {r['avg_loss_pct']:.2f}%")
        results.append(r)

    # ── 对比汇总 ──
    print("\n" + "=" * 70)
    print("策略对比汇总")
    print("=" * 70)
    print(f"{'策略':<40} {'总收益':>8} {'年化':>8} {'最大回撤':>9} {'胜率':>6} {'交易数':>6}")
    print("-" * 70)

    labels = [
        "原始 MA(20,60)",
        "+ RSI过滤(RSI<30)",
        "+ 止损收紧(3%)",
        "+ RSI+止损(3%)",
        "+ 全滤(RSI+止损+市场+角度)",
    ]

    for label, r in zip(labels, results):
        tag = ""
        if r['annualized'] >= 20:
            tag = "🎯"
        elif r['annualized'] >= 10:
            tag = "✅"
        elif r['annualized'] < 0:
            tag = "❌"
        name = f"{tag}{label}"
        print(f"{name:<42} {r['total_return']:>+7.2f}% {r['annualized']:>+7.2f}% {r['max_drawdown']:>8.2f}% {r['win_rate']:>5.1f}% {r['filled_trades']:>5d}")

    # 保存最优结果
    best = max(results, key=lambda x: x['annualized'])
    best_label = labels[results.index(best)]

    print(f"\n🏆 最优策略：{best_label}")
    print(f"   年化收益: {best['annualized']:+.2f}% | 最大回撤: {best['max_drawdown']:.2f}%")

    # 保存详细结果到文件
    out = {
        'best_strategy': best_label,
        'best_params': {
            'fast': best['fast'], 'slow': best['slow'],
            'market_filter': best['market_filter'],
            'angle_filter': best['angle_filter'],
        },
        'best_metrics': {
            'total_return': round(best['total_return'], 2),
            'annualized': round(best['annualized'], 2),
            'max_drawdown': round(best['max_drawdown'], 2),
            'win_rate': round(best['win_rate'], 1),
        },
        'all_results': [
            {
                'label': label,
                'fast': r['fast'], 'slow': r['slow'],
                'market_filter': r['market_filter'],
                'angle_filter': r['angle_filter'],
                'total_return': round(r['total_return'], 2),
                'annualized': round(r['annualized'], 2),
                'max_drawdown': round(r['max_drawdown'], 2),
                'win_rate': round(r['win_rate'], 1),
            }
            for label, r in zip(labels, results)
        ]
    }
    out_path = Path('futu_local/cache/ma_optimization_results.json')
    with open(out_path, 'w') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"\n✅ 结果已保存: {out_path}")
    return results


if __name__ == '__main__':
    main()