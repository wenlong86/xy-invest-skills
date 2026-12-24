#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: git_sync_checker.py
# MIGRATED_AT: 2026-06-07
# ========================================

# -*- coding: utf-8 -*-
"""
Git同步巡检脚本
功能：检查本地git仓库同步状态，发现未推送/未拉取的commit，推送飞书通知

修改记录：
- 2026-05-29: 初始版本，小龙创建
- 2026-06-08: 集成成长追踪器（ISSUE-007要求），修复参数调用错误，小龙

修改原因：ISSUE-007要求所有定时任务集成成长追踪机制
问题现象：调用GrowthTracker.record_execution()参数不匹配，缺少generate_growth_report方法
解决方案：改用正确参数名status/summary/discoveries，改用get_progress_report方法
修改时间：2026-06-08
修改人：[xl]小龙
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import subprocess
import requests
from datetime import datetime
from pathlib import Path

# 配置
REPO_PATH = Path(__file__).parent.parent
FEISHU_WEBHOOK = os.getenv("FEISHU_BOT_WEBHOOK", "")
BRANCH = "openclaw"

# 集成成长追踪器（2026-06-08 小龙）
# 修改原因：ISSUE-007要求所有定时任务集成成长追踪机制
# 修改内容：导入GrowthTracker，记录每次巡检结果，对比上次进步
import sys
sys.path.insert(0, str(REPO_PATH))
from modules.learning.growth_tracker import GrowthTracker


def run_git_command(cmd):
    """运行git命令并返回输出"""
    try:
        result = subprocess.run(
            cmd,
            cwd=REPO_PATH,
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.stdout.strip(), result.returncode
    except Exception as e:
        return f"ERROR: {e}", 1


def check_git_status():
    """检查git状态"""
    issues = []
    
    # 1. 检查当前分支
    branch, code = run_git_command(["git", "branch", "--show-current"])
    if code != 0 or branch != BRANCH:
        issues.append(f"⚠️ 当前分支异常：{branch}（预期：{BRANCH}）")
    
    # 2. 检查未提交的更改
    status, code = run_git_command(["git", "status", "--short"])
    if code == 0 and status:
        changed_files = status.split("\n")
        issues.append(f"📝 未提交的更改：{len(changed_files)}个文件")
    
    # 3. 检查本地与远程的差异
    # 先fetch
    run_git_command(["git", "fetch", "origin", BRANCH])
    
    # 检查本地领先的commit（未推送）
    ahead, code = run_git_command([
        "git", "log", f"origin/{BRANCH}..HEAD", 
        "--oneline", "--no-decorate"
    ])
    if code == 0 and ahead:
        ahead_commits = ahead.split("\n")
        issues.append(f"⬆️ 本地领先远程：{len(ahead_commits)}个commit未推送")
        if len(ahead_commits) <= 3:
            issues.append(f"   未推送的commit：\n   " + "\n   ".join(ahead_commits))
    
    # 检查远程领先的commit（未拉取）
    behind, code = run_git_command([
        "git", "log", f"HEAD..origin/{BRANCH}", 
        "--oneline", "--no-decorate"
    ])
    if code == 0 and behind:
        behind_commits = behind.split("\n")
        issues.append(f"⬇️ 远程领先本地：{len(behind_commits)}个commit未拉取")
        if len(behind_commits) <= 3:
            issues.append(f"   未拉取的commit：\n   " + "\n   ".join(behind_commits))
    
    return issues


def send_feishu_notification(issues):
    """发送飞书通知"""
    if not FEISHU_WEBHOOK:
        print("⚠️ 未配置FEISHU_BOT_WEBHOOK，无法推送通知")
        return False
    
    message = {
        "msg_type": "text",
        "content": {
            "text": f"🦞 Git同步巡检发现异常\n时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n仓库：xy-investment-brain\n分支：{BRANCH}\n\n" + "\n".join(issues) + "\n\n请向阳检查并手动同步"
        }
    }
    
    try:
        response = requests.post(FEISHU_WEBHOOK, json=message, timeout=5)
        if response.status_code == 200:
            print("✅ 飞书通知发送成功")
            return True
        else:
            print(f"❌ 飞书通知发送失败：{response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 飞书通知发送异常：{e}")
        return False


def main():
    """主函数"""
    # 初始化成长追踪器（2026-06-08 小龙）
    tracker = GrowthTracker("git_sync_checker")
    
    print(f"🔍 开始Git同步巡检... ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
    print(f"仓库路径：{REPO_PATH}")
    print(f"检查分支：{BRANCH}\n")
    
    issues = check_git_status()
    
    # 记录执行结果到成长追踪器（2026-06-08 小龙）
    if issues:
        print("❌ 发现同步问题：")
        for issue in issues:
            print(f"  {issue}")
        
        # 推送飞书通知
        success = send_feishu_notification(issues)
        
        # 记录失败结果
        tracker.record_execution(
            status="failure",
            summary=f"Git同步巡检发现{len(issues)}个问题",
            discoveries=issues,
            metrics={
                "issues_found": len(issues),
                "notification_sent": success
            },
            next_actions=["检查并修复同步问题"]
        )
    else:
        print("✅ Git同步状态正常")
        
        # 记录成功结果
        tracker.record_execution(
            status="success",
            summary="Git同步状态正常",
            discoveries=[],
            metrics={
                "issues_found": 0,
                "notification_sent": False
            },
            next_actions=[]
        )
    
    # 生成成长报告
    growth_report = tracker.get_progress_report(days=7)
    print(f"\n📊 成长追踪（近7天）：")
    print(f"  执行次数：{growth_report.get('executions_count', 0)}")
    print(f"  成功率：{growth_report.get('success_rate', 0):.1f}%")
    print(f"  成长趋势：{growth_report.get('growth_trend', 'unknown')}")
    
    print(f"\n巡检完成")


if __name__ == "__main__":
    main()
