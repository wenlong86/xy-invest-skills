#!/usr/bin/env python3
"""
报告推送预处理工具
针对QQ渠道自动转换Markdown表格为ASCII表格

问题背景：
- QQ机器人发送纯文本消息，不支持Markdown表格渲染
- 需要在推送前自动转换格式

解决方案：
- 在推送前检测目标渠道
- 如果是QQ渠道，自动转换Markdown表格为ASCII表格
- 其他渠道保持原Markdown格式
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from modules.utils.qq_table_formatter import markdown_to_ascii_table


def preprocess_report_for_qq(report_content: str) -> str:
    """
    为QQ渠道预处理报告内容
    
    Args:
        report_content: 原始报告内容（Markdown格式）
    
    Returns:
        处理后的报告内容（ASCII表格格式）
    """
    return markdown_to_ascii_table(report_content)


def preprocess_report_for_channel(report_content: str, channel_type: str) -> str:
    """
    根据渠道类型预处理报告内容
    
    Args:
        report_content: 原始报告内容
        channel_type: 渠道类型（qq/feishu/wechat等）
    
    Returns:
        处理后的报告内容
    """
    # QQ渠道：转换表格为ASCII格式
    if channel_type == 'qqbot':
        return preprocess_report_for_qq(report_content)
    
    # 其他渠道：保持原格式
    return report_content


# 测试示例
if __name__ == '__main__':
    # 测试报告内容
    test_report = """
📊 每日早报 | 2026-06-10 星期一 08:30

**📊 市场情绪概览**

| 市场 | 当前点位 | 涨跌幅 | 涨跌比 | 情绪评分 | 情绪状态 |
|------|---------|--------|--------|----------|----------|
| A股 | 3245.67 | +1.2% | 2300:1800 | 65分 | 偏热 |
| 港股 | 18523.45 | -0.5% | 450:550 | 45分 | 偏冷 |

---

**🎯 策略信号**

| 股票名称 | 综合评分 | 综合信号 | 实盘持仓 | 建议持仓 | 操作建议 |
|---------|---------|---------|---------|---------|----------|
| 腾讯控股 ★ | 85分 | 强烈买入 🚀 | 15.2% | 20% | 加仓4.8% |
| 茅台 | 72分 | 偏多 📈 | 0% | 15% | 建仓15% |
| 苹果 | 60分 | 观望 ⚪ | 8.5% | 10% | 持有 |
"""
    
    print("=== 原始Markdown格式 ===")
    print(test_report)
    
    print("\n=== QQ渠道（ASCII表格格式）===")
    qq_report = preprocess_report_for_channel(test_report, 'qqbot')
    print(qq_report)
    
    print("\n=== 飞书渠道（保持Markdown格式）===")
    feishu_report = preprocess_report_for_channel(test_report, 'feishu')
    print(feishu_report)
