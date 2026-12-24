#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
情绪数据采集自测脚本（不写DB，仅验证结构）

📋 配套说明文档：skills/xy-inv-market-data/data/docs/standards/情绪数据采集说明.md
   - 怎么拉的：测试 fetch_sentiment_data_unified 改动后字段是否完整
   - 怎么用：盘前/盘中运行验证；不污染 DB
   - 验证项：limit_up / limit_down 字段是否被正确填充

修改原因：ISSUE-029 补 limit_up/limit_down 字段后，需要不污染DB的验证
问题现象：盘前/盘中跑脚本会写入半天中途数据，破坏DB日聚合一致性
解决方案：单独写自测脚本，调用 fetch_a_stock_sentiment 不调 save_to_db
修改时间：2026-06-17
修改人：[xl]小龙
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 强制openclaw身份
os.environ['XY_INV_IDENTITY'] = 'openclaw'

from fetch_sentiment_data_unified import SentimentDataFetcher


def test_a_stock_sentiment_indicators():
    """验证A股情绪数据采集返回的indicators结构完整"""
    f = SentimentDataFetcher()
    result = f.fetch_a_stock_sentiment()
    if not result:
        print("❌ fetch_a_stock_sentiment 返回 None")
        return False

    indicators = result.get('indicators', {})
    required = ['up_count', 'down_count', 'up_down_ratio',
                'total_amount', 'limit_up', 'limit_down']
    missing = [k for k in required if k not in indicators]
    if missing:
        print(f"❌ 缺失指标: {missing}")
        return False

    print("✅ 所有6个核心指标都存在")
    for k in required:
        v = indicators[k]['value']
        unit = indicators[k]['unit']
        print(f"  - {k}: {v} {unit}")
    return True


if __name__ == '__main__':
    print("=" * 60)
    print("【情绪数据采集自测】")
    print("=" * 60)
    ok = test_a_stock_sentiment_indicators()
    sys.exit(0 if ok else 1)
