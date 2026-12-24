#!/usr/bin/env python3
"""
改进项自动分析脚本
功能：分析当天日志，识别问题，提出改进建议，自动添加到专项管理文档
"""

import sys
import os
import json
from datetime import datetime, timedelta
from collections import Counter

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from skills.xy_inv_tools.modules.core.path_config import configure_path, LOGS_PATH
configure_path()

PROGRESS_DIR = os.path.join(LOGS_PATH, "daily_progress")
SPECIAL_PROJECTS_FILE = os.path.join(PROJECT_ROOT, "docs/owner/专项管理.md")


def analyze_daily_progress(date_str=None):
    """
    分析指定日期的任务执行情况

    Args:
        date_str: 日期字符串（YYYY-MM-DD），默认为今天

    Returns:
        分析结果（问题列表、改进建议）
    """
    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")

    # 读取日志
    log_file = os.path.join(PROGRESS_DIR, f"{date_str}.json")
    if not os.path.exists(log_file):
        return {"error": f"日志文件不存在：{log_file}"}

    with open(log_file, 'r', encoding='utf-8') as f:
        records = json.load(f)

    # 分析统计
    total_tasks = len(records)
    if total_tasks == 0:
        return {"error": "当天无任务执行记录"}

    # 统计服务类型
    services = [r.get('service', 'unknown') for r in records]
    service_counts = Counter(services)

    # 统计状态
    statuses = [r.get('status', 'unknown') for r in records]
    status_counts = Counter(statuses)

    # 计算完成率
    expected_tasks = 25  # 预期任务数
    completion_rate = (total_tasks / expected_tasks * 100) if expected_tasks > 0 else 0

    # 识别问题
    issues = []

    # 问题1：任务完成率低
    if completion_rate < 50:
        issues.append({
            "type": "任务完成率低",
            "severity": "high",
            "description": f"任务完成率仅{completion_rate:.1f}%（{total_tasks}/{expected_tasks}）",
            "suggestion": "检查定时任务是否正常执行，脚本是否添加日志记录"
        })
    elif completion_rate < 80:
        issues.append({
            "type": "任务完成率偏低",
            "severity": "medium",
            "description": f"任务完成率{completion_rate:.1f}%（{total_tasks}/{expected_tasks}）",
            "suggestion": "检查缺失的任务，添加日志记录"
        })

    # 问题2：某些服务类型任务缺失
    expected_services = ['data_fetch', 'report', 'risk', 'git', 'learning', 'operations']
    missing_services = [s for s in expected_services if s not in service_counts]

    if missing_services:
        issues.append({
            "type": "服务类型缺失",
            "severity": "medium",
            "description": f"缺失服务类型：{', '.join(missing_services)}",
            "suggestion": f"检查{', '.join(missing_services)}类型的任务是否正常执行"
        })

    # 问题3：失败任务过多
    failed_count = status_counts.get('failed', 0)
    failed_rate = (failed_count / total_tasks * 100) if total_tasks > 0 else 0

    if failed_rate > 20:
        issues.append({
            "type": "失败任务过多",
            "severity": "high",
            "description": f"失败任务占比{failed_rate:.1f}%（{failed_count}/{total_tasks}）",
            "suggestion": "检查失败任务的错误日志，修复问题"
        })

    # 生成改进建议
    improvements = []
    for issue in issues:
        improvements.append({
            "issue": issue["type"],
            "priority": "P0" if issue["severity"] == "high" else "P1",
            "action": issue["suggestion"],
            "deadline": (datetime.now() + timedelta(days=2 if issue["severity"] == "high" else 5)).strftime("%Y-%m-%d")
        })

    return {
        "date": date_str,
        "total_tasks": total_tasks,
        "expected_tasks": expected_tasks,
        "completion_rate": completion_rate,
        "service_distribution": dict(service_counts),
        "status_distribution": dict(status_counts),
        "issues": issues,
        "improvements": improvements
    }


def add_improvements_to_special_projects(improvements):
    """
    将改进项添加到专项管理文档

    Args:
        improvements: 改进项列表
    """
    if not improvements:
        print("✅ 无需添加改进项")
        return

    # 读取专项管理文档
    if not os.path.exists(SPECIAL_PROJECTS_FILE):
        print(f"❌ 专项管理文档不存在：{SPECIAL_PROJECTS_FILE}")
        return

    with open(SPECIAL_PROJECTS_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 找到P2级专项部分
    p2_section_start = content.find("### P2级（日常优化）")
    if p2_section_start == -1:
        print("❌ 未找到P2级专项部分")
        return

    # 找到表格结束位置（下一个"---"）
    p2_section_end = content.find("\n---", p2_section_start)
    if p2_section_end == -1:
        p2_section_end = len(content)

    # 构建新的改进项内容
    new_improvements_md = "\n\n**自动识别的改进项**：\n"
    for i, imp in enumerate(improvements, 1):
        new_improvements_md += f"{i}. [{imp['priority']}] {imp['issue']} - {imp['action']}（截止：{imp['deadline']}）\n"

    # 插入改进项
    new_content = content[:p2_section_end] + new_improvements_md + content[p2_section_end:]

    # 写回文件
    with open(SPECIAL_PROJECTS_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print(f"✅ 已添加 {len(improvements)} 个改进项到专项管理文档")


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='改进项自动分析脚本')
    parser.add_argument('--date', default=None, help='分析日期（YYYY-MM-DD），默认为今天')
    parser.add_argument('--add', action='store_true', help='将改进项添加到专项管理文档')

    args = parser.parse_args()

    # 分析日志
    print("=" * 60)
    print("改进项自动分析")
    print("=" * 60)

    result = analyze_daily_progress(args.date)

    if "error" in result:
        print(f"❌ {result['error']}")
        sys.exit(1)

    print(f"\n分析日期：{result['date']}")
    print(f"任务总数：{result['total_tasks']}")
    print(f"预期任务数：{result['expected_tasks']}")
    print(f"完成率：{result['completion_rate']:.1f}%")

    print("\n服务类型分布：")
    for service, count in result['service_distribution'].items():
        print(f"  - {service}: {count} 条")

    print("\n状态分布：")
    for status, count in result['status_distribution'].items():
        print(f"  - {status}: {count} 条")

    print("\n识别的问题：")
    if result['issues']:
        for i, issue in enumerate(result['issues'], 1):
            print(f"{i}. [{issue['severity'].upper()}] {issue['type']}")
            print(f"   描述：{issue['description']}")
            print(f"   建议：{issue['suggestion']}")
    else:
        print("✅ 未发现明显问题")

    print("\n改进建议：")
    if result['improvements']:
        for i, imp in enumerate(result['improvements'], 1):
            print(f"{i}. [{imp['priority']}] {imp['issue']}")
            print(f"   行动：{imp['action']}")
            print(f"   截止：{imp['deadline']}")
    else:
        print("✅ 无需改进")

    # 添加到专项管理文档
    if args.add and result['improvements']:
        print("\n" + "=" * 60)
        add_improvements_to_special_projects(result['improvements'])
