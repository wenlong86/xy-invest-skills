#!/usr/bin/env python3
"""
向阳投资大脑 — 数据质量检查工具
检查数据是否有效（非nan、非0、非None）
"""

import math
from typing import Any, Dict, List, Optional


def is_valid_number(value: Any) -> bool:
    """检查是否为有效的数字（非nan、非None、非inf）"""
    if value is None:
        return False
    if isinstance(value, (int, float)):
        if math.isnan(value) or math.isinf(value):
            return False
        return True
    return False


def is_valid_percentage(value: float, min_val: float = -100.0, max_val: float = 100.0) -> bool:
    """检查百分比是否在合理范围内"""
    if not is_valid_number(value):
        return False
    return min_val <= value <= max_val


def validate_northbound_data(data: Dict) -> Dict:
    """
    验证北向资金数据
    
    Returns:
        {
            "is_valid": bool,
            "reason": str,
            "data": Dict (如果有效)
        }
    """
    if not data:
        return {
            "is_valid": False,
            "reason": "数据为空"
        }
    
    # 检查汇总数据
    summary = data.get('summary', {})
    
    # 检查当日数据
    today = summary.get('today')
    if not is_valid_number(today):
        return {
            "is_valid": False,
            "reason": "当日数据无效（nan或None）"
        }
    
    # 检查是否为0（可能是数据源问题）
    if abs(today) < 1:  # 小于1元，可能数据有问题
        return {
            "is_valid": False,
            "reason": "当日数据接近0，可能是数据源问题"
        }
    
    # 检查数据条数
    data_list = data.get('data', [])
    if len(data_list) < 5:
        return {
            "is_valid": False,
            "reason": f"数据条数不足（仅{len(data_list)}条）"
        }
    
    # 检查数据质量（是否有超过50%的数据为0或nan）
    invalid_count = 0
    for item in data_list:
        if not is_valid_number(item.get('net_inflow')):
            invalid_count += 1
    
    if invalid_count / len(data_list) > 0.5:
        return {
            "is_valid": False,
            "reason": f"超过50%的数据无效（{invalid_count}/{len(data_list)}）"
        }
    
    return {
        "is_valid": True,
        "reason": "数据有效",
        "data": data
    }


def validate_realtime_quote(data: Dict) -> Dict:
    """
    验证实时行情数据
    
    Returns:
        {
            "is_valid": bool,
            "reason": str,
            "data": Dict (如果有效)
        }
    """
    if not data:
        return {
            "is_valid": False,
            "reason": "数据为空"
        }
    
    # 检查价格
    price = data.get('price')
    if not is_valid_number(price) or price <= 0:
        return {
            "is_valid": False,
            "reason": "价格无效（<=0或nan）"
        }
    
    # 检查涨跌幅
    change_pct = data.get('change_pct')
    if not is_valid_percentage(change_pct, -20.0, 20.0):  # 单日涨跌幅不超过20%
        return {
            "is_valid": False,
            "reason": "涨跌幅超出合理范围"
        }
    
    return {
        "is_valid": True,
        "reason": "数据有效",
        "data": data
    }


def print_data_quality_report(northbound_data: Optional[Dict], realtime_data: Dict[str, Dict]):
    """打印数据质量报告"""
    print("\n" + "="*60)
    print("📊 数据质量检查报告")
    print("="*60)
    
    # 北向资金数据检查
    print("\n💰 北向资金数据:")
    if northbound_data:
        validation = validate_northbound_data(northbound_data)
        if validation['is_valid']:
            print("  ✅ 数据有效")
        else:
            print(f"  ❌ 数据无效: {validation['reason']}")
    else:
        print("  ⚠️  无数据")
    
    # 实时行情数据检查
    print("\n📊 实时行情数据:")
    valid_count = 0
    invalid_count = 0
    
    for symbol, data in realtime_data.items():
        validation = validate_realtime_quote(data)
        if validation['is_valid']:
            print(f"  ✅ {symbol}: 价格={data['price']}, 涨跌={data['change_pct']:+.2f}%")
            valid_count += 1
        else:
            print(f"  ❌ {symbol}: {validation['reason']}")
            invalid_count += 1
    
    print(f"\n📈 统计: 有效{valid_count}只, 无效{invalid_count}只")
    print("="*60)


if __name__ == "__main__":
    # 测试数据质量检查
    print("🧪 测试数据质量检查工具")
    
    # 测试北向资金数据（模拟nan）
    test_northbound = {
        "summary": {
            "today": float('nan'),
            "day3": float('nan'),
            "day5": float('nan')
        },
        "data": []
    }
    
    validation = validate_northbound_data(test_northbound)
    print(f"\n北向资金数据验证: {validation}")
    
    # 测试实时行情数据
    test_realtime = {
        "海尔智家": {"price": 21.53, "change_pct": -0.51},
        "宁德时代": {"price": 436.0, "change_pct": -2.02},
        "测试标的": {"price": -1, "change_pct": 0}  # 无效数据
    }
    
    print_data_quality_report(test_northbound, test_realtime)
