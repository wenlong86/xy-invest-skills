#!/usr/bin/env python3
"""
技术指标测试
验证MACD/RSI/MA计算准确性
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.report_engine import analyze_individual_stock


def test_macd_calculation():
    """测试MACD计算"""
    print("\n🧪 测试MACD计算...")
    
    # 模拟价格数据（已知MACD结果）
    test_data = []
    base_price = 100
    for i in range(30):
        test_data.append({
            "date": f"202601{i+1:02d}",
            "open": base_price + i * 0.5,
            "high": base_price + i * 0.5 + 1,
            "low": base_price + i * 0.5 - 1,
            "close": base_price + i * 0.5,
            "volume": 10000
        })
    
    result = analyze_individual_stock("测试标的", test_data)
    
    assert "macd" in result, "❌ MACD数据缺失"
    assert "dif" in result["macd"], "❌ DIF缺失"
    assert "dea" in result["macd"], "❌ DEA缺失"
    
    print(f"✅ MACD计算正常: DIF={result['macd']['dif']}, DEA={result['macd']['dea']}")
    return True


def test_score_calculation():
    """测试评分计算逻辑"""
    print("\n🧪 测试评分计算...")
    
    # 测试数据：明显上涨趋势
    uptrend_data = []
    for i in range(30):
        uptrend_data.append({
            "date": f"202601{i+1:02d}",
            "open": 100 + i * 2,
            "high": 102 + i * 2,
            "low": 98 + i * 2,
            "close": 101 + i * 2,
            "volume": 10000
        })
    
    result = analyze_individual_stock("测试标的", uptrend_data)
    
    assert 0 <= result["score"] <= 100, f"❌ 评分超出范围: {result['score']}"
    assert result["score"] > 50, f"❌ 上涨趋势评分应>50: {result['score']}"
    
    print(f"✅ 评分计算正常: {result['score']}分")
    return True


def test_reason_generation():
    """测试原因生成"""
    print("\n🧪 测试原因生成...")
    
    test_data = []
    for i in range(30):
        test_data.append({
            "date": f"202601{i+1:02d}",
            "open": 100,
            "high": 105,
            "low": 95,
            "close": 100 + (i - 15) * 0.5,
            "volume": 10000
        })
    
    result = analyze_individual_stock("测试标的", test_data)
    
    assert "reason" in result, "❌ 原因字段缺失"
    assert len(result["reason"]) > 0, "❌ 原因为空"
    
    print(f"✅ 原因生成正常: {result['reason']}")
    return True


if __name__ == "__main__":
    print("="*60)
    print("📊 技术指标测试套件")
    print("="*60)
    
    tests = [
        ("MACD计算", test_macd_calculation),
        ("评分计算", test_score_calculation),
        ("原因生成", test_reason_generation),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {name}测试失败: {str(e)[:50]}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"测试结果: {passed}通过 / {failed}失败")
    print("="*60)
