"""
兼容性导入文件 - report_engine.py
从 modules.report.report_engine 导入，保持向后兼容
"""
from skills.xy_inv_report.modules.report.report_engine import *

__all__ = [
    'format_report', 'get_latest_sentiment', 'get_index_sentiment',
    'calc_market_stats', 'analyze_individual_stock', 'load_etf_data',
    'generate_strategy_signals'
]
