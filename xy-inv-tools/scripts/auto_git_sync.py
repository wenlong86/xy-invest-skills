#!/usr/bin/env python3
"""
自动Git分支同步脚本

功能：
1. 自动fetch三个远程分支（hermes, openclaw, trae-dev）
2. 自动merge到本地分支
3. 检测冲突并报警
4. 记录同步日志

使用方式：
- 手动执行：python scripts/operations/auto_git_sync.py
- 定时执行：配置cron定时任务

作者：小树🌳
创建时间：2026-06-13
"""

import subprocess
import os
import json
from datetime import datetime
from pathlib import Path

# ==================== 配置 ====================
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent  # 向阳投资大脑项目根目录
LOG_DIR = PROJECT_ROOT / "data" / "trae" / "git_sync_logs"
BRANCHES = ["hermes", "openclaw", "trae-dev"]
REMOTE = "origin"

# ==================== 日志记录 ====================
def ensure_log_dir():
    """确保日志目录存在"""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

def log_sync_result(branch: str, action: str, success: bool, message: str):
    """记录同步结果"""
    ensure_log_dir()
    log_file = LOG_DIR / f"sync_{datetime.now().strftime('%Y%m%d')}.json"
    
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "branch": branch,
        "action": action,
        "success": success,
        "message": message
    }
    
    # 读取现有日志
    logs = []
    if log_file.exists():
        with open(log_file, "r", encoding="utf-8") as f:
            logs = json.load(f)
    
    # 添加新日志
    logs.append(log_entry)
    
    # 写入日志
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)
    
    return log_entry

# ==================== Git操作 ====================
def run_git_command(cmd: list, cwd: Path = None) -> tuple:
    """执行Git命令"""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd or PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=60
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "命令超时"
    except Exception as e:
        return False, "", str(e)

def get_current_branch() -> str:
    """获取当前分支"""
    success, stdout, _ = run_git_command(["git", "branch", "--show-current"])
    return stdout.strip() if success else ""

def fetch_remote(remote: str = REMOTE) -> tuple:
    """fetch远程仓库"""
    return run_git_command(["git", "fetch", remote])

def check_local_branch_exists(branch: str) -> bool:
    """检查本地分支是否存在"""
    success, stdout, _ = run_git_command(["git", "branch", "--list", branch])
    return branch in stdout

def merge_remote_branch(local_branch: str, remote_branch: str) -> tuple:
    """合并远程分支到本地"""
    # 先切换到本地分支
    success, stdout, stderr = run_git_command(["git", "checkout", local_branch])
    if not success:
        return False, f"切换分支失败: {stderr}"
    
    # 合并远程分支
    success, stdout, stderr = run_git_command(["git", "merge", f"{REMOTE}/{remote_branch}"])
    
    # 检查是否有冲突
    if "CONFLICT" in stderr or "Merge conflict" in stderr:
        return False, f"合并冲突: {stderr}"
    
    if success:
        if "Already up to date" in stdout:
            return True, "已是最新，无需合并"
        return True, f"合并成功: {stdout}"
    else:
        return False, f"合并失败: {stderr}"

# ==================== 主流程 ====================
def sync_all_branches():
    """同步所有分支"""
    print("=" * 50)
    print(f"🔄 Git分支自动同步 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    # 记录当前分支
    current_branch = get_current_branch()
    print(f"📍 当前分支: {current_branch}")
    
    # fetch远程仓库
    print(f"\n📥 Fetch远程仓库...")
    success, stdout, stderr = fetch_remote()
    if not success:
        print(f"❌ Fetch失败: {stderr}")
        log_sync_result("all", "fetch", False, stderr)
        return
    print(f"✅ Fetch成功")
    log_sync_result("all", "fetch", True, "Fetch成功")
    
    # 同步各个分支
    results = []
    for branch in BRANCHES:
        print(f"\n🔄 同步分支: {branch}")
        
        if not check_local_branch_exists(branch):
            print(f"⚠️ 本地分支不存在: {branch}")
            log_sync_result(branch, "check", False, "本地分支不存在")
            results.append({"branch": branch, "success": False, "message": "本地分支不存在"})
            continue
        
        success, message = merge_remote_branch(branch, branch)
        
        if success:
            print(f"✅ {branch}: {message}")
            log_sync_result(branch, "merge", True, message)
            results.append({"branch": branch, "success": True, "message": message})
        else:
            print(f"❌ {branch}: {message}")
            log_sync_result(branch, "merge", False, message)
            results.append({"branch": branch, "success": False, "message": message})
    
    # 切回原分支
    if current_branch:
        print(f"\n📍 切回原分支: {current_branch}")
        run_git_command(["git", "checkout", current_branch])
    
    # 汇总结果
    print("\n" + "=" * 50)
    print("📊 同步结果汇总:")
    success_count = sum(1 for r in results if r["success"])
    total_count = len(results)
    print(f"   成功: {success_count}/{total_count}")
    
    for r in results:
        status = "✅" if r["success"] else "❌"
        print(f"   {status} {r['branch']}: {r['message']}")
    
    print("=" * 50)
    
    # 保存汇总结果
    summary = {
        "timestamp": datetime.now().isoformat(),
        "success_rate": success_count / total_count if total_count > 0 else 0,
        "results": results
    }
    
    summary_file = LOG_DIR / f"summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    return summary

# ==================== 入口 ====================
if __name__ == "__main__":
    sync_all_branches()