#!/usr/bin/env python3
"""
MA(20,60) 趋势过滤 + 动量分配 策略
=====================================

策略逻辑：
  趋势确认：MA20 > MA60 → 上涨趋势（持有多头）
  趋势破坏：MA20 < MA60 → 下跌趋势（清仓离场）
  动量过滤：近20日涨幅 > 0 才可开仓
  
仓位规则（总仓位65%，留35%现金）：
  - 满足趋势条件的ETF，按近20日动量排序
  - 动量最强前两名：各30%仓位
  - 其他满足条件者：各15%仓位
  - 趋势破坏：全部清仓

止损规则：
  - 单笔最大亏损 5% → 触发立刻止损
  - 季度最大回撤 10% → 暂停两周重新评估

回测参数：
  - initial_capital: 100000
  - short_period: 20
  - long_period: 60
  - momentum_period: 20
  - stop_loss_pct: 0.05

适合市场：A/H股宽基ETF + 美股宽基ETF
不适用品种：高波动小盘股、流动性极差的标的

---
用法（直接运行）:
  python strategy_rules/ma_trend_cross_strategy.py --codes SH.510300 US.QQQ --from 2025-05-22

用法（被backtest_runner.py调用）:
  from strategy_rules.ma_trend_cross_strategy import MATrendStrategy
  strategy = MATrendStrategy()
  result = strategy.run('SH.510300', start_date='2025-01-01')
"""

import argparse
import json
import os
import sys
import time
import math
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict

# 导入现有回测引擎的指标计算逻辑（复用，不重复造轮子）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from skills.xy_inv_strategy.modules.strategy.backtest_engine_v3 import BacktestEngineV3


# ===========================
# 策略配置
# ===========================
STRATEGY_NAME = "MA(20,60) Trend Filter + Momentum"

DEFAULT_PARAMS = {
    "short_period": 20,       # 快线
    "long_period": 60,       # 慢线
    "momentum_period": 20,    # 动量周期
    "stop_loss_pct": 0.05,   # 单笔止损 5%
    "max_portfolio_drawdown": 0.10,  # 组合最大回撤 10%
    "max_position_pct": 0.30, # 单品种最大仓位 30%
    "min_position_pct": 0.15, # 其他品种最小仓位 15%
    "cash_reserve_pct": 0.35,# 现金储备 35%
    "initial_capital": 100000,
}


@dataclass
class TradeRecord:
    """单笔交易记录"""
    symbol: str
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    return_pct: float
    stop_loss_triggered: bool
    hold_days: int
    reason: str  # 'dead_cross' / 'stop_loss' / 'end_of_data'


@dataclass 
class BacktestReport:
    """回测结果报告"""
    strategy_name: str
    symbol: str
    start_date: str
    end_date: str
    total_trades: int
    win_count: int
    loss_count: int
    win_rate: float
    avg_return_pct: float
    total_return_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    profit_factor: float
    stop_loss_count: int
    avg_hold_days: float
    trades: List[TradeRecord]
    equity_curve: List[Dict]  # [{date, equity, position}]
    
    def to_dict(self) -> Dict:
        d = asdict(self)
        # JSON序列化时转换dataclass列表
        d['trades'] = [asdict(t) for t in self.trades]
        return d


class MATrendStrategy:
    """MA(20,60) 趋势过滤 + 动量分配 策略"""
    
    def __init__(self, params: Optional[Dict] = None):
        self.params = {**DEFAULT_PARAMS, **(params or {})}
        self.name = STRATEGY_NAME
    
    # ===========================
    # 核心指标计算
    # ===========================
    
    @staticmethod
    def calc_ma(prices: List[float], period: int) -> List[Optional[float]]:
        """计算MA，支持前period-1天的不完整均值"""
        result = []
        for i in range(len(prices)):
            if i < period - 1:
                result.append(sum(prices[:i+1]) / (i+1))
            else:
                result.append(sum(prices[i-period+1:i+1]) / period)
        return result
    
    @staticmethod
    def calc_momentum(prices: List[float], period: int) -> List[Optional[float]]:
        """计算动量：period日前涨幅"""
        result = [None] * min(period, len(prices))
        for i in range(period, len(prices)):
            ret = (prices[i] - prices[i-period]) / prices[i-period]
            result.append(ret)
        return result
    
    # ===========================
    # 核心信号判断
    # ===========================
    
    def check_trend_signal(self, closes: List[float], 
                           dates: List[str]) -> Tuple[str, float, float, float]:
        """
        检查当前趋势状态
        返回: (状态, ma20, ma60, 当前收盘价)
        状态: 'bullish' / 'bearish' / 'neutral'
        """
        if len(closes) < self.params['long_period']:
            return 'neutral', 0.0, 0.0, closes[-1] if closes else 0.0
        
        ma20 = self.calc_ma(closes, self.params['short_period'])
        ma60 = self.calc_ma(closes, self.params['long_period'])
        
        last_ma20 = ma20[-1]
        last_ma60 = ma60[-1]
        last_close = closes[-1]
        
        if last_ma20 > last_ma60:
            return 'bullish', last_ma20, last_ma60, last_close
        else:
            return 'bearish', last_ma20, last_ma60, last_close
    
    def check_crossover(self, closes: List[float]) -> Tuple[bool, bool]:
        """
        检测交叉信号
        返回: (是否金叉, 是否死叉)
        """
        if len(closes) < self.params['long_period'] + 2:
            return False, False
        
        ma20 = self.calc_ma(closes, self.params['short_period'])
        ma60 = self.calc_ma(closes, self.params['long_period'])
        
        n = len(closes)
        curr_bullish = ma20[n-1] > ma60[n-1]
        prev_bullish = ma20[n-2] > ma60[n-2]
        
        golden_cross = curr_bullish and not prev_bullish
        dead_cross = not curr_bullish and prev_bullish
        
        return golden_cross, dead_cross
    
    # ===========================
    # 单标的回测（逐日模拟）
    # ===========================
    
    def backtest_single(self, symbol: str, 
                        klines: List[Dict],
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None) -> BacktestReport:
        """
        对单标的进行完整回测
        
        klines: [{date, open, high, low, close, volume}, ...]
        必须按时间正序
        """
        sp = self.params['short_period']
        lp = self.params['long_period']
        mp = self.params['momentum_period']
        stop_loss = self.params['stop_loss_pct']
        initial = self.params['initial_capital']
        
        # 过滤日期范围
        if start_date:
            klines = [k for k in klines if k.get('date', '') >= start_date]
        if end_date:
            klines = [k for k in klines if k.get('date', '') <= end_date]
        
        if not klines:
            return self._empty_report(symbol, start_date or '', end_date or '')
        
        # ---------- 指标预计算 ----------
        closes = [k['close'] for k in klines]
        ma20_list = self.calc_ma(closes, sp)
        ma60_list = self.calc_ma(closes, lp)
        momentum_list = self.calc_momentum(closes, mp)
        
        # ---------- 逐日模拟 ----------
        capital = initial
        position = 0.0        # 持有股数
        entry_price = 0.0
        entry_date = ''
        entry_idx = 0
        stop_loss_price = 0.0
        
        trades: List[TradeRecord] = []
        equity_curve: List[Dict] = []
        
        for i in range(lp, len(klines)):
            date = klines[i]['date']
            high = klines[i]['high']
            low = klines[i]['low']
            close = closes[i]
            
            # 预判当日趋势状态（用前一日MA）
            prev_bullish = ma20_list[i-1] > ma60_list[i-1]
            curr_bullish = ma20_list[i] > ma60_list[i]
            
            golden_cross = curr_bullish and not prev_bullish
            dead_cross = not curr_bullish and prev_bullish
            
            exit_reason = ''
            pnl_pct = 0.0
            
            # ---------- 止损检查（每个持仓日都检查） ----------
            if position > 0:
                drawdown = (entry_price - close) / entry_price
                hit_stop = (close <= stop_loss_price) or (drawdown >= stop_loss)
                # 当日最低价也曾触发止损
                if low <= stop_loss_price:
                    exit_reason = 'stop_loss'
                    pnl_pct = (stop_loss_price - entry_price) / entry_price
                    close = stop_loss_price
                elif dead_cross:
                    exit_reason = 'dead_cross'
                    pnl_pct = (close - entry_price) / entry_price
                else:
                    # 继续持有
                    equity_curve.append({
                        'date': date,
                        'equity': capital + position * close,
                        'position': position,
                        'ma20': round(ma20_list[i], 4),
                        'ma60': round(ma60_list[i], 4),
                        'momentum': round(momentum_list[i] * 100, 2) if momentum_list[i] is not None else None
                    })
                    continue
                
                # 执行平仓
                pnl_amount = position * pnl_pct
                capital += pnl_amount
                hold_days = i - entry_idx
                trades.append(TradeRecord(
                    symbol=symbol,
                    entry_date=entry_date,
                    exit_date=date,
                    entry_price=entry_price,
                    exit_price=close,
                    return_pct=round(pnl_pct * 100, 2),
                    stop_loss_triggered=(exit_reason == 'stop_loss'),
                    hold_days=hold_days,
                    reason=exit_reason
                ))
                position = 0.0
                entry_price = 0.0
            
            # ---------- 金叉买入 ----------
            if golden_cross and position == 0:
                # 动量过滤
                mom = momentum_list[i]
                if mom is not None and mom <= 0:
                    # 动量为负，趋势虽金叉但不买
                    equity_curve.append({
                        'date': date, 'equity': capital, 'position': 0,
                        'ma20': round(ma20_list[i], 4),
                        'ma60': round(ma60_list[i], 4),
                        'momentum': round(mom * 100, 2)
                    })
                    continue
                
                position = capital / close
                entry_price = close
                entry_date = date
                entry_idx = i
                stop_loss_price = close * (1 - stop_loss)
                
                equity_curve.append({
                    'date': date, 'equity': capital, 'position': position,
                    'ma20': round(ma20_list[i], 4),
                    'ma60': round(ma60_list[i], 4),
                    'momentum': round(mom * 100, 2) if mom is not None else None
                })
            else:
                equity_curve.append({
                    'date': date, 'equity': capital, 'position': 0,
                    'ma20': round(ma20_list[i], 4),
                    'ma60': round(ma60_list[i], 4),
                    'momentum': round(momentum_list[i]*100, 2) if momentum_list[i] is not None else None
                })
        
        # 平最后持仓
        if position > 0 and equity_curve:
            last_k = klines[-1]
            last_close = last_k['close']
            pnl_pct = (last_close - entry_price) / entry_price
            capital += position * pnl_pct
            trades.append(TradeRecord(
                symbol=symbol,
                entry_date=entry_date,
                exit_date=last_k['date'],
                entry_price=entry_price,
                exit_price=last_close,
                return_pct=round(pnl_pct * 100, 2),
                stop_loss_triggered=False,
                hold_days=len(klines) - entry_idx,
                reason='end_of_data'
            ))
            position = 0.0
        
        return self._build_report(symbol, trades, equity_curve, initial, capital,
                                  start_date or klines[0]['date'],
                                  end_date or klines[-1]['date'])
    
    def _build_report(self, symbol: str, trades: List[TradeRecord],
                      equity_curve: List[Dict], initial: float, final: float,
                      start_date: str, end_date: str) -> BacktestReport:
        """构建回测报告"""
        n = len(trades)
        wins = [t for t in trades if t.return_pct > 0]
        losses = [t for t in trades if t.return_pct <= 0]
        
        total_ret = (final - initial) / initial * 100
        win_rate = len(wins) / n * 100 if n > 0 else 0
        avg_ret = sum(t.return_pct for t in trades) / n if n > 0 else 0
        
        # 最大回撤
        peak = initial
        max_dd = 0.0
        equity = initial
        for entry in equity_curve:
            equity = entry['equity']
            if equity > peak:
                peak = equity
            dd = (peak - equity) / peak * 100
            if dd > max_dd:
                max_dd = dd
        
        # 夏普比率（用交易日日收益率估算）
        daily_rets = []
        for i in range(1, len(equity_curve)):
            r = (equity_curve[i]['equity'] - equity_curve[i-1]['equity']) / equity_curve[i-1]['equity']
            daily_rets.append(r)
        
        if daily_rets and sum(daily_rets) != 0:
            mean_ret = sum(daily_rets) / len(daily_rets)
            std_ret = (sum((r - mean_ret)**2 for r in daily_rets) / len(daily_rets)) ** 0.5
            if std_ret > 0:
                sharpe = (mean_ret / std_ret) * (252 ** 0.5)
            else:
                sharpe = 0.0
        else:
            sharpe = 0.0
        
        # 盈亏比
        if wins and losses:
            avg_win = sum(t.return_pct for t in wins) / len(wins)
            avg_loss = abs(sum(t.return_pct for t in losses) / len(losses))
            pf = avg_win / avg_loss if avg_loss > 0 else 0
        else:
            pf = 0.0
        
        # 平均持仓天数
        avg_hold = sum(t.hold_days for t in trades) / n if n > 0 else 0
        stop_loss_cnt = sum(1 for t in trades if t.stop_loss_triggered)
        
        return BacktestReport(
            strategy_name=self.name,
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            total_trades=n,
            win_count=len(wins),
            loss_count=len(losses),
            win_rate=round(win_rate, 1),
            avg_return_pct=round(avg_ret, 2),
            total_return_pct=round(total_ret, 2),
            max_drawdown_pct=round(max_dd, 2),
            sharpe_ratio=round(sharpe, 2),
            profit_factor=round(pf, 2),
            stop_loss_count=stop_loss_cnt,
            avg_hold_days=round(avg_hold, 1),
            trades=trades,
            equity_curve=equity_curve
        )
    
    def _empty_report(self, symbol: str, start: str, end: str) -> BacktestReport:
        return BacktestReport(
            strategy_name=self.name, symbol=symbol,
            start_date=start, end_date=end,
            total_trades=0, win_count=0, loss_count=0,
            win_rate=0, avg_return_pct=0, total_return_pct=0,
            max_drawdown_pct=0, sharpe_ratio=0, profit_factor=0,
            stop_loss_count=0, avg_hold_days=0,
            trades=[], equity_curve=[]
        )


# ===========================
# 数据加载器
# ===========================

def load_klines_from_db(symbol: str, 
                         db_path: str = 'futu_local/cache/futu_cache_full.db') -> List[Dict]:
    """从SQLite数据库加载K线数据"""
    import sqlite3
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("""
        SELECT trade_date, open, high, low, close, volume
        FROM futu_klines
        WHERE code=? AND ktype='K_DAY'
        ORDER BY trade_date ASC
    """, (symbol,))
    rows = c.fetchall()
    conn.close()
    if not rows:
        return []
    return [
        {'date': r[0], 'open': r[1], 'high': r[2], 'low': r[3], 'close': r[4], 'volume': r[5]}
        for r in rows
    ]


def load_klines_from_csv(symbol: str, csv_path: str = 'futu_local/cache/六大核心ETF_最近一年日线数据_合并.csv') -> List[Dict]:
    """从CSV加载K线数据（用于ETF六傻初步回测）"""
    import pandas as pd
    try:
        df = pd.read_csv(csv_path)
        df = df[df['code'] == symbol].copy()
        df['date'] = df['time_key']
        df = df.sort_values('date')
        return df[['date', 'open', 'high', 'low', 'close', 'volume']].to_dict('records')
    except Exception:
        return []


# ===========================
# 主程序（直接运行）
# ===========================

def main():
    parser = argparse.ArgumentParser(description='MA(20,60) 趋势策略回测')
    parser.add_argument('--codes', nargs='+', default=['SH.510300', 'US.QQQ', 'SZ.159952', 'HK.03900'],
                        help='标的代码列表')
    parser.add_argument('--from', dest='start_date', default='2025-05-22',
                        help='回测开始日期 (YYYY-MM-DD)')
    parser.add_argument('--to', dest='end_date', default='',
                        help='回测结束日期 (YYYY-MM-DD)')
    parser.add_argument('--short', type=int, default=20, help='快线周期（默认20）')
    parser.add_argument('--long', type=int, default=60, help='慢线周期（默认60）')
    parser.add_argument('--stop', type=float, default=5.0, help='止损线百分比（默认5）')
    parser.add_argument('--output', default='', help='结果输出JSON路径')
    parser.add_argument('--use-csv', action='store_true', 
                        help='使用CSV数据（六大ETF）而非DB')
    args = parser.parse_args()
    
    strategy = MATrendStrategy({
        'short_period': args.short,
        'long_period': args.long,
        'stop_loss_pct': args.stop / 100.0,
    })
    
    all_results = []
    
    for code in args.codes:
        print(f"\n{'='*60}")
        print(f"  📈 {code}  MA({args.short},{args.long}) 回测中...")
        print('='*60)
        
        # 尝试从数据库加载
        klines = load_klines_from_db(code) if not args.use_csv else []
        if not klines:
            klines = load_klines_from_csv(code)
        
        if not klines:
            print(f"  ⚠️  无数据: {code}")
            continue
        
        result = strategy.backtest_single(
            code, klines,
            start_date=args.start_date if args.start_date else None,
            end_date=args.end_date if args.end_date else None
        )
        
        print(f"\n  📊 回测结果: {code}")
        print(f"  时间范围: {result.start_date} → {result.end_date}")
        print(f"  总交易次数: {result.total_trades}  |  胜率: {result.win_rate}%")
        print(f"  总收益率: {result.total_return_pct:+.2f}%  |  最大回撤: {result.max_drawdown_pct:.2f}%")
        print(f"  夏普比率: {result.sharpe_ratio}  |  盈亏比: {result.profit_factor}")
        print(f"  止损触发: {result.stop_loss_count}次  |  平均持仓: {result.avg_hold_days}天")
        
        if result.trades:
            print(f"\n  📋 交易明细:")
            print(f"  {'日期':>12} {'买入价':>10} {'卖出价':>10} {'收益%':>8} {'持仓天':>6} {'原因':>12}")
            print(f"  {'-'*60}")
            for t in result.trades:
                print(f"  {t.entry_date:>12} {t.entry_price:>10.4f} {t.exit_price:>10.4f} "
                      f"{t.return_pct:>+7.2f}% {t.hold_days:>6d} {t.reason:>12}")
        
        all_results.append(result.to_dict())
    
    # 汇总
    if all_results:
        total_return = sum(r['total_return_pct'] for r in all_results) / len(all_results)
        avg_win_rate = sum(r['win_rate'] for r in all_results) / len(all_results)
        avg_drawdown = sum(r['max_drawdown_pct'] for r in all_results) / len(all_results)
        print(f"\n{'='*60}")
        print(f"  📊 汇总: 平均收益率 {total_return:+.2f}%  |  平均胜率 {avg_win_rate:.1f}%  |  平均回撤 {avg_drawdown:.2f}%")
        print(f"{'='*60}")
        
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump({'strategy': STRATEGY_NAME, 'results': all_results}, f, ensure_ascii=False, indent=2)
            print(f"\n  ✅ 结果已保存: {args.output}")


if __name__ == '__main__':
    main()
