"""
兼容性导入文件 - attribution_analyzer.py
从 modules.attribution.attribution_analyzer 导入，保持向后兼容
"""
from skills.xy_inv_strategy.modules.attribution.attribution_analyzer import analyze_stock_attribution

__all__ = ['analyze_stock_attribution']
