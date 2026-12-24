#!/usr/bin/env python3
"""
定时任务健康检查脚本
每天自动验证所有定时任务是否正常执行

修改原因：预期20+任务，实际只记录1个
问题现象：运营成长报告数据不完整，看不到全貌
解决方案：建立定时任务完整性检查机制，自动发现缺失任务
修改时间：2026-06-10
修改人：[xl]小龙
"""

import sys
import os
import json
from datetime import datetime, timedelta
from typing import List, Dict

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from skills.xy_inv_tools.modules.core.path_config import configure_path, LOGS_PATH
configure_path()

LOG_DIR = LOGS_PATH

# 预期的定时任务清单（基于向阳投资大脑架构）
EXPECTED_TASKS = {
    # 数据拉取任务（6个）
    "data_fetch": [
        {"time": "06:00", "name": "数据夜间全量更新"},
        {"time": "09:15", "name": "早盘数据拉取"},
        {"time": "11:30", "name": "午间增量更新"},
        {"time": "13:00", "name": "下午数据拉取"},
        {"time": "15:05", "name": "盘后数据回流"},
        {"time": "18:00", "name": "晚间数据补充"},
    ],
    # 报告生成任务（4个）
    "report": [
        {"time": "08:30", "name": "早报生成"},
        {"time": "12:00", "name": "午报生成"},
        {"time": "18:00", "name": "晚报生成"},
        {"time": "09:00", "name": "周报生成（周六）"},
    ],
    # 风控监控任务（8个，每30分钟）
    "risk": [
        {"time": "09:30", "name": "止损监控"},
        {"time": "10:00", "name": "止损监控"},
        {"time": "10:30", "name": "止损监控"},
        {"time": "11:00", "name": "止损监控"},
        {"time": "13:30", "name": "止损监控"},
        {"time": "14:00", "name": "止损监控"},
        {"time": "14:30", "name": "止损监控"},
        {"time": "15:00", "name": "止损监控"},
    ],
    # Git同步任务（6个）
    "git": [
        {"time": "04:00", "name": "代码合并巡检"},
        {"time": "08:00", "name": "代码合并巡检"},
        {"time": "12:00", "name": "代码合并巡检"},
        {"time": "16:00", "name": "代码合并巡检"},
        {"time": "20:00", "name": "代码合并巡检"},
        {"time": "00:00", "name": "代码合并巡检"},
    ],
    # 学习积累任务（3个）
    "learning": [
        {"time": "02:00", "name": "策略学习"},
        {"time": "02:30", "name": "策略验证"},
        {"time": "每天", "name": "数据源探索"},
    ],
}


def load_daily_progress(date_str: str) -> List[Dict]:
    """加载指定日期的所有进度记录"""
    progress_dirs = [
        os.path.join(LOG_DIR, "daily_progress"),
        os.path.join(LOG_DIR, "daily_progress", "openclaw"),
        os.path.join(LOG_DIR, "hermes", "daily_progress"),
        os.path.join(LOG_DIR, "trae-dev", "daily_progress"),
    ]
    
    all_records = []
    for progress_dir in progress_dirs:
        path = os.path.join(progress_dir, f"{date_str}.json")
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    records = json.load(f)
                    all_records.extend(records)
            except Exception as e:
                print(f"⚠️ 读取 {path} 失败: {e}")
    
    return all_records


def check_task_completion(date_str: str) -> Dict:
    """
    检查定时任务完成情况
    
    Returns:
        {
            "expected_total": 预期任务总数,
            "actual_total": 实际记录总数,
            "completion_rate": 完成率,
            "missing_tasks": 缺失任务列表,
            "found_tasks": 已找到任务列表
        }
    """
    # 加载当天记录
    records = load_daily_progress(date_str)
    
    # 统计预期任务总数
    expected_total = sum(len(tasks) for tasks in EXPECTED_TASKS.values())
    
    # 统计实际记录数
    actual_total = len(records)
    
    # 计算完成率
    completion_rate = (actual_total / expected_total * 100) if expected_total > 0 else 0
    
    # 匹配任务
    found_tasks = []
    missing_tasks = []
    
    for category, tasks in EXPECTED_TASKS.items():
        for task in tasks:
            # 在记录中查找匹配的任务
            task_found = False
            for record in records:
                task_name = record.get("task") or record.get("task_name", "")
                task_time = record.get("time", "")
                
                # 匹配规则：时间匹配 或 任务名包含关键词
                if task_time == task["time"] or task["name"] in task_name:
                    found_tasks.append({
                        "category": category,
                        "time": task["time"],
                        "name": task["name"],
                        "record": record
                    })
                    task_found = True
                    break
            
            if not task_found:
                missing_tasks.append({
                    "category": category,
                    "time": task["time"],
                    "name": task["name"]
                })
    
    return {
        "expected_total": expected_total,
        "actual_total": actual_total,
        "completion_rate": completion_rate,
        "missing_tasks": missing_tasks,
        "found_tasks": found_tasks
    }


def generate_health_report(date_str: str) -> str:
    """生成健康检查报告"""
    result = check_task_completion(date_str)
    
    lines = []
    lines.append(f"# 定时任务健康检查报告 | {date_str}")
    lines.append("")
    lines.append("## 执行概况")
    lines.append("")
    lines.append(f"- **预期任务数**: {result['expected_total']} 个")
    lines.append(f"- **实际记录数**: {result['actual_total']} 个")
    lines.append(f"- **完成率**: {result['completion_rate']:.1f}%")
    lines.append("")
    
    # 缺失任务清单
    if result['missing_tasks']:
        lines.append("## ⚠️ 缺失任务清单")
        lines.append("")
        
        # 按类别分组
        by_category = {}
        for task in result['missing_tasks']:
            category = task['category']
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(task)
        
        for category, tasks in by_category.items():
            lines.append(f"### {category}（{len(tasks)}个缺失）")
            lines.append("")
            lines.append("| 时间 | 任务名称 |")
            lines.append("|------|----------|")
            for task in tasks:
                lines.append(f"| {task['time']} | {task['name']} |")
            lines.append("")
    else:
        lines.append("## ✅ 所有任务已完成")
        lines.append("")
    
    # 已找到任务统计
    if result['found_tasks']:
        lines.append(f"## ✅ 已找到任务（{len(result['found_tasks'])}个）")
        lines.append("")
        
        # 按类别分组
        by_category = {}
        for task in result['found_tasks']:
            category = task['category']
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(task)
        
        for category, tasks in by_category.items():
            lines.append(f"### {category}（{len(tasks)}个完成）")
            lines.append("")
            lines.append("| 时间 | 任务名称 | 状态 |")
            lines.append("|------|----------|------|")
            for task in tasks:
                status = task['record'].get('status') or task['record'].get('result', '')
                lines.append(f"| {task['time']} | {task['name']} | {status} |")
            lines.append("")
    
    # 改进建议
    lines.append("## 改进建议")
    lines.append("")
    
    if result['completion_rate'] < 50:
        lines.append("🔴 **严重缺失**：完成率低于50%，需要立即检查：")
        lines.append("1. 定时任务是否正常运行")
        lines.append("2. 日志记录机制是否正常")
        lines.append("3. 数据源路径是否正确")
    elif result['completion_rate'] < 80:
        lines.append("🟡 **需要改进**：完成率在50%-80%之间，建议：")
        lines.append("1. 补充缺失任务的日志记录")
        lines.append("2. 检查部分任务是否失败")
    else:
        lines.append("🟢 **运行良好**：完成率超过80%，继续保持")
    
    lines.append("")
    lines.append(f"_生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_")
    lines.append(f"_检查人：小龙 🦞_")
    
    return '\n'.join(lines)


if __name__ == '__main__':
    # 默认检查昨天
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    
    import argparse
    parser = argparse.ArgumentParser(description='定时任务健康检查')
    parser.add_argument('--date', default=yesterday, help='检查日期（默认昨天）')
    parser.add_argument('--output', help='输出报告文件路径')
    args = parser.parse_args()
    
    # 生成报告
    report = generate_health_report(args.date)
    
    # 输出
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"✅ 报告已保存到: {args.output}")
    else:
        print(report)
