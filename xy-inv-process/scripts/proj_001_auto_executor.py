#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: PROJ-001_auto_executor.py
# MIGRATED_AT: 2026-06-07
# ========================================

"""
PROJ-001成长性保障体系 - 自动执行器
作用：自动读取PROJ-001_task_tracker.json，分配任务给小龙/小马/小树
作者：向阳团队
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path


def get_project_root():
    """获取项目根目录"""
    current_dir = Path(__file__).resolve()
    while current_dir.name != 'xy-investment-brain' and current_dir.parent != current_dir:
        current_dir = current_dir.parent
    return current_dir


def load_task_tracker():
    """加载任务跟踪文件"""
    root = get_project_root()
    tracker_path = root / 'config' / 'projects' / 'PROJ-001_task_tracker.json'
    
    if not tracker_path.exists():
        print(f"❌ 任务跟踪文件不存在: {tracker_path}")
        return None
    
    try:
        with open(tracker_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ 读取任务跟踪文件失败: {e}")
        return None


def save_task_tracker(tracker):
    """保存任务跟踪文件"""
    root = get_project_root()
    tracker_path = root / 'config' / 'projects' / 'PROJ-001_task_tracker.json'
    
    try:
        tracker['last_updated'] = datetime.now().strftime('%Y-%m-%d')
        with open(tracker_path, 'w', encoding='utf-8') as f:
            json.dump(tracker, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"❌ 保存任务跟踪文件失败: {e}")
        return False


def get_today_tasks(role):
    """获取某个角色今天应该执行的任务"""
    tracker = load_task_tracker()
    if not tracker:
        return []
    
    today = datetime.now().strftime('%Y-%m-%d')
    today_tasks = []
    
    for phase in tracker['phases']:
        phase_status = phase.get('status', '')
        
        # 跳过已完成或未开始的阶段
        if phase_status == '✅ 完成':
            continue
        
        # 检查阶段时间是否匹配
        phase_date = phase.get('date', '')
        if today in phase_date or '~' in phase_date:
            for task in phase['tasks']:
                if task.get('owner') == role and task.get('status') in ['⏳ 待执行', '🔄 进行中']:
                    today_tasks.append(task)
    
    return today_tasks


def update_task_status(task_id, new_status, details=''):
    """更新任务状态"""
    tracker = load_task_tracker()
    if not tracker:
        return False
    
    for phase in tracker['phases']:
        for task in phase['tasks']:
            if task.get('task_id') == task_id:
                task['status'] = new_status
                if details:
                    task['details'] = details
                task['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M')
                
                # 检查该阶段所有任务是否都完成了
                all_completed = all(t.get('status', '').startswith('✅') for t in phase['tasks'])
                if all_completed:
                    phase['status'] = '✅ 完成'
                
                save_task_tracker(tracker)
                return True
    
    return False


def print_task_summary(role):
    """打印任务摘要"""
    print("=" * 80)
    print(f"📋 PROJ-001 成长性保障体系 - 任务摘要（{role}）")
    print("=" * 80)
    
    tracker = load_task_tracker()
    if not tracker:
        return
    
    today_tasks = get_today_tasks(role)
    
    print(f"\n📅 今天: {datetime.now().strftime('%Y-%m-%d')}")
    print(f"\n👤 角色: {role}")
    print(f"\n🎯 当前阶段: {tracker.get('current_phase', '未知')}")
    
    if not today_tasks:
        print("\n✅ 今天没有待执行的任务")
    else:
        print(f"\n📌 今天待执行的任务 ({len(today_tasks)} 个):")
        print("-" * 80)
        for i, task in enumerate(today_tasks, 1):
            print(f"{i}. [{task['task_id']}] {task['task_name']}")
            print(f"   优先级: {task['priority']} | 状态: {task['status']}")
            print(f"   描述: {task['description']}")
            if task.get('output_file'):
                print(f"   输出文件: {task['output_file']}")
            print()
    
    print("=" * 80)


def show_full_progress():
    """显示完整进度"""
    tracker = load_task_tracker()
    if not tracker:
        return
    
    print("\n" + "=" * 80)
    print("📊 PROJ-001 完整进度")
    print("=" * 80)
    
    for phase in tracker['phases']:
        print(f"\n📌 {phase['phase']} - {phase['date']}")
        print(f"   状态: {phase['status']}")
        print("   任务:")
        for task in phase['tasks']:
            status_emoji = "✅" if task['status'].startswith('✅') else "🔄" if task['status'].startswith('🔄') else "⏳"
            print(f"     {status_emoji} [{task['task_id']}] {task['task_name']} ({task['owner']})")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='PROJ-001自动执行器')
    parser.add_argument('--role', type=str, choices=['小龙', '小马', '小树'], 
                      help='角色：小龙、小马、小树', required=True)
    parser.add_argument('--action', type=str, choices=['summary', 'progress', 'start', 'complete'],
                      help='动作：summary(摘要)、progress(进度)、start(开始任务)、complete(完成任务)')
    parser.add_argument('--task-id', type=str, help='任务ID（用于start/complete）')
    parser.add_argument('--details', type=str, help='任务详情（用于complete）')
    
    args = parser.parse_args()
    
    if args.action == 'summary':
        print_task_summary(args.role)
    elif args.action == 'progress':
        show_full_progress()
    elif args.action == 'start' and args.task_id:
        if update_task_status(args.task_id, '🔄 进行中'):
            print(f"✅ 任务 {args.task_id} 已标记为进行中")
            print_task_summary(args.role)
    elif args.action == 'complete' and args.task_id:
        if update_task_status(args.task_id, '✅ 已完成', args.details):
            print(f"✅ 任务 {args.task_id} 已标记为完成")
            show_full_progress()
    else:
        # 默认显示摘要
        print_task_summary(args.role)


if __name__ == "__main__":
    main()
