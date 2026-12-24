#!/usr/bin/env python3
"""
复权检测模块 - 检测股票是否发生分红/拆股/合股
用于判断是否需要全量重新抓取数据
"""

import os
import sys
from typing import Dict, List, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_tools.modules.core.db_helper import MarketKlinesDB


def detect_adjustment_change(symbol: str, new_data: List[Dict], threshold: float = 0.05) -> Tuple[bool, str]:
    """
    检测是否发生复权变化
    
    逻辑：
    1. 从SQLite获取历史数据（最新一条）
    2. 与新数据的第一条对比
    3. 如果价格差异超过阈值（5%），判定为复权变化
    
    Args:
        symbol: 标的代码
        new_data: 新抓取的数据（按时间正序）
        threshold: 价格差异阈值（默认5%）
    
    Returns:
        (是否发生复权变化, 原因说明)
    """
    if not new_data:
        return False, "无新数据"
    
    # 从SQLite获取历史数据
    history_data = MarketKlinesDB.get_klines(symbol, limit=10)
    
    if not history_data:
        # 没有历史数据，不需要检测
        return False, "无历史数据"
    
    # 获取历史数据的最新一条
    latest_history = history_data[-1] if history_data else None
    if not latest_history:
        return False, "无法获取历史数据"
    
    # 获取新数据的第一条（最早的）
    earliest_new = new_data[0] if new_data else None
    if not earliest_new:
        return False, "无法获取新数据"
    
    # 检查日期是否连续
    history_date = latest_history.get('date', '')
    new_date = earliest_new.get('date', '')
    
    # 如果日期相同，说明是同一批数据，不需要检测
    if history_date == new_date:
        return False, "日期相同，数据已存在"
    
    # 计算价格差异
    history_close = float(latest_history.get('close', 0))
    new_close = float(earliest_new.get('close', 0))
    
    if history_close == 0 or new_close == 0:
        return False, "价格数据异常"
    
    # 计算价格变化比例
    price_change_ratio = abs(new_close - history_close) / history_close
    
    # 判断是否超过阈值
    if price_change_ratio > threshold:
        # 发生复权变化
        change_type = "大涨" if new_close > history_close else "大跌"
        return True, f"检测到{change_type}{price_change_ratio*100:.1f}%（{history_close}→{new_close}），可能发生复权变化"
    
    return False, f"价格变化{price_change_ratio*100:.2f}%，正常波动"


def should_full_refetch(symbol: str, new_data: List[Dict]) -> Tuple[bool, str]:
    """
    判断是否需要全量重新抓取
    
    Returns:
        (是否需要全量抓取, 原因说明)
    """
    # 检测复权变化
    is_adjusted, reason = detect_adjustment_change(symbol, new_data)
    
    if is_adjusted:
        return True, reason
    
    # 检查数据完整性
    history_count = MarketKlinesDB.count_records(symbol)
    if history_count < 100:
        return True, f"历史数据不足（仅{history_count}条），需要全量抓取"
    
    # 检查数据连续性
    latest_date = MarketKlinesDB.get_latest_date(symbol)
    if not latest_date:
        return True, "无法获取最新日期，需要全量抓取"
    
    return False, "数据正常，使用增量更新"


def check_all_symbols_adjustment(symbols: List[str]) -> Dict[str, Dict]:
    """
    批量检查多个标的的复权情况
    
    Returns:
        {symbol: {"need_full": bool, "reason": str}}
    """
    results = {}
    
    for symbol in symbols:
        # 获取历史数据
        history_data = MarketKlinesDB.get_klines(symbol, limit=10)
        
        # 判断是否需要全量抓取
        need_full, reason = should_full_refetch(symbol, history_data)
        
        results[symbol] = {
            "need_full": need_full,
            "reason": reason
        }
    
    return results


if __name__ == "__main__":
    # 测试
    print("="*60)
    print("📊 复权检测模块测试")
    print("="*60)
    
    # 测试单个标的
    symbol = "A500ETF南方"
    history_data = MarketKlinesDB.get_klines(symbol, limit=10)
    
    print(f"\n测试标的: {symbol}")
    print(f"历史数据: {len(history_data)}条")
    
    need_full, reason = should_full_refetch(symbol, history_data)
    
    print(f"\n检测结果:")
    print(f"  - 需要全量抓取: {need_full}")
    print(f"  - 原因: {reason}")
    
    print("\n" + "="*60)
