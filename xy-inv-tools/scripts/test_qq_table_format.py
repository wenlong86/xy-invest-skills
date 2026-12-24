#!/usr/bin/env python3
"""
测试QQ表格格式化功能
验证Markdown表格到ASCII表格的转换
"""

import sys
import os

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from modules.utils.qq_table_formatter import markdown_to_ascii_table, format_simple_table
from modules.utils.report_push_preprocessor import preprocess_report_for_channel


def test_markdown_conversion():
    """测试Markdown表格转换"""
    print("=" * 60)
    print("测试1: Markdown表格转换")
    print("=" * 60)
    
    markdown_table = """
| 标的 | 价格 | 涨跌幅 |
|------|------|--------|
| 腾讯控股 | 380.20 | +2.5% |
| 苹果 | 195.89 | +1.2% |
"""
    
    ascii_table = markdown_to_ascii_table(markdown_table)
    print("原始Markdown:")
    print(markdown_table)
    print("\n转换后ASCII表格:")
    print(ascii_table)


def test_direct_generation():
    """测试直接生成ASCII表格"""
    print("\n" + "=" * 60)
    print("测试2: 直接生成ASCII表格")
    print("=" * 60)
    
    headers = ["股票名称", "评分", "信号", "持仓", "建议"]
    rows = [
        ["腾讯控股", "85分", "强烈买入 🚀", "15%", "20%"],
        ["茅台", "72分", "偏多 📈", "0%", "15%"],
        ["苹果", "60分", "观望 ⚪", "8%", "10%"],
    ]
    
    ascii_table = format_simple_table(headers, rows)
    print(ascii_table)


def test_report_preprocessing():
    """测试报告预处理"""
    print("\n" + "=" * 60)
    print("测试3: 报告预处理（根据渠道自动转换）")
    print("=" * 60)
    
    report = """
📊 每日早报 | 2026-06-10

**市场情绪概览**

| 市场 | 点位 | 涨跌 |
|------|------|------|
| A股 | 3245 | +1.2% |
| 港股 | 18523 | -0.5% |

---

**策略信号**

| 标的 | 评分 | 信号 |
|------|------|------|
| 腾讯 | 85 | 买入 |
"""
    
    print("\n原始报告:")
    print(report)
    
    print("\n--- QQ渠道输出 ---")
    qq_report = preprocess_report_for_channel(report, 'qqbot')
    print(qq_report)
    
    print("\n--- 飞书渠道输出（保持原格式）---")
    feishu_report = preprocess_report_for_channel(report, 'feishu')
    print(feishu_report)


def test_complex_table():
    """测试复杂表格（多列、中英文混排）"""
    print("\n" + "=" * 60)
    print("测试4: 复杂表格（多列、中英文混排）")
    print("=" * 60)
    
    markdown = """
| 序号 | 标的名称 | 英文代码 | 当前价格 | 涨跌幅(%) | 评分 | 综合信号 | 操作建议 |
|------|---------|---------|---------|----------|------|---------|----------|
| 1 | 腾讯控股 | 00700.HK | 380.20 | +2.5% | 85分 | 强烈买入 🚀 | 加仓4.8% |
| 2 | 贵州茅台 | 600519.SH | 1856.00 | +1.8% | 72分 | 偏多 📈 | 建仓15% |
| 3 | 苹果公司 | AAPL | 195.89 | +0.8% | 60分 | 观望 ⚪ | 持有 |
"""
    
    ascii_table = markdown_to_ascii_table(markdown)
    print(ascii_table)


if __name__ == '__main__':
    test_markdown_conversion()
    test_direct_generation()
    test_report_preprocessing()
    test_complex_table()
    
    print("\n" + "=" * 60)
    print("✅ 所有测试完成")
    print("=" * 60)
