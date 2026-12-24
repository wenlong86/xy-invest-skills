#!/usr/bin/env python3
"""
报告管理器 - 统一报告生成、存储、推送

功能：
1. 生成报告
2. 保存到本地文件（长期记录）
3. 推送到各个渠道（QQ、飞书等）
"""

import os
import sys
import shutil
from datetime import datetime
from typing import Optional, List

# 临时设置路径以便导入路径配置模块
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

# 统一路径配置
from skills.xy_inv_tools.modules.core.path_config import configure_path, PROJECT_ROOT, REPORTS_PATH, PUSH_QUEUE_PATH, PUSHED_PATH
configure_path()

from skills.xy_inv_report.modules.report.report_engine import format_report
# 导入成长性追踪器
from scripts.learning.growth_tracker import GrowthTracker

# 目录配置
SKILL_DIR = PROJECT_ROOT
REPORTS_DIR = REPORTS_PATH
QUEUE_DIR = PUSH_QUEUE_PATH
PUSHED_DIR = PUSHED_PATH


def ensure_dirs():
    """确保目录存在"""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    os.makedirs(QUEUE_DIR, exist_ok=True)
    os.makedirs(PUSHED_DIR, exist_ok=True)


def generate_report(report_type: str) -> str:
    """
    生成报告
    
    Args:
        report_type: daily, noon, evening, weekly
    
    Returns:
        报告内容
    """
    return format_report(report_type)


def save_report(report_type: str, content: str) -> str:
    """
    保存报告到本地文件（长期记录）
    
    Args:
        report_type: daily, noon, evening, weekly
        content: 报告内容
    
    Returns:
        保存的文件路径
    """
    ensure_dirs()
    
    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d")
    
    if report_type == "daily":
        filename = f"daily_{timestamp}.txt"
    elif report_type == "noon":
        filename = f"noon_{timestamp}.txt"
    elif report_type == "evening":
        filename = f"evening_{timestamp}.txt"
    elif report_type == "weekly":
        filename = f"weekly_{timestamp}.txt"
    else:
        filename = f"{report_type}_{timestamp}.txt"
    
    # 保存到reports目录
    filepath = os.path.join(REPORTS_DIR, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ 报告已保存: {filepath}")
    
    return filepath


def queue_report(report_type: str, content: str) -> str:
    """
    将报告加入推送队列
    
    Args:
        report_type: daily, noon, evening, weekly
        content: 报告内容
    
    Returns:
        队列文件路径
    """
    ensure_dirs()
    
    # 生成文件名（带时间戳）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    
    if report_type == "daily":
        filename = f"daily_{timestamp}.txt"
    elif report_type == "noon":
        filename = f"noon_{timestamp}.txt"
    elif report_type == "evening":
        filename = f"evening_{timestamp}.txt"
    elif report_type == "weekly":
        filename = f"weekly_{timestamp}.txt"
    else:
        filename = f"{report_type}_{timestamp}.txt"
    
    # 保存到push_queue目录
    queue_path = os.path.join(QUEUE_DIR, filename)
    
    with open(queue_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ 报告已加入推送队列: {filename}")
    
    return queue_path


def generate_and_queue(report_type: str) -> tuple:
    """
    生成报告并保存到本地文件和推送队列
    
    Args:
        report_type: daily, noon, evening, weekly
    
    Returns:
        (report_path, queue_path)
    """
    # 初始化成长性追踪器
    tracker = GrowthTracker("report_manager")
    
    # 获取上次行动建议
    last_actions = tracker.get_next_actions()
    if last_actions:
        print(f"\n📋 上次报告建议：")
        for action in last_actions[:3]:
            print(f"  - {action}")
    
    # 生成报告
    content = generate_report(report_type)
    
    if not content or not content.strip():
        print(f"⚠️ 报告内容为空")
        # 记录失败
        tracker.record_execution(
            status="failure",
            summary=f"{report_type}报告生成失败：内容为空",
            discoveries=["报告内容为空"],
            next_actions=["检查报告生成逻辑", "验证数据源是否正常"]
        )
        return None, None
    
    # 保存到本地文件
    report_path = save_report(report_type, content)
    
    # 加入推送队列
    queue_path = queue_report(report_type, content)
    
    # 记录成功
    tracker.record_execution(
        status="success",
        summary=f"{report_type}报告生成并加入推送队列",
        improvements=[f"报告长度: {len(content)}字符"],
        metrics={
            "content_length": len(content),
            "report_type": report_type
        },
        next_actions=["监控推送队列处理", "检查报告质量"]
    )
    
    return report_path, queue_path


def list_reports(report_type: Optional[str] = None, limit: int = 10) -> List[str]:
    """
    列出报告
    
    Args:
        report_type: 报告类型（可选）
        limit: 最大数量
    
    Returns:
        报告文件列表
    """
    ensure_dirs()
    
    reports = []
    
    for f in sorted(os.listdir(REPORTS_DIR), reverse=True):
        if not f.endswith('.txt') and not f.endswith('.md'):
            continue
        
        if report_type and not f.startswith(report_type):
            continue
        
        reports.append(os.path.join(REPORTS_DIR, f))
        
        if len(reports) >= limit:
            break
    
    return reports


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="报告管理器")
    parser.add_argument("action", choices=["generate", "list"], help="操作")
    parser.add_argument("--type", choices=["daily", "noon", "evening", "weekly"], help="报告类型")
    parser.add_argument("--limit", type=int, default=10, help="最大数量")
    
    args = parser.parse_args()
    
    if args.action == "generate":
        if not args.type:
            print("❌ 请指定报告类型 --type")
            return 1
        
        report_path, queue_path = generate_and_queue(args.type)
        
        if report_path and queue_path:
            print(f"\n📄 报告已生成:")
            print(f"  本地存储: {report_path}")
            print(f"  推送队列: {queue_path}")
            return 0
        else:
            return 1
    
    elif args.action == "list":
        reports = list_reports(args.type, args.limit)
        
        print(f"\n📋 报告列表 (共{len(reports)}个):")
        for i, r in enumerate(reports, 1):
            size = os.path.getsize(r)
            mtime = datetime.fromtimestamp(os.path.getmtime(r)).strftime("%Y-%m-%d %H:%M")
            print(f"  {i}. {os.path.basename(r)} ({size}B, {mtime})")
        
        return 0


if __name__ == "__main__":
    exit(main())
