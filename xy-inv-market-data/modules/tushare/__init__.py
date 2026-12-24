# -*- coding: utf-8 -*-
"""
Tushare 数据接入模块
向阳投资大脑 - 数据源补充层

功能:
- 资金流向分析 (moneyflow)
- 每日估值扫描 (daily_basic)
- 龙虎榜监控 (top_list)
- 融资融券追踪 (margin)

作者: 向阳投资大脑
版本: 1.0.0
日期: 2026-04-28
"""

from .client import TushareClient
from .moneyflow_analyzer import MoneyFlowAnalyzer
from .valuation_scanner import ValuationScanner
from .top_list_monitor import TopListMonitor

__version__ = "1.0.0"
__all__ = [
    "TushareClient",
    "MoneyFlowAnalyzer", 
    "ValuationScanner",
    "TopListMonitor",
]
