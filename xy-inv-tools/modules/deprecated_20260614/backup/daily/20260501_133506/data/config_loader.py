#!/usr/bin/env python3
"""
向阳投资大脑 — 配置加载器
提供统一的配置读取和工具函数
"""

import os
import sys
import time
import random
import requests
from typing import List, Dict, Optional, Tuple

# 标的分层配置（V2.0 - 45只，含摩根士丹利BBM V2）
SYMBOLS_CONFIG = {
    # 原持仓 - 核心层（22只）
    "core_legacy": [
        "A500ETF南方",
        "科创50ETF", 
        "腾讯控股",
        "VOO标普500",
        "SCHD高股息"
    ],
    "satellite_legacy": [
        "医疗ETF华宝",
        "消费ETF汇添富",
        "电力ETF",
        "红利低波ETF",
        "盈富基金",
        "安硕恒生科技",
        "KWEB",
        "CWEB"
    ],
    "swing_legacy": [
        "自由现金流ETF",
        "海尔智家",
        "平安银行",
        "十年国债ETF",
        "VTV",
        "VEA",
        "VWO",
        "XLK",
        "XLV"
    ],
    
    # BBM V2 新增 - 信息技术（5只）
    "bbm_info_tech": [
        "北方华创",
        "澜起科技",
        "ASMPT",
        "工业富联",
        "立讯精密"
    ],
    
    # BBM V2 新增 - 工业（5只）
    "bbm_industrial": [
        "宁德时代",      # 动力电池龙头
        "汇川技术",      # 工控自动化
        "创科实业",      # 电动工具
        "思源电气",      # 电力设备
        "中通快递"       # 快递物流
    ],
    
    # BBM V2 新增 - 原材料（3只）
    "bbm_materials": [
        "紫金矿业",
        "华新水泥",
        "蓝晓科技"
    ],
    
    # BBM V2 新增 - 消费互联网（3只新）
    "bbm_consumer": [
        "阿里巴巴",      # 新
        "百胜中国",      # 新
        "华住集团"       # 新
        # 腾讯已在core
    ],
    
    # BBM V2 新增 - 金融（2只新）
    "bbm_finance": [
        "宁波银行",      # 新
        "富途控股"       # 新
        # 中国平安已在swing_legacy
    ],
    
    # BBM V2 新增 - 医疗（2只）
    "bbm_healthcare": [
        "恒瑞医药",
        "英矽智能"
    ],
    
    # BBM V2 新增 - 能源/地产/公用（2只新）
    "bbm_utilities": [
        "华润置地",      # 新
        "长江电力"       # 新
        # 中石油（暂不加入，波动性大）
    ]
}

# API配置
API_CONFIG = {
    "tencent_finance": {
        "base_url": "https://web.ifzq.gtimg.cn",
        "timeout": 10,
        "max_retries": 3
    },
    "eastmoney": {
        "base_url": "https://push2.eastmoney.com",
        "timeout": 10,
        "max_retries": 3
    }
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


class MaxRetriesExceeded(Exception):
    """超过最大重试次数"""
    pass


def request_with_retry(url: str, max_retries: int = 3, timeout: int = 10) -> dict:
    """
    带重试机制的HTTP请求
    
    Args:
        url: 请求URL
        max_retries: 最大重试次数
        timeout: 超时时间(秒)
        
    Returns:
        JSON响应数据
        
    Raises:
        MaxRetriesExceeded: 超过最大重试次数
    """
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            if attempt == max_retries - 1:
                raise MaxRetriesExceeded(f"请求失败({max_retries}次尝试): {e}")
            # 指数退避 + 随机抖动
            sleep_time = (2 ** attempt) + random.uniform(0, 1)
            time.sleep(sleep_time)
    return None


def get_symbols_by_tier() -> Dict[str, List[str]]:
    """
    获取按分层分类的标的列表
    
    Returns:
        {
            "core": [...],      # 核心持仓
            "satellite": [...], # 卫星持仓
            "swing": [...]      # 机动仓位
        }
    """
    return SYMBOLS_CONFIG.copy()


def get_all_symbols() -> List[str]:
    """获取所有标的列表"""
    all_symbols = []
    for tier in SYMBOLS_CONFIG.values():
        all_symbols.extend(tier)
    return all_symbols


def get_symbol_tier(symbol: str) -> Optional[str]:
    """获取标的所属分层"""
    for tier, symbols in SYMBOLS_CONFIG.items():
        if symbol in symbols:
            return tier
    return None


if __name__ == "__main__":
    # 测试
    print("标的分层配置:")
    for tier, symbols in get_symbols_by_tier().items():
        print(f"  {tier}: {symbols}")
    print(f"\n总计: {len(get_all_symbols())} 只标的")
