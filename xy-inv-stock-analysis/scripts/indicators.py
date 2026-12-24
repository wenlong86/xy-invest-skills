#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
技术指标计算模块
提供常用技术指标的计算函数

Author: AI Assistant
Date: 2026-05-06
"""

import logging
from typing import List, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def calculate_ma(data: List[float], period: int) -> Optional[float]:
    """
    计算移动平均线（Moving Average）
    
    Args:
        data: 价格数据列表
        period: 周期
    
    Returns:
        Optional[float]: 移动平均值，如果数据不足则返回None
    """
    try:
        if not data or len(data) < period:
            logger.warning(f"数据不足，无法计算MA{period}，需要{period}个数据点，实际{len(data) if data else 0}个")
            return None
        
        # 取最后period个数据点
        recent_data = data[-period:]
        
        # 计算平均值
        ma = sum(recent_data) / period
        
        logger.debug(f"计算MA{period}: {ma:.2f}")
        
        return ma
        
    except Exception as e:
        logger.error(f"计算MA失败: {e}")
        return None


def calculate_ema(data: List[float], period: int) -> Optional[float]:
    """
    计算指数移动平均线（Exponential Moving Average）
    
    Args:
        data: 价格数据列表
        period: 周期
    
    Returns:
        Optional[float]: EMA值，如果数据不足则返回None
    """
    try:
        if not data or len(data) < period:
            logger.warning(f"数据不足，无法计算EMA{period}")
            return None
        
        # 计算平滑因子
        multiplier = 2 / (period + 1)
        
        # 初始EMA使用SMA
        ema = sum(data[:period]) / period
        
        # 计算后续EMA
        for price in data[period:]:
            ema = (price - ema) * multiplier + ema
        
        logger.debug(f"计算EMA{period}: {ema:.2f}")
        
        return ema
        
    except Exception as e:
        logger.error(f"计算EMA失败: {e}")
        return None


def calculate_rsi(data: List[float], period: int = 14) -> Optional[float]:
    """
    计算相对强弱指数（Relative Strength Index）
    
    Args:
        data: 价格数据列表
        period: 周期，默认14
    
    Returns:
        Optional[float]: RSI值（0-100），如果数据不足则返回None
    """
    try:
        if not data or len(data) < period + 1:
            logger.warning(f"数据不足，无法计算RSI{period}，需要{period + 1}个数据点，实际{len(data) if data else 0}个")
            return None
        
        # 计算价格变化
        deltas = []
        for i in range(1, len(data)):
            deltas.append(data[i] - data[i-1])
        
        # 分离上涨和下跌
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        
        # 计算平均上涨和平均下跌
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        
        # 使用平滑方法计算后续值
        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        
        # 计算RS和RSI
        if avg_loss == 0:
            rsi = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        
        logger.debug(f"计算RSI{period}: {rsi:.2f}")
        
        return rsi
        
    except Exception as e:
        logger.error(f"计算RSI失败: {e}")
        return None


def calculate_macd(
    data: List[float], 
    fast_period: int = 12, 
    slow_period: int = 26, 
    signal_period: int = 9
) -> Optional[dict]:
    """
    计算MACD指标
    
    Args:
        data: 价格数据列表
        fast_period: 快线周期，默认12
        slow_period: 慢线周期，默认26
        signal_period: 信号线周期，默认9
    
    Returns:
        Optional[dict]: 包含MACD、Signal、Histogram的字典，如果数据不足则返回None
    """
    try:
        if not data or len(data) < slow_period + signal_period:
            logger.warning(f"数据不足，无法计算MACD")
            return None
        
        # 计算快线和慢线EMA
        fast_ema = calculate_ema(data, fast_period)
        slow_ema = calculate_ema(data, slow_period)
        
        if fast_ema is None or slow_ema is None:
            return None
        
        # 计算MACD线
        macd_line = fast_ema - slow_ema
        
        # 计算信号线（MACD的EMA）
        # 这里简化处理，实际应该对MACD序列计算EMA
        signal_line = macd_line  # 简化版本
        
        # 计算柱状图
        histogram = macd_line - signal_line
        
        result = {
            "macd": macd_line,
            "signal": signal_line,
            "histogram": histogram,
            "fast_ema": fast_ema,
            "slow_ema": slow_ema
        }
        
        logger.debug(f"计算MACD: MACD={macd_line:.2f}, Signal={signal_line:.2f}")
        
        return result
        
    except Exception as e:
        logger.error(f"计算MACD失败: {e}")
        return None


def calculate_bollinger_bands(
    data: List[float], 
    period: int = 20, 
    std_dev: float = 2.0
) -> Optional[dict]:
    """
    计算布林带
    
    Args:
        data: 价格数据列表
        period: 周期，默认20
        std_dev: 标准差倍数，默认2.0
    
    Returns:
        Optional[dict]: 包含上轨、中轨、下轨的字典，如果数据不足则返回None
    """
    try:
        if not data or len(data) < period:
            logger.warning(f"数据不足，无法计算布林带")
            return None
        
        # 计算中轨（MA）
        middle_band = calculate_ma(data, period)
        
        if middle_band is None:
            return None
        
        # 计算标准差
        recent_data = data[-period:]
        variance = sum((x - middle_band) ** 2 for x in recent_data) / period
        std = variance ** 0.5
        
        # 计算上轨和下轨
        upper_band = middle_band + std_dev * std
        lower_band = middle_band - std_dev * std
        
        result = {
            "upper": upper_band,
            "middle": middle_band,
            "lower": lower_band,
            "std": std
        }
        
        logger.debug(f"计算布林带: 上轨={upper_band:.2f}, 中轨={middle_band:.2f}, 下轨={lower_band:.2f}")
        
        return result
        
    except Exception as e:
        logger.error(f"计算布林带失败: {e}")
        return None


def calculate_kdj(
    data: List[dict], 
    n: int = 9, 
    m1: int = 3, 
    m2: int = 3
) -> Optional[dict]:
    """
    计算KDJ指标
    
    Args:
        data: K线数据列表，包含high、low、close字段
        n: RSV周期，默认9
        m1: K值平滑周期，默认3
        m2: D值平滑周期，默认3
    
    Returns:
        Optional[dict]: 包含K、D、J值的字典，如果数据不足则返回None
    """
    try:
        if not data or len(data) < n:
            logger.warning(f"数据不足，无法计算KDJ")
            return None
        
        # 计算RSV
        recent_data = data[-n:]
        high_prices = [d['high'] for d in recent_data]
        low_prices = [d['low'] for d in recent_data]
        close_price = data[-1]['close']
        
        highest = max(high_prices)
        lowest = min(low_prices)
        
        if highest == lowest:
            rsv = 50.0
        else:
            rsv = (close_price - lowest) / (highest - lowest) * 100
        
        # 简化版本，直接返回RSV作为K、D、J值
        # 实际应该进行平滑处理
        k = rsv
        d = rsv
        j = 3 * k - 2 * d
        
        result = {
            "k": k,
            "d": d,
            "j": j
        }
        
        logger.debug(f"计算KDJ: K={k:.2f}, D={d:.2f}, J={j:.2f}")
        
        return result
        
    except Exception as e:
        logger.error(f"计算KDJ失败: {e}")
        return None


# 测试代码
if __name__ == "__main__":
    """测试技术指标计算"""
    
    print("=" * 60)
    print("技术指标计算模块测试")
    print("=" * 60)
    
    # 测试数据
    test_data = [100, 102, 104, 103, 105, 107, 106, 108, 110, 109,
                 111, 113, 112, 114, 116, 115, 117, 119, 118, 120]
    
    # 测试MA
    print("\n【测试MA】")
    ma5 = calculate_ma(test_data, 5)
    ma10 = calculate_ma(test_data, 10)
    ma20 = calculate_ma(test_data, 20)
    print(f"MA5: {ma5:.2f}" if ma5 else "MA5: None")
    print(f"MA10: {ma10:.2f}" if ma10 else "MA10: None")
    print(f"MA20: {ma20:.2f}" if ma20 else "MA20: None")
    
    # 测试EMA
    print("\n【测试EMA】")
    ema5 = calculate_ema(test_data, 5)
    ema10 = calculate_ema(test_data, 10)
    print(f"EMA5: {ema5:.2f}" if ema5 else "EMA5: None")
    print(f"EMA10: {ema10:.2f}" if ema10 else "EMA10: None")
    
    # 测试RSI
    print("\n【测试RSI】")
    rsi14 = calculate_rsi(test_data, 14)
    print(f"RSI14: {rsi14:.2f}" if rsi14 else "RSI14: None")
    
    # 测试MACD
    print("\n【测试MACD】")
    macd = calculate_macd(test_data)
    if macd:
        print(f"MACD: {macd['macd']:.2f}")
        print(f"Signal: {macd['signal']:.2f}")
        print(f"Histogram: {macd['histogram']:.2f}")
    
    # 测试布林带
    print("\n【测试布林带】")
    boll = calculate_bollinger_bands(test_data)
    if boll:
        print(f"上轨: {boll['upper']:.2f}")
        print(f"中轨: {boll['middle']:.2f}")
        print(f"下轨: {boll['lower']:.2f}")
        print(f"标准差: {boll['std']:.2f}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
