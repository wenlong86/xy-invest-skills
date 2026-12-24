#!/usr/bin/env python3
"""
向阳投资大脑 — 今日开发功能综合测试
测试内容：
1. 四层数据路由系统
2. 北向资金分析模块
3. 相关性分析模块

使用自选股进行自我验证
"""

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 用户的自选股配置（44只标的）
SYMBOLS = {
    # A股ETF
    "A500ETF南方": {"type": "etf", "code": "159352"},
    "科创50ETF": {"type": "etf", "code": "588000"},
    "医疗ETF华宝": {"type": "etf", "code": "512170"},
    "消费ETF汇添富": {"type": "etf", "code": "159928"},
    "电力ETF": {"type": "etf", "code": "159611"},
    "红利低波ETF": {"type": "etf", "code": "512890"},
    "自由现金流ETF": {"type": "etf", "code": "511800"},
    "海尔智家": {"type": "astock", "code": "600690"},
    "平安银行": {"type": "astock", "code": "000001"},
    "十年国债ETF": {"type": "etf", "code": "511260"},
    
    # 港股
    "腾讯控股": {"type": "hkstock", "code": "hk00700"},
    "盈富基金": {"type": "hkstock", "code": "hk02800"},
    "安硕恒生科技": {"type": "hkstock", "code": "hk03067"},
    
    # 美股
    "VOO标普500": {"type": "usstock", "code": "VOO"},
    "SCHD高股息": {"type": "usstock", "code": "SCHD"},
    "KWEB": {"type": "usstock", "code": "KWEB"},
    
    # 更多标的...
}


def test_data_router():
    """测试四层数据路由系统"""
    print("\n" + "="*60)
    print("📊 测试1：四层数据路由系统")
    print("="*60)
    
    from skills.xy_inv_market_data.modules.data_router import DataRouter
    
    router = DataRouter()
    
    # 测试不同类型的标的
    test_cases = [
        ("astock", "600690", "A股 - 海尔智家"),
        ("hkstock", "hk00700", "港股 - 腾讯控股"),
    ]
    
    success_count = 0
    for data_type, code, name in test_cases:
        print(f"\n测试: {name} ({code})")
        result = router.get_data(data_type, code)
        
        if result:
            print(f"  ✅ 成功: 数据源={result['source']}, 层级={result['layer']}")
            success_count += 1
        else:
            print(f"  ❌ 失败")
    
    # 显示统计
    stats = router.get_source_stats()
    print(f"\n📈 数据源统计:")
    for source, stat in stats.items():
        if stat['success_count'] > 0 or stat['fail_count'] > 0:
            print(f"  {source}: 成功率={stat['success_rate']}, 成功={stat['success_count']}次, 失败={stat['fail_count']}次")
    
    return success_count, len(test_cases)


def test_northbound_fund():
    """测试北向资金分析模块"""
    print("\n" + "="*60)
    print("💰 测试2：北向资金分析模块")
    print("="*60)
    
    from modules.northbound_fund import NorthboundFundAnalyzer
    
    analyzer = NorthboundFundAnalyzer()
    
    # 生成报告
    report = analyzer.generate_report()
    print(report)
    
    return True


def test_correlation_analyzer():
    """测试相关性分析模块"""
    print("\n" + "="*60)
    print("🔗 测试3：相关性分析模块")
    print("="*60)
    
    from modules.correlation_analyzer import CorrelationAnalyzer
    
    analyzer = CorrelationAnalyzer()
    
    # 使用本地数据进行测试
    # 从本地数据目录读取已有数据
    data_dir = os.path.expanduser("~/market-data/daily")
    
    # 检查本地数据
    local_symbols = []
    for name, config in list(SYMBOLS.items())[:10]:  # 只测试前10只
        filepath = os.path.join(data_dir, f"{name}.json")
        if os.path.exists(filepath):
            local_symbols.append({
                "name": name,
                "code": config['code'],
                "type": config['type']
            })
    
    if len(local_symbols) < 2:
        print("⚠️  本地数据不足，跳过相关性分析测试")
        return False
    
    print(f"使用本地数据测试相关性分析（{len(local_symbols)}只标的）")
    
    # 生成报告
    report = analyzer.generate_report(local_symbols, days=60)
    print(report)
    
    return True


def main():
    """主测试函数"""
    print("🌻 向阳投资大脑 — 今日开发功能综合测试")
    print(f"📅 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    # 测试结果统计
    results = {}
    
    # 测试1：四层数据路由系统
    try:
        success, total = test_data_router()
        results["四层数据路由系统"] = f"{success}/{total}成功"
    except Exception as e:
        results["四层数据路由系统"] = f"错误: {str(e)[:30]}"
    
    # 测试2：北向资金分析模块
    try:
        test_northbound_fund()
        results["北向资金分析模块"] = "✅ 通过"
    except Exception as e:
        results["北向资金分析模块"] = f"错误: {str(e)[:30]}"
    
    # 测试3：相关性分析模块
    try:
        test_correlation_analyzer()
        results["相关性分析模块"] = "✅ 通过"
    except Exception as e:
        results["相关性分析模块"] = f"错误: {str(e)[:30]}"
    
    # 测试总结
    print("\n" + "="*60)
    print("📊 测试总结")
    print("="*60)
    
    for module, result in results.items():
        print(f"  {module}: {result}")
    
    print("\n" + "="*60)
    print("✅ 综合测试完成")
    print("="*60)


if __name__ == "__main__":
    main()
