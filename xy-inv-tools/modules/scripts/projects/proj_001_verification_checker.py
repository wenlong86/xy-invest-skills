#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: PROJ-001_verification_checker.py
# MIGRATED_AT: 2026-06-07
# ========================================

"""
PROJ-001 验收检查器
作用：每周六自动检查验收时间点，到期自动提醒向阳
"""

import json
import os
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
        return None
    
    try:
        with open(tracker_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def check_verification_checkpoints():
    """检查验收时间点"""
    tracker = load_task_tracker()
    if not tracker:
        print("❌ 无法加载任务跟踪文件")
        return
    
    today = datetime.now()
    checkpoints = tracker.get('verification_checkpoints', [])
    
    print("=" * 80)
    print(f"🔍 PROJ-001 验收检查 - {today.strftime('%Y-%m-%d')}")
    print("=" * 80)
    
    upcoming_checkpoints = []
    past_checkpoints = []
    
    for cp in checkpoints:
        cp_date = datetime.strptime(cp['date'], '%Y-%m-%d')
        days_until = (cp_date - today).days
        
        cp_info = {
            'checkpoint': cp,
            'days_until': days_until
        }
        
        if days_until < 0:
            past_checkpoints.append(cp_info)
        elif days_until <= 7:
            upcoming_checkpoints.append(cp_info)
    
    if past_checkpoints:
        print("\n🚨 到期未验收的检查点：")
        for item in past_checkpoints:
            cp = item['checkpoint']
            days = item['days_until']
            print(f"  ⚠️ [{cp['checkpoint_id']}] {cp['name']} - 已过期 {abs(days)} 天")
            print(f"     日期: {cp['date']}")
            print(f"     描述: {cp['description']}")
            print(f"     验收标准:")
            for criterion in cp['criteria']:
                print(f"       - {criterion}")
            print()
    
    if upcoming_checkpoints:
        print("\n📅 即将到期的验收检查点：")
        for item in upcoming_checkpoints:
            cp = item['checkpoint']
            days = item['days_until']
            print(f"  ⏰ [{cp['checkpoint_id']}] {cp['name']}")
            print(f"     日期: {cp['date']} (还有 {days} 天)")
            print(f"     描述: {cp['description']}")
            print(f"     验收标准:")
            for criterion in cp['criteria']:
                print(f"       - {criterion}")
            print()
    
    if not past_checkpoints and not upcoming_checkpoints:
        print("\n✅ 当前没有待验收的检查点")
    
    # 生成推送给向阳的消息
    generate_reminder_message(past_checkpoints, upcoming_checkpoints)


def generate_reminder_message(past_checkpoints, upcoming_checkpoints):
    """生成推送给向阳的消息"""
    if not past_checkpoints and not upcoming_checkpoints:
        return
    
    print("\n" + "=" * 80)
    print("📤 推送给向阳的消息：")
    print("=" * 80)
    
    messages = []
    
    if past_checkpoints:
        messages.append("🚨 **PROJ-001 验收提醒**：有到期的验收检查点需要您验收！\n")
        for item in past_checkpoints:
            cp = item['checkpoint']
            messages.append(f"**{cp['name']}** (已过期 {abs(item['days_until'])} 天)")
            messages.append(f"- 日期：{cp['date']}")
            messages.append(f"- 描述：{cp['description']}")
            messages.append("- 验收标准：")
            for criterion in cp['criteria']:
                messages.append(f"  - {criterion}")
            messages.append("")
    
    if upcoming_checkpoints:
        messages.append("\n📅 **即将到期的验收检查点**：\n")
        for item in upcoming_checkpoints:
            cp = item['checkpoint']
            messages.append(f"**{cp['name']}** (还有 {item['days_until']} 天)")
            messages.append(f"- 日期：{cp['date']}")
            messages.append("")
    
    for msg in messages:
        print(msg)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='PROJ-001验收检查器')
    parser.add_argument('--check', action='store_true', help='检查验收时间点')
    parser.add_argument('--auto', action='store_true', help='自动模式（用于定时任务）')
    
    args = parser.parse_args()
    
    if args.check or args.auto:
        check_verification_checkpoints()
    else:
        print("用法：")
        print("  python3 proj_001_verification_checker.py --check    # 检查验收点")
        print("  python3 proj_001_verification_checker.py --auto     # 自动检查（用于定时任务）")


if __name__ == "__main__":
    main()
