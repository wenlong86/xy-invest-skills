"""
兼容性导入文件 - strategy_signals.py
从 modules.strategy.strategy_signals 导入，保持向后兼容
"""
from skills.xy_inv_strategy.modules.strategy.strategy_signals import generate_strategy_signals, StrategySignal

__all__ = ['generate_strategy_signals', 'StrategySignal']
