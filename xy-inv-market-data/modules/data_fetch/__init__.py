#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据抓取模块 - 统一管理
"""

from .a_share_fetcher import AShareFetcher
from .hk_fetcher import HKFetcher
from .us_fetcher import USFetcher

__all__ = [
    'AShareFetcher',
    'HKFetcher', 
    'USFetcher'
]
