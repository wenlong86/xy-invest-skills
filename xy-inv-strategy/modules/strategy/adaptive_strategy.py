#!/usr/bin/env python3
"""
自适应策略参数 - AdaptiveStrategy

根据市场状态（牛市/熊市/震荡）自动调整策略参数
"""

import os
import sys
from typing import Dict, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class AdaptiveStrategy:
    """
    自适应策略参数
    
    根据市场状态（牛市/熊市/震荡）自动调整策略参数权重
    """

    MARKET_REGIMES = ['bull', 'bear', 'range']

    REGIME_PARAMS = {
        'bull': {
            'value': {'weight': 0.4, 'pe_threshold': 18},
            'trend': {'weight': 0.35, 'ma_long': 60},
            'momentum': {'weight': 0.25, 'rsi_threshold': 75},
            'mean_reversion': {'weight': 0.0, 'zscore_threshold': 2.5},
        },
        'bear': {
            'value': {'weight': 0.5, 'pe_threshold': 12},
            'trend': {'weight': 0.3, 'ma_long': 120},
            'momentum': {'weight': 0.1, 'rsi_threshold': 65},
            'mean_reversion': {'weight': 0.1, 'zscore_threshold': 2.0},
        },
        'range': {
            'value': {'weight': 0.3, 'pe_threshold': 15},
            'trend': {'weight': 0.2, 'ma_long': 60},
            'momentum': {'weight': 0.25, 'rsi_threshold': 70},
            'mean_reversion': {'weight': 0.25, 'zscore_threshold': 1.5},
        },
    }

    def __init__(self):
        self.current_regime = 'range'
        self.params = self.REGIME_PARAMS['range']
        self.logger = None
        self._init_logger()

    def _init_logger(self):
        """初始化日志记录器"""
        try:
            from modules.utils.logger import get_logger
            self.logger = get_logger("AdaptiveStrategy")
        except ImportError:
            self.logger = None

    def _log(self, message: str):
        """记录日志"""
        if self.logger:
            # get_logger 返回的是函数，直接调用
            if callable(self.logger):
                self.logger(message)
            elif hasattr(self.logger, 'info'):
                self.logger.info(message)
        else:
            print(f"[INFO] {message}")

    def detect_regime(self, market_data: Dict) -> str:
        """
        检测市场状态
        
        Args:
            market_data: 包含市场数据的字典，需要包含以下字段：
                - ma20: 20日均线值
                - ma60: 60日均线值
                - rsi14: 14日RSI值
                - volatility: 波动率
                - trend_strength: 趋势强度
        
        Returns:
            市场状态: 'bull', 'bear', 或 'range'
        """
        try:
            ma20 = market_data.get('ma20', 0)
            ma60 = market_data.get('ma60', 0)
            rsi14 = market_data.get('rsi14', 50)
            volatility = market_data.get('volatility', 0.2)
            trend_strength = market_data.get('trend_strength', 0)

            # 计算均线关系
            ma_ratio = ma20 / ma60 if ma60 != 0 else 1.0

            # 确定市场状态
            if ma_ratio >= 1.05 and rsi14 >= 55 and trend_strength >= 0.02:
                self.current_regime = 'bull'
            elif ma_ratio <= 0.95 and rsi14 <= 45 and trend_strength <= -0.02:
                self.current_regime = 'bear'
            else:
                self.current_regime = 'range'

            # 根据波动率调整
            if volatility > 0.4:
                # 高波动时更倾向于震荡判断
                if self.current_regime == 'bull' and rsi14 > 70:
                    self.current_regime = 'range'
                elif self.current_regime == 'bear' and rsi14 < 30:
                    self.current_regime = 'range'

            self._log(f"市场状态检测: {self.current_regime}")
            return self.current_regime

        except Exception as e:
            self._log(f"市场状态检测失败: {e}")
            return 'range'

    def get_params(self, regime: Optional[str] = None) -> Dict:
        """
        获取当前市场状态的参数
        
        Args:
            regime: 指定市场状态，为空则使用当前检测的状态
        
        Returns:
            策略参数字典
        """
        target_regime = regime if regime else self.current_regime
        return self.REGIME_PARAMS.get(target_regime, self.REGIME_PARAMS['range'])

    def get_strategy_weight(self, strategy_name: str) -> float:
        """
        获取指定策略的权重
        
        Args:
            strategy_name: 策略名称 ('value', 'trend', 'momentum', 'mean_reversion')
        
        Returns:
            策略权重
        """
        strategy_params = self.params.get(strategy_name)
        if strategy_params:
            return strategy_params.get('weight', 0.0)
        return 0.0

    def get_param(self, strategy_name: str, param_name: str, default=None):
        """
        获取指定策略的参数值
        
        Args:
            strategy_name: 策略名称
            param_name: 参数名称
            default: 默认值
        
        Returns:
            参数值
        """
        strategy_params = self.params.get(strategy_name, {})
        return strategy_params.get(param_name, default)

    def optimize_params(self, symbol: str, history_data: list) -> Dict:
        """
        基于历史数据优化参数
        
        Args:
            symbol: 标的代码
            history_data: 历史K线数据列表
        
        Returns:
            优化后的参数
        """
        if not history_data:
            return self.params

        try:
            # 计算历史统计数据
            closes = [d.get('close', 0) for d in history_data if d.get('close')]
            if len(closes) < 20:
                return self.params

            # 计算波动率
            daily_returns = [
                (closes[i] - closes[i-1]) / closes[i-1]
                for i in range(1, len(closes))
                if closes[i-1] != 0
            ]
            if daily_returns:
                volatility = sum(abs(r) for r in daily_returns) / len(daily_returns)
            else:
                volatility = 0.2

            # 根据波动率调整参数
            adjusted_params = self.params.copy()
            
            # 高波动环境下增加均值回归权重
            if volatility > 0.03:
                adjusted_params['mean_reversion']['weight'] = min(
                    0.4, adjusted_params['mean_reversion']['weight'] + 0.1
                )
                adjusted_params['momentum']['weight'] = max(
                    0.1, adjusted_params['momentum']['weight'] - 0.05
                )

            # 低波动环境下增加趋势权重
            if volatility < 0.01:
                adjusted_params['trend']['weight'] = min(
                    0.5, adjusted_params['trend']['weight'] + 0.1
                )

            self._log(f"参数优化完成，波动率: {volatility:.4f}")
            return adjusted_params

        except Exception as e:
            self._log(f"参数优化失败: {e}")
            return self.params

    def update_regime(self, market_data: Dict):
        """
        更新市场状态并同步参数
        
        Args:
            market_data: 市场数据
        """
        self.detect_regime(market_data)
        self.params = self.get_params()
        self._log(f"市场状态已更新为: {self.current_regime}")

    def get_regime_description(self) -> str:
        """获取当前市场状态的描述"""
        descriptions = {
            'bull': '🟢 牛市 - 逢低加仓，坚定持有',
            'bear': '🔴 熊市 - 严格控仓，观望为主',
            'range': '🟡 震荡市 - 高抛低吸，波段操作'
        }
        return descriptions.get(self.current_regime, '未知市场状态')


if __name__ == "__main__":
    print("=" * 60)
    print("🎯 自适应策略参数测试")
    print("=" * 60)
    
    # 创建自适应策略实例
    strategy = AdaptiveStrategy()
    
    # 测试市场状态检测
    test_cases = [
        {'ma20': 105, 'ma60': 100, 'rsi14': 60, 'volatility': 0.2, 'trend_strength': 0.03},
        {'ma20': 95, 'ma60': 100, 'rsi14': 40, 'volatility': 0.2, 'trend_strength': -0.03},
        {'ma20': 100, 'ma60': 100, 'rsi14': 50, 'volatility': 0.2, 'trend_strength': 0.0},
    ]
    
    print("\n📊 市场状态检测测试:")
    for i, market_data in enumerate(test_cases, 1):
        regime = strategy.detect_regime(market_data)
        print(f"测试 {i}: {strategy.get_regime_description()}")
    
    # 测试参数获取
    print("\n📈 策略权重测试:")
    for strategy_name in ['value', 'trend', 'momentum', 'mean_reversion']:
        weight = strategy.get_strategy_weight(strategy_name)
        print(f"  {strategy_name}: {weight:.2f}")
    
    # 测试参数优化
    print("\n🔧 参数优化测试:")
    mock_history = [{'close': 100 + i * 0.5} for i in range(100)]
    optimized = strategy.optimize_params('TEST', mock_history)
    print(f"优化后均值回归权重: {optimized['mean_reversion']['weight']:.2f}")
    
    print("\n✅ 自适应策略测试完成")
