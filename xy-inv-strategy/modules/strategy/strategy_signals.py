#!/usr/bin/env python3
"""
向阳投资大脑 — V1.1 策略信号生成器
基于技术指标的6大策略简化版
"""

import json
import os
from typing import Dict, List, Tuple
from datetime import datetime

DATA_DIR = os.path.expanduser("~/market-data/daily")


def load_klines(symbol: str) -> List[Dict]:
    """加载标的K线数据（从SQLite数据库读取）"""
    try:
        # 从SQLite数据库读取数据
        from skills.xy_inv_tools.modules.core.db_helper import MarketKlinesDB
        
        klines = MarketKlinesDB.get_klines(symbol, limit=1000)
        
        if klines:
            return klines
        else:
            return []
    except Exception as e:
        print(f"⚠️ 加载K线数据失败: {e}")
        return []


def calc_ma(klines: List[Dict], period: int) -> float:
    """计算移动平均线"""
    if len(klines) < period:
        return klines[-1]["close"] if klines else 0
    
    closes = [k["close"] for k in klines[-period:]]
    return sum(closes) / period


def calc_rsi(klines: List[Dict], period: int = 14) -> float:
    """计算RSI"""
    if len(klines) < period + 1:
        return 50
    
    closes = [k["close"] for k in klines[-period-1:]]
    gains = []
    losses = []
    
    for i in range(1, len(closes)):
        change = closes[i] - closes[i-1]
        if change > 0:
            gains.append(change)
            losses.append(0)
        else:
            gains.append(0)
            losses.append(abs(change))
    
    avg_gain = sum(gains) / period if gains else 0
    avg_loss = sum(losses) / period if losses else 0
    
    if avg_loss == 0:
        return 100
    
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def calc_bollinger(klines: List[Dict], period: int = 20) -> Tuple[float, float, float]:
    """计算布林带 (上轨, 中轨, 下轨)"""
    if len(klines) < period:
        current = klines[-1]["close"] if klines else 0
        return current, current, current
    
    closes = [k["close"] for k in klines[-period:]]
    ma = sum(closes) / period
    
    # 标准差
    variance = sum((c - ma) ** 2 for c in closes) / period
    std = variance ** 0.5
    
    upper = ma + 2 * std
    lower = ma - 2 * std
    
    return upper, ma, lower


def calc_atr(klines: List[Dict], period: int = 14) -> float:
    """计算ATR (平均真实波幅)"""
    if len(klines) < period + 1:
        return 0
    
    tr_list = []
    for i in range(-period, 0):
        if i == -len(klines):
            break
        high = klines[i]["high"]
        low = klines[i]["low"]
        close_prev = klines[i-1]["close"] if i > -len(klines) else klines[i]["open"]
        
        tr1 = high - low
        tr2 = abs(high - close_prev)
        tr3 = abs(low - close_prev)
        
        tr_list.append(max(tr1, tr2, tr3))
    
    return sum(tr_list) / len(tr_list) if tr_list else 0


class StrategySignals:
    """6大策略信号生成器"""
    
    def __init__(self, klines: List[Dict]):
        self.klines = klines
        self.signals = {}
    
    def trend_follower(self) -> Dict:
        """
        ① TrendFollower 趋势跟踪策略
        适用: 牛市/中线
        入场: MA金叉+MACD转正+BOLL中轨上
        """
        if len(self.klines) < 60:
            return {"signal": "观望", "score": 0, "reason": "数据不足"}
        
        current = self.klines[-1]["close"]
        ma20 = calc_ma(self.klines, 20)
        ma60 = calc_ma(self.klines, 60)
        
        _, boll_mid, _ = calc_bollinger(self.klines, 20)
        
        # 评分
        score = 0
        reasons = []
        
        if current > ma20 > ma60:
            score += 40
            reasons.append("多头排列")
        elif current > ma20:
            score += 20
            reasons.append("短期趋势向上")
        
        if current > boll_mid:
            score += 30
            reasons.append("突破中轨")
        
        # 信号判断
        if score >= 60:
            signal = "强烈买入"
        elif score >= 40:
            signal = "偏多"
        elif score <= 20:
            signal = "偏空"
        else:
            signal = "观望"
        
        return {
            "signal": signal,
            "score": score,
            "reason": " | ".join(reasons) if reasons else "趋势不明确"
        }
    
    def mean_reverter(self) -> Dict:
        """
        ② MeanReverter 均值回归策略
        适用: 震荡/短线
        入场: RSI<28+BOLL下轨+情绪<25
        """
        if len(self.klines) < 20:
            return {"signal": "观望", "score": 0, "reason": "数据不足"}
        
        current = self.klines[-1]["close"]
        rsi = calc_rsi(self.klines, 14)
        _, _, boll_lower = calc_bollinger(self.klines, 20)
        
        score = 0
        reasons = []
        
        if rsi < 30:
            score += 40
            reasons.append(f"RSI超卖({rsi:.1f})")
        elif rsi < 40:
            score += 20
            reasons.append(f"RSI偏低({rsi:.1f})")
        
        if current < boll_lower:
            score += 40
            reasons.append("跌破下轨")
        elif current < boll_lower * 1.02:
            score += 20
            reasons.append("接近下轨")
        
        if score >= 60:
            signal = "强烈买入"
        elif score >= 40:
            signal = "偏多"
        elif rsi > 70:
            signal = "偏空"
        else:
            signal = "观望"
        
        return {
            "signal": signal,
            "score": score,
            "reason": " | ".join(reasons) if reasons else "无均值回归信号"
        }
    
    def momentum_surfer(self) -> Dict:
        """
        ③ MomentumSurfer 动量冲浪策略
        适用: 牛市/短线
        入场: 放量突破20日高+ATR放大1.3倍
        """
        if len(self.klines) < 20:
            return {"signal": "观望", "score": 0, "reason": "数据不足"}
        
        current = self.klines[-1]
        high_20 = max(k["high"] for k in self.klines[-20:])
        
        # 成交量比较
        vol_current = current["volume"]
        vol_avg = sum(k["volume"] for k in self.klines[-20:]) / 20
        
        atr_current = calc_atr(self.klines, 14)
        atr_avg = calc_atr(self.klines[-30:], 14) if len(self.klines) >= 30 else atr_current
        
        score = 0
        reasons = []
        
        if current["close"] > high_20 * 0.98:
            score += 40
            reasons.append("接近/突破20日高")
        
        if vol_current > vol_avg * 1.5:
            score += 30
            reasons.append("放量")
        
        if atr_current > atr_avg * 1.2:
            score += 30
            reasons.append("ATR放大")
        
        if score >= 60:
            signal = "强烈买入"
        elif score >= 40:
            signal = "偏多"
        else:
            signal = "观望"
        
        return {
            "signal": signal,
            "score": score,
            "reason": " | ".join(reasons) if reasons else "无动量信号"
        }
    
    def value_dipper(self) -> Dict:
        """
        ④ ValueDipper 价值抄底策略
        适用: 熊市末期/长线
        入场: PE分位<20%+情绪<30 (使用价格位置替代)
        """
        if len(self.klines) < 120:
            return {"signal": "观望", "score": 0, "reason": "数据不足"}
        
        current = self.klines[-1]["close"]
        
        # 价格百分位 (替代PE分位)
        closes = [k["close"] for k in self.klines[-120:]]
        high_120 = max(closes)
        low_120 = min(closes)
        
        if high_120 > low_120:
            percentile = (current - low_120) / (high_120 - low_120) * 100
        else:
            percentile = 50
        
        # RSI情绪
        rsi = calc_rsi(self.klines, 14)
        
        score = 0
        reasons = []
        
        if percentile < 20:
            score += 50
            reasons.append(f"价格低位({percentile:.1f}%)")
        elif percentile < 30:
            score += 30
            reasons.append(f"价格偏低({percentile:.1f}%)")
        
        if rsi < 30:
            score += 30
            reasons.append("情绪悲观")
        
        if score >= 60:
            signal = "强烈买入"
        elif score >= 40:
            signal = "偏多"
        else:
            signal = "观望"
        
        return {
            "signal": signal,
            "score": score,
            "reason": " | ".join(reasons) if reasons else "无抄底信号"
        }
    
    def all_signals(self) -> Dict:
        """获取所有策略信号"""
        return {
            "趋势跟踪": self.trend_follower(),
            "均值回归": self.mean_reverter(),
            "动量冲浪": self.momentum_surfer(),
            "价值抄底": self.value_dipper(),
        }


def generate_strategy_signals(symbol: str) -> Dict:
    """
    生成标的的策略信号
    返回: {"综合信号": "买入/卖出/观望", "策略明细": {...}}
    """
    klines = load_klines(symbol)
    
    if len(klines) < 20:
        return {
            "综合信号": "观望",
            "理由": "数据不足",
            "策略明细": {}
        }
    
    strategy = StrategySignals(klines)
    signals = strategy.all_signals()
    
    # 综合评分
    total_score = sum(s["score"] for s in signals.values())
    avg_score = total_score / len(signals)
    
    # 综合信号
    buy_count = sum(1 for s in signals.values() if "买入" in s["signal"] or "偏多" in s["signal"])
    sell_count = sum(1 for s in signals.values() if "卖出" in s["signal"] or "偏空" in s["signal"])
    
    if buy_count >= 2 and avg_score > 40:
        final_signal = "偏多 📈"
    elif buy_count >= 3 and avg_score > 60:
        final_signal = "强烈买入 🚀"
    elif sell_count >= 2:
        final_signal = "偏空 📉"
    else:
        final_signal = "观望 ⚪"
    
    return {
        "综合信号": final_signal,
        "综合评分": round(avg_score, 1),
        "策略明细": signals
    }


if __name__ == "__main__":
    # 测试
    print("=== 策略信号测试 ===")
    symbols = ["腾讯控股", "消费ETF汇添富", "VOO标普500"]
    
    for symbol in symbols:
        print(f"\n📊 {symbol}:")
        result = generate_strategy_signals(symbol)
        print(f"  综合: {result['综合信号']} (评分: {result['综合评分']})")
        for strategy_name, signal in result['策略明细'].items():
            print(f"  • {strategy_name}: {signal['signal']} - {signal['reason']}")
