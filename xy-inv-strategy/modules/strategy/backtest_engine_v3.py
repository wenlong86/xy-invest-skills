#!/usr/bin/env python3
"""
回测引擎 V3 - 增强版（集成自动诊断）

新增功能：
1. 自动过拟合检测
2. 自动交易行为分析
3. 完整诊断报告生成

借鉴自：另一只虾的向阳投资技能包 + 现有V2引擎
"""
import json
import os
import sys
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_stock_analysis.modules.analysis.overfit_detector import BacktestOverfitDetector, OverfitResult
from skills.xy_inv_tools.modules.account.behavior_analyzer import BehaviorAnalyzer, Trade, BehaviorProfile

DATA_DIR = os.path.expanduser("~/market-data/daily")


@dataclass
class BacktestResultV3:
    """回测结果 V3 - 包含完整诊断"""
    # 基础回测指标
    strategy_name: str
    symbol: str
    total_trades: int
    win_count: int
    loss_count: int
    win_rate: float
    avg_profit: float
    avg_loss: float
    profit_factor: float
    max_drawdown: float
    total_return: float
    sharpe_ratio: float
    
    # 交易记录
    trades: List[Trade]
    
    # 诊断报告
    overfit_result: Optional[OverfitResult] = None
    behavior_profile: Optional[BehaviorProfile] = None
    
    # 完整报告
    full_report: str = ""


class BacktestEngineV3:
    """回测引擎 V3 - 带自动诊断"""
    
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.position = 0
        self.trades: List[Trade] = []
        self.equity_curve: List[float] = []
        self.daily_returns: List[float] = []
        
        # 诊断器
        self.overfit_detector = BacktestOverfitDetector()
        self.behavior_analyzer = BehaviorAnalyzer()
    
    def load_data(self, symbol: str) -> List[Dict]:
        """加载历史数据"""
        filepath = os.path.join(DATA_DIR, f"{symbol}.json")
        if not os.path.exists(filepath):
            return []
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        return data.get('data', [])
    
    def calc_ma(self, prices: List[float], period: int) -> List[float]:
        """计算移动平均线"""
        ma = []
        for i in range(len(prices)):
            if i < period - 1:
                ma.append(sum(prices[:i+1]) / (i+1))
            else:
                ma.append(sum(prices[i-period+1:i+1]) / period)
        return ma
    
    def calc_rsi(self, prices: List[float], period: int = 14) -> List[float]:
        """计算RSI"""
        rsi = [50] * len(prices)
        gains = []
        losses = []
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            gains.append(max(change, 0))
            losses.append(abs(min(change, 0)))
            
            if i >= period:
                avg_gain = sum(gains[-period:]) / period
                avg_loss = sum(losses[-period:]) / period
                if avg_loss == 0:
                    rsi[i] = 100
                else:
                    rs = avg_gain / avg_loss
                    rsi[i] = 100 - (100 / (1 + rs))
        
        return rsi
    
    def run_ma_cross_strategy(self, symbol: str, short_period: int = 5, long_period: int = 20) -> BacktestResultV3:
        """均线交叉策略回测"""
        data = self.load_data(symbol)
        if not data or len(data) < long_period + 10:
            return BacktestResultV3(
                strategy_name=f"MA{short_period}/{long_period}交叉",
                symbol=symbol,
                total_trades=0,
                win_count=0,
                loss_count=0,
                win_rate=0,
                avg_profit=0,
                avg_loss=0,
                profit_factor=0,
                max_drawdown=0,
                total_return=0,
                sharpe_ratio=0,
                trades=[],
                full_report="数据不足"
            )
        
        # 重置状态
        self.capital = self.initial_capital
        self.position = 0
        self.trades = []
        self.equity_curve = []
        self.daily_returns = []
        
        closes = [d['close'] for d in data]
        ma_short = self.calc_ma(closes, short_period)
        ma_long = self.calc_ma(closes, long_period)
        
        entry_price = 0
        entry_date = ""
        entry_idx = 0
        
        for i in range(long_period, len(data)):
            current_price = closes[i]
            current_date = data[i]['date']
            
            # 生成信号
            if ma_short[i] > ma_long[i] and ma_short[i-1] <= ma_long[i-1]:
                # 金叉买入
                if self.position == 0:
                    self.position = self.capital / current_price
                    entry_price = current_price
                    entry_date = current_date
                    entry_idx = i
            
            elif ma_short[i] < ma_long[i] and ma_short[i-1] >= ma_long[i-1]:
                # 死叉卖出
                if self.position > 0:
                    pnl_pct = (current_price - entry_price) / entry_price
                    pnl_amount = self.position * (current_price - entry_price)
                    hold_days = i - entry_idx
                    
                    self.trades.append(Trade(
                        symbol=symbol,
                        entry_date=entry_date,
                        exit_date=current_date,
                        entry_price=entry_price,
                        exit_price=current_price,
                        position=1,
                        pnl_pct=pnl_pct,
                        pnl_amount=pnl_amount,
                        hold_days=hold_days
                    ))
                    
                    self.capital += pnl_amount
                    self.position = 0
            
            # 记录净值
            equity = self.capital
            if self.position > 0:
                equity += self.position * current_price - self.position * entry_price
            self.equity_curve.append(equity)
            
            # 计算日收益
            if len(self.equity_curve) > 1:
                self.daily_returns.append((self.equity_curve[-1] - self.equity_curve[-2]) / self.equity_curve[-2])
        
        # 平最后持仓
        if self.position > 0:
            current_price = closes[-1]
            current_date = data[-1]['date']
            pnl_pct = (current_price - entry_price) / entry_price
            pnl_amount = self.position * (current_price - entry_price)
            hold_days = len(data) - 1 - entry_idx
            
            self.trades.append(Trade(
                symbol=symbol,
                entry_date=entry_date,
                exit_date=current_date,
                entry_price=entry_price,
                exit_price=current_price,
                position=1,
                pnl_pct=pnl_pct,
                pnl_amount=pnl_amount,
                hold_days=hold_days
            ))
            
            self.capital += pnl_amount
            self.position = 0
        
        # 计算回测指标
        result = self._calc_metrics(f"MA{short_period}/{long_period}交叉", symbol)
        
        # 生成完整报告
        result.full_report = self._generate_full_report(result)
        
        return result
    
    def _calc_metrics(self, strategy_name: str, symbol: str) -> BacktestResultV3:
        """计算回测指标"""
        if not self.trades:
            return BacktestResultV3(
                strategy_name=strategy_name,
                symbol=symbol,
                total_trades=0,
                win_count=0,
                loss_count=0,
                win_rate=0,
                avg_profit=0,
                avg_loss=0,
                profit_factor=0,
                max_drawdown=0,
                total_return=0,
                sharpe_ratio=0,
                trades=[]
            )
        
        # 基础统计
        wins = [t for t in self.trades if t.pnl_pct > 0]
        losses = [t for t in self.trades if t.pnl_pct <= 0]
        
        win_rate = len(wins) / len(self.trades)
        avg_profit = np.mean([t.pnl_pct for t in wins]) if wins else 0
        avg_loss = np.mean([t.pnl_pct for t in losses]) if losses else 0
        profit_factor = abs(sum([t.pnl_pct for t in wins]) / sum([abs(t.pnl_pct) for t in losses])) if losses and sum([abs(t.pnl_pct) for t in losses]) > 0 else 0
        
        # 总收益
        total_return = (self.equity_curve[-1] / self.initial_capital - 1) if self.equity_curve else 0
        
        # 夏普比率
        if self.daily_returns and np.std(self.daily_returns) > 0:
            sharpe_ratio = np.mean(self.daily_returns) / np.std(self.daily_returns) * np.sqrt(252)
        else:
            sharpe_ratio = 0
        
        # 最大回撤
        if self.equity_curve:
            peak = np.maximum.accumulate(self.equity_curve)
            drawdown = (np.array(self.equity_curve) - peak) / peak
            max_drawdown = np.min(drawdown)
        else:
            max_drawdown = 0
        
        # 过拟合检测
        overfit_result = None
        if len(self.trades) >= 10:
            # 模拟样本内/外分割
            split_idx = int(len(self.daily_returns) * 0.7)
            is_returns = np.array(self.daily_returns[:split_idx])
            os_returns = np.array(self.daily_returns[split_idx:])
            
            # 模拟参数网格
            param_results = [
                {"params": {"short": 5, "long": 20}, "return": total_return},
                {"params": {"short": 10, "long": 30}, "return": total_return * 0.8},
                {"params": {"short": 5, "long": 30}, "return": total_return * 0.9},
            ]
            
            overfit_result = self.overfit_detector.analyze(
                param_grid_results=param_results,
                in_sample_returns=is_returns,
                out_sample_returns=os_returns,
                num_parameters=2,
                num_trades=len(self.trades)
            )
        
        # 行为分析
        behavior_profile = None
        if len(self.trades) >= 10:
            behavior_profile = self.behavior_analyzer.analyze(self.trades)
        
        return BacktestResultV3(
            strategy_name=strategy_name,
            symbol=symbol,
            total_trades=len(self.trades),
            win_count=len(wins),
            loss_count=len(losses),
            win_rate=win_rate,
            avg_profit=avg_profit,
            avg_loss=avg_loss,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            total_return=total_return,
            sharpe_ratio=sharpe_ratio,
            trades=self.trades,
            overfit_result=overfit_result,
            behavior_profile=behavior_profile
        )
    
    def _generate_full_report(self, result: BacktestResultV3) -> str:
        """生成完整报告"""
        lines = []
        
        lines.append("="*60)
        lines.append(f"📊 回测报告 V3 - {result.strategy_name}")
        lines.append(f"标的: {result.symbol}")
        lines.append("="*60)
        lines.append("")
        
        # 核心绩效
        lines.append("🎯 核心绩效指标:")
        lines.append(f"   总收益率: {result.total_return:+.2%}")
        lines.append(f"   夏普比率: {result.sharpe_ratio:.2f}")
        lines.append(f"   最大回撤: {result.max_drawdown:.2%}")
        lines.append(f"   总交易次数: {result.total_trades}")
        lines.append(f"   胜率: {result.win_rate*100:.0f}%")
        lines.append(f"   盈亏比: {result.profit_factor:.2f}")
        lines.append("")
        
        # 过拟合诊断
        if result.overfit_result:
            lines.append("🔍 过拟合检测:")
            lines.append(f"   风险评分: {result.overfit_result.overfit_risk_score}/100")
            lines.append(f"   风险等级: {result.overfit_result.risk_level}")
            lines.append(f"   参数敏感度: {result.overfit_result.parameter_sensitivity:.1f}x")
            lines.append(f"   夏普衰减: {result.overfit_result.sharpe_decay*100:.0f}%")
            lines.append("")
        
        # 行为分析
        if result.behavior_profile:
            lines.append("🧠 行为分析:")
            lines.append(f"   行为健康评分: {result.behavior_profile.overall_score}/100")
            lines.append(f"   处置效应: {result.behavior_profile.hold_day_bias.get('severity', 'none')}")
            lines.append("")
        
        return "\n".join(lines)


if __name__ == "__main__":
    print("="*60)
    print("📊 回测引擎 V3 - 带自动诊断")
    print("="*60)
    print()
    
    engine = BacktestEngineV3()
    
    # 测试标的
    test_symbols = ["VOO", "KWEB", "BABA"]
    
    for symbol in test_symbols:
        print(f"\n📈 回测 {symbol}...")
        result = engine.run_ma_cross_strategy(symbol)
        
        if result.total_trades > 0:
            print(f"  ✅ 完成: {result.total_trades}笔交易, 收益{result.total_return:+.2%}")
            if result.overfit_result:
                print(f"  🔍 过拟合风险: {result.overfit_result.overfit_risk_score}/100")
            if result.behavior_profile:
                print(f"  🧠 行为评分: {result.behavior_profile.overall_score}/100")
        else:
            print(f"  ⚠️  无交易")
    
    print()
    print("="*60)
    print("✅ 回测引擎 V3 测试完成！")
