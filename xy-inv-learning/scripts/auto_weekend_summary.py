#!/usr/bin/env python3
"""
周末学习综合报告生成器
周六运行：综合分析本周学习成果，生成周度学习报告

功能：
1. 汇总本周（周一到周五）的学习成果
2. 分析学习覆盖率和技术面提升
3. 生成周末学习报告
4. 输出到 learning_accumulator/weekly/

cron 配置：0 21 * * 6 (每周六 21:00)
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

# 设置路径
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

from modules.core.path_config import configure_path, PROJECT_ROOT
configure_path()

# 学习报告目录
LEARNING_ACCUMULATOR = os.path.join(PROJECT_ROOT, "data", "openclaw", "learning_accumulator")
DATA_EXPLORATION = os.path.join(PROJECT_ROOT, "data", "openclaw", "data_exploration")
WEEKLY_DIR = os.path.join(LEARNING_ACCUMULATOR, "weekly")


def get_week_dates():
    """获取本周一到周五的日期"""
    today = datetime.now()
    # 获取本周一
    monday = today - timedelta(days=today.weekday())
    week_dates = []
    for i in range(5):  # 周一到周五
        week_dates.append((monday + timedelta(days=i)).strftime("%Y-%m-%d"))
    return week_dates


def read_file(filepath):
    """读取文件内容"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except:
        return None


def count_files_with_content(directory, prefix, subdirs=None):
    """统计有内容的文件数量"""
    count = 0
    dates = get_week_dates()
    
    for date in dates:
        if subdirs:
            for subdir in subdirs:
                filepath = os.path.join(directory, subdir, f"{date}_{prefix}")
                if os.path.exists(filepath):
                    content = read_file(filepath)
                    if content and len(content.strip()) > 50:
                        count += 1
                        break
        else:
            filepath = os.path.join(directory, f"{date}_{prefix}")
            if os.path.exists(filepath):
                content = read_file(filepath)
                if content and len(content.strip()) > 50:
                    count += 1
    return count


def collect_week_summary():
    """汇总本周学习成果"""
    week_dates = get_week_dates()
    summary = {
        "技术指标学习": [],
        "市场复盘": [],
        "数据源探索": [],
        "自选股筛选": []
    }
    
    # 统计各项学习任务的完成情况
    for date in week_dates:
        # 技术指标学习
        tech_file = os.path.join(LEARNING_ACCUMULATOR, "technical_indicators", f"{date}_学习记录.md")
        if os.path.exists(tech_file):
            content = read_file(tech_file)
            if content and len(content.strip()) > 50:
                summary["技术指标学习"].append(date)
        
        # 市场复盘
        review_file = os.path.join(LEARNING_ACCUMULATOR, "market_review", f"{date}_市场复盘.md")
        if os.path.exists(review_file):
            content = read_file(review_file)
            if content and len(content.strip()) > 50:
                summary["市场复盘"].append(date)
        
        # 数据源探索
        explore_file = os.path.join(DATA_EXPLORATION, "daily", f"{date}_数据源探索.md")
        if os.path.exists(explore_file):
            content = read_file(explore_file)
            if content and len(content.strip()) > 50:
                summary["数据源探索"].append(date)
        
        # 自选股筛选
        screener_file = os.path.join(DATA_EXPLORATION, "screened_stocks", f"{date}_筛选结果.json")
        if os.path.exists(screener_file):
            content = read_file(screener_file)
            if content and len(content.strip()) > 50:
                summary["自选股筛选"].append(date)
    
    return summary


def generate_weekend_report():
    """生成周末学习综合报告"""
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    week_dates = get_week_dates()
    week_start = week_dates[0]
    week_end = week_dates[4]
    
    # 汇总本周学习成果
    summary = collect_week_summary()
    
    # 统计
    tech_count = len(summary["技术指标学习"])
    review_count = len(summary["市场复盘"])
    explore_count = len(summary["数据源探索"])
    screener_count = len(summary["自选股筛选"])
    
    # 构建报告
    report = f"""# 周末学习综合报告
**生成日期**: {today_str}
**统计周期**: {week_start} ~ {week_end}（本周一到周五）

## 📊 本周学习完成情况

| 学习任务 | 计划执行 | 实际完成 | 完成率 |
|---------|---------|---------|--------|
| 技术指标学习 | 3次(周一/三/五) | {tech_count}次 | {tech_count}/3 |
| 市场复盘 | 5次(每日) | {review_count}次 | {review_count}/5 |
| 数据源探索 | 2次(周二/四) | {explore_count}次 | {explore_count}/2 |
| 自选股筛选 | 1次(周六) | {screener_count}次 | {screener_count}/1 |

## 📈 各任务执行明细

### 技术指标学习（周一、三、五 22:00）
- 计划：3次/周
- 完成：{tech_count}次
- {f"完成日期：{', '.join(summary['技术指标学习'])}" if summary['技术指标学习'] else '⚠️ 本周无完成'}

### 市场复盘（交易日 19:00）
- 计划：5次/周（周一至周五）
- 完成：{review_count}次
- {f"完成日期：{', '.join(summary['市场复盘'])}" if summary['市场复盘'] else '⚠️ 本周无完成'}

### 数据源探索（周二、四 22:00）
- 计划：2次/周
- 完成：{explore_count}次
- {f"完成日期：{', '.join(summary['数据源探索'])}" if summary['数据源探索'] else '⚠️ 本周无完成'}

### 自选股筛选（周六 21:00）
- 计划：1次/周
- 完成：{screener_count}次
- {f"完成日期：{', '.join(summary['自选股筛选'])}" if summary['自选股筛选'] else '⚠️ 本周无完成'}

## 💡 下周改进建议

"""
    # 根据完成率给出建议
    total_planned = 3 + 5 + 2 + 1
    total_completed = tech_count + review_count + explore_count + screener_count
    completion_rate = total_completed / total_planned * 100 if total_planned > 0 else 0
    
    if completion_rate >= 80:
        report += f"- ✅ 本周学习完成率 {completion_rate:.0f}%，继续保持！\n"
    elif completion_rate >= 50:
        report += f"- ⚠️ 本周学习完成率 {completion_rate:.0f}%，注意查漏补缺\n"
    else:
        report += f"- 🔴 本周学习完成率 {completion_rate:.0f}%，需要重点关注\n"
    
    # 具体建议
    if tech_count < 3:
        report += "- 📈 技术指标学习：周一/三/五记得检查学习脚本是否正常运行\n"
    if review_count < 5:
        report += "- 📊 市场复盘：交易日19:00记得检查是否有新复盘\n"
    if explore_count < 2:
        report += "- 🔍 数据源探索：周二/四22:00检查探索日志\n"
    
    report += f"""
## 🎯 周末学习内容

周六新增以下学习任务：
1. **周末综合复盘** - 汇总分析本周市场走势和技术指标学习成果
2. **自选股周度筛选** - 对64只自选股进行周度技术面分析

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    return report


def main():
    print("=" * 60)
    print("📚 周末学习综合报告生成器")
    print("=" * 60)
    
    # 创建周末报告目录
    os.makedirs(WEEKLY_DIR, exist_ok=True)
    
    # 生成报告
    report = generate_weekend_report()
    print(report)
    
    # 保存报告
    today = datetime.now().strftime("%Y-%m-%d")
    output_file = os.path.join(WEEKLY_DIR, f"{today}_周末学习报告.md")
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(report)
    
    print(f"\n✅ 报告已保存: {output_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()