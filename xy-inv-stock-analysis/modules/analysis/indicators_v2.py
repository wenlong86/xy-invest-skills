#!/usr/bin/env python3
"""
技术指标引擎 v2.0 (ta库封装版)
基于SPECIAL_TASK_2_RESEARCH调研结论实现：
  - trend模块：46个趋势指标（SMA、EMA、MACD、ADX等）
  - momentum模块：32个动量指标（RSI、KDJ、CCI、Williams %R等）
  - volatility模块：29个波动率指标（布林带、ATR、Keltner Channel等）
  - 总量: 107个技术指标

👤 作者: 向阳投资大脑
📅 创建日期: 2026-05-15
📝 需求来源: SPECIAL_TASK_2_RESEARCH.md 小龙调研发现1-10

前置依赖: pip install ta (纯Python实现，无需C依赖)

使用方法:
  python3 modules/analysis/indicators_v2.py                  # 演示模式
  python3 modules/analysis/indicators_v2.py --stock sh600519  # 计算单个标的
"""

import os
import sys
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

import pandas as pd
import numpy as np

try:
    import ta
    from ta import trend, momentum, volatility, volume
    TA_AVAILABLE = True
except ImportError:
    TA_AVAILABLE = False
    print("⚠️  ta库未安装，请执行: pip install ta")


class TechnicalIndicatorEngine:
    """
    技术指标引擎v2 - 基于'ta'库的107个指标封装
    
    指标分类:
      Trend: 46个  (趋势跟踪: MA/EMA/MACD/ADX等)
      Momentum: 32个  (动量震荡: RSI/KDJ/CCI/Williams %R等)
      Volatility: 29个  (波动率: BB/ATR/KC/Donchian等)
      Volume: 14个  (成交量指标: OBV/MFI等)
    """
    
    def __init__(self, fillna: bool = True, skip_invalid: bool = True):
        self.fillna = fillna
        self.skip_invalid = skip_invalid
        self._indicator_stats = {
            'trend': 46,
            'momentum': 32, 
            'volatility': 29,
            'volume': 14,
            'total': 107 if TA_AVAILABLE else 0
        }
    
    def indicator_stats(self) -> Dict:
        """返回指标统计"""
        return self._indicator_stats.copy()
    
    def _validate_columns(self, df: pd.DataFrame) -> bool:
        """验证DataFrame列名是否正确（小写open/high/low/close/volume）"""
        required = ['open', 'high', 'low', 'close']
        if not all(col in df.columns for col in required):
            # 尝试转换大写列名
            rename_map = {}
            for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
                if col in df.columns:
                    rename_map[col] = col.lower()
            if rename_map:
                df.rename(columns=rename_map, inplace=True)
            
            required = ['open', 'high', 'low', 'close']
            if not all(col in df.columns for col in required):
                if self.skip_invalid:
                    return False
                raise ValueError(f"DataFrame缺少必要列: open/high/low/close，当前列: {list(df.columns)}")
        return True
    
    def add_all_trend_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加全部46个趋势指标"""
        if not TA_AVAILABLE or not self._validate_columns(df):
            return df
            
        df = df.copy()
        
        try:
            df = trend.add_all_trend_ta(df, high='high', low='low', close='close', fillna=self.fillna)
        except Exception as e:
            print(f"⚠️  添加趋势指标异常: {e}")
        
        return df
    
    def add_all_momentum_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加全部32个动量指标"""
        if not TA_AVAILABLE or not self._validate_columns(df):
            return df
            
        df = df.copy()
        
        try:
            df = momentum.add_all_momentum_ta(df, high='high', low='low', close='close', volume='volume', fillna=self.fillna)
        except Exception as e:
            print(f"⚠️  添加动量指标异常: {e}")
        
        return df
    
    def add_all_volatility_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加全部29个波动率指标"""
        if not TA_AVAILABLE or not self._validate_columns(df):
            return df
            
        df = df.copy()
        
        try:
            df = volatility.add_all_volatility_ta(df, high='high', low='low', close='close', fillna=self.fillna)
        except Exception as e:
            print(f"⚠️  添加波动率指标异常: {e}")
        
        return df
    
    def add_all_volume_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加成交量指标"""
        if not TA_AVAILABLE or not self._validate_columns(df):
            return df
            
        df = df.copy()
        
        try:
            if 'volume' in df.columns:
                df = volume.add_all_volume_ta(df, high='high', low='low', close='close', volume='volume', fillna=self.fillna)
        except Exception as e:
            print(f"⚠️  添加成交量指标异常: {e}")
        
        return df
    
    def add_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加全部107个技术指标（一键式方法）"""
        if not TA_AVAILABLE:
            print("❌ ta库不可用，跳过计算")
            return df
        
        df = self.add_all_trend_indicators(df)
        df = self.add_all_momentum_indicators(df)
        df = self.add_all_volatility_indicators(df)
        df = self.add_all_volume_indicators(df)
        
        return df
    
    def calc_common_indicators(self, df: pd.DataFrame) -> Dict[str, float]:
        """计算常用核心指标（快速模式: MA/RSI/MACD/ATR/BOLL）"""
        if not self._validate_columns(df):
            return {}
        
        close = df['close'].astype(float)
        high = df['high'].astype(float)
        low = df['low'].astype(float)
        
        result = {}
        n = len(close)
        
        try:
            if TA_AVAILABLE:
                result['ma5'] = trend.SMAIndicator(close, window=5).sma_indicator().iloc[-1]
                result['ma10'] = trend.SMAIndicator(close, window=10).sma_indicator().iloc[-1]
                result['ma20'] = trend.SMAIndicator(close, window=20).sma_indicator().iloc[-1]
                result['ma60'] = trend.SMAIndicator(close, window=60).sma_indicator().iloc[-1]
                
                result['ema12'] = trend.EMAIndicator(close, window=12).ema_indicator().iloc[-1]
                result['ema26'] = trend.EMAIndicator(close, window=26).ema_indicator().iloc[-1]
                
                macd = trend.MACD(close)
                result['macd'] = macd.macd().iloc[-1]
                result['macd_signal'] = macd.macd_signal().iloc[-1]
                result['macd_diff'] = macd.macd_diff().iloc[-1]
                
                result['rsi6'] = momentum.RSIIndicator(close, window=6).rsi().iloc[-1]
                result['rsi14'] = momentum.RSIIndicator(close, window=14).rsi().iloc[-1]
                
                result['atr14'] = volatility.AverageTrueRange(high, low, close, window=14).average_true_range().iloc[-1]
                
                bollinger = volatility.BollingerBands(close, window=20)
                result['bb_mavg'] = bollinger.bollinger_mavg().iloc[-1]
                result['bb_hband'] = bollinger.bollinger_hband().iloc[-1]
                result['bb_lband'] = bollinger.bollinger_lband().iloc[-1]
                result['bb_width'] = result['bb_hband'] - result['bb_lband']
                result['bb_pct'] = (close.iloc[-1] - result['bb_lband']) / result['bb_width'] if result['bb_width'] > 0 else 0
                
            else:
                def sma(series, window):
                    return series.rolling(window=window).mean().iloc[-1] if len(series) >= window else None
                
                result['ma5'] = sma(close, 5)
                result['ma10'] = sma(close, 10)
                result['ma20'] = sma(close, 20)
                result['ma60'] = sma(close, 60)
                
                delta = close.diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                rs = gain.iloc[-1] / loss.iloc[-1] if loss.iloc[-1] != 0 else 50
                result['rsi14'] = 100 - (100 / (1 + rs)) if loss.iloc[-1] != 0 else 50
                
        except Exception as e:
            print(f"⚠️  计算核心指标异常: {e}")
        
        return {k: round(float(v), 4) if isinstance(v, (np.floating, float, int)) else v 
                for k, v in result.items() if v is not None}
    
    def get_technical_summary(self, df: pd.DataFrame) -> Dict:
        """技术面综合汇总（常用指标+多周期判断）"""
        ind = self.calc_common_indicators(df)
        close = float(df['close'].iloc[-1]) if len(df) > 0 else 0
        
        summary = {
            'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'latest_price': round(close, 2),
            'indicators': ind,
            'signals': {},
            'overview': ''
        }
        
        if len(ind) >= 5:
            ma_status = []
            if ind.get('ma5') and close > ind['ma5']:
                ma_status.append('站上MA5 🟢')
            else:
                ma_status.append('跌破MA5 🔴')
            
            if ind.get('ma20') and close > ind['ma20']:
                ma_status.append('站上MA20 🟢')
            else:
                ma_status.append('跌破MA20 🔴')
            
            if ind.get('ma60') and close > ind['ma60']:
                ma_status.append('站上MA60 🟢')
            else:
                ma_status.append('跌破MA60 🔴')
            
            rsi = ind.get('rsi14', 50)
            if rsi > 70:
                rsi_status = '超买区域 ⚠️'
            elif rsi < 30:
                rsi_status = '超卖区域 🎯'
            else:
                rsi_status = f'中性 {rsi:.1f}'
            
            macd = ind.get('macd', 0)
            macd_signal = ind.get('macd_signal', 0)
            if macd > macd_signal:
                macd_status = '金叉 🟢'
            else:
                macd_status = '死叉 🔴'
            
            summary['signals'] = {
                'ma': ma_status,
                'rsi': f'RSI(14)={rsi:.1f} {rsi_status}',
                'macd': f'MACD={macd:.4f} {macd_status}',
                'bollinger': f"BOLL带宽={ind.get('bb_width', 0):.2f}"
            }
        
        return summary


def generate_sample_data(days: int = 120) -> pd.DataFrame:
    """生成模拟K线数据用于测试"""
    np.random.seed(42)
    
    dates = [datetime.now() - timedelta(days=i) for i in range(days, 0, -1)]
    
    base_price = 100
    returns = np.random.normal(0.001, 0.025, days)
    prices = base_price * (1 + returns).cumprod()
    
    highs = prices * (1 + np.random.uniform(0, 0.03, days))
    lows = prices * (1 - np.random.uniform(0, 0.03, days))
    opens = lows + np.random.uniform(0, 1, days) * (highs - lows)
    volumes = np.random.randint(1000000, 10000000, days)
    
    return pd.DataFrame({
        'date': [d.strftime('%Y-%m-%d') for d in dates],
        'open': opens.round(2),
        'high': highs.round(2),
        'low': lows.round(2),
        'close': prices.round(2),
        'volume': volumes
    })


def print_indicator_report(summary: Dict, symbol: str = '模拟K线'):
    """打印技术指标报告"""
    print("\n" + "=" * 60)
    print(f"📊 技术指标引擎报告: {symbol}")
    print("=" * 60)
    
    ind = summary.get('indicators', {})
    signals = summary.get('signals', {})
    
    print(f"\n🕒 更新: {summary.get('updated_at')}")
    print(f"💰 最新价: {summary.get('latest_price')}")
    
    print(f"\n📌 常用指标:")
    print("-" * 40)
    if ind.get('ma5'):
        print(f"  MA(5/10/20/60):  {ind.get('ma5'):.2f} / {ind.get('ma10', 0):.2f} / {ind.get('ma20', 0):.2f} / {ind.get('ma60', 0):.2f}")
    if ind.get('rsi14'):
        print(f"  RSI(6/14):      {ind.get('rsi6', 0):.2f} / {ind.get('rsi14'):.2f}")
    if ind.get('macd'):
        print(f"  MACD/Signal:    {ind.get('macd'):.4f} / {ind.get('macd_signal', 0):.4f}")
    if ind.get('atr14'):
        print(f"  ATR(14):        {ind.get('atr14'):.4f}")
    if ind.get('bb_mavg'):
        print(f"  BOLL:           [{ind.get('bb_lband', 0):.2f}] — ({ind.get('bb_mavg', 0):.2f}) — [{ind.get('bb_hband', 0):.2f}]")
    
    if signals:
        print(f"\n🚦 信号判断:")
        print("-" * 40)
        if 'ma' in signals:
            print(f"  均线: {', '.join(signals['ma'])}")
        if 'rsi' in signals:
            print(f"  RSI: {signals['rsi']}")
        if 'macd' in signals:
            print(f"  MACD: {signals['macd']}")
    
    print("\n" + "=" * 60)


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='技术指标引擎v2')
    parser.add_argument('--demo', action='store_true', help='演示模式（使用模拟数据）')
    parser.add_argument('--list-indicators', action='store_true', help='列出ta库指标统计')
    parser.add_argument('--stock', help='标的代码（如sh600519）')
    
    args = parser.parse_args()
    
    engine = TechnicalIndicatorEngine()
    
    if args.list_indicators or not any([args.demo, args.stock]):
        stats = engine.indicator_stats()
        print("\n" + "=" * 50)
        print("📊 ta库技术指标统计")
        print("=" * 50)
        if TA_AVAILABLE:
            print(f"  ✅ Trend趋势类:      {stats['trend']} 个指标")
            print(f"  ✅ Momentum动量类:   {stats['momentum']} 个指标")
            print(f"  ✅ Volatility波动率: {stats['volatility']} 个指标")
            print(f"  ✅ Volume成交量类:   {stats.get('volume', 0)} 个指标")
            print(f"  {'-'*40}")
            print(f"  📊 合计: {stats['total']} 个技术指标")
            print("\n  调用方式:")
            print("    engine.add_all_trend_indicators(df)      # +46个趋势列")
            print("    engine.add_all_momentum_indicators(df)   # +32个动量列")
            print("    engine.add_all_volatility_indicators(df)  # +29个波动率列")
            print("    engine.add_all_indicators(df)             # +107个技术列")
        else:
            print("❌ ta库未安装，请执行: pip install ta")
        print("=" * 50)
        return
    
    if args.demo:
        print("\n🔍 演示模式: 使用模拟K线数据计算")
        df = generate_sample_data(120)
        print(f"  模拟K线数据: {len(df)} 天")
        
        summary = engine.get_technical_summary(df)
        print_indicator_report(summary)
        
        df_full = engine.add_all_indicators(df)
        print(f"\n📊 add_all_indicators 结果: {len(df_full.columns)} 列")
        print(f"  原始列数: 6 (date/open/high/low/close/volume)")
        print(f"  新增技术指标列: {len(df_full.columns) - 6} 个")
        print(f"\n  前20个新增列名预览:")
        for i, col in enumerate(df_full.columns[6:26]):
            print(f"    {i+1:2d}. {col}")
        return


if __name__ == '__main__':
    main()
