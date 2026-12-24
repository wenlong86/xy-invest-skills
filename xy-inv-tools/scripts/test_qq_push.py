#!/usr/bin/env python3
"""
测试QQ推送表格格式
验证Markdown表格在QQ中正确显示为ASCII表格
"""

import sys
import os

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from modules.utils.report_push_preprocessor import preprocess_report_for_channel


# 测试报告内容（包含多个表格）
test_report = """#🐴 运营成长日报 | 2026-06-10（测试版）

> 测试QQ表格格式转换效果

---

## 【一、今日执行摘要】

### 代码合并轮次（3轮）

| 时间 | 轮次 | commits | 关键发现 |
|------|------|---------|---------|
| 04:21 | 第1轮 | 1 | 测试表格转换 |
| 12:20 | 第2轮 | 2 | ASCII表格显示 |
| 20:20 | 第3轮 | 1 | 验证效果 |

### 任务完成情况

| 任务 | 状态 | 说明 |
|------|------|------|
| QQ表格格式 | ✅ | 已完成ASCII表格转换 |
| 测试推送 | 🔄 | 进行中 |

---

## 【二、策略信号表格】

| 标的 | 评分 | 信号 | 建议 |
|------|------|------|------|
| 腾讯控股 | 85分 | 强烈买入 🚀 | 加仓 |
| 茅台 | 72分 | 偏多 📈 | 关注 |
| 苹果 | 60分 | 观望 ⚪ | 持有 |

---

**测试说明**：
- ✅ 表格已自动转换为ASCII格式
- ✅ 支持中英文混排
- ✅ 自动计算列宽对齐
"""

print("=" * 60)
print("测试QQ推送表格格式转换")
print("=" * 60)

print("\n【原始Markdown格式】")
print(test_report)

print("\n【转换后ASCII表格格式（QQ专用）】")
qq_report = preprocess_report_for_channel(test_report, 'qqbot')
print(qq_report)

# 保存测试报告到临时文件
test_file = "/tmp/test_qq_table_report.txt"
with open(test_file, 'w', encoding='utf-8') as f:
    f.write(qq_report)

print("\n" + "=" * 60)
print(f"✅ 测试报告已保存到: {test_file}")
print("=" * 60)
