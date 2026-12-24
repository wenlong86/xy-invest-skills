#!/usr/bin/env python3
"""
自动代码提交功能
确保任务执行完成后自动提交代码到远程仓库
"""

import os
import subprocess
import sys
from datetime import datetime


def auto_commit_code():
    """
    自动代码提交函数
    在任务执行完成后自动提交代码到远程仓库
    """
    try:
        print("🚀 检查代码变更...")
        
        # 检查是否在Git仓库中
        if not os.path.exists(".git"):
            print("❌ 不在Git仓库中")
            return False
        
        # 检查是否有未提交的代码
        result = subprocess.run(["git", "status"], 
                            capture_output=True, text=True, check=True)
        
        if "nothing to commit" in result.stdout:
            print("ℹ️  没有代码需要提交")
            return True
            
        # 检查Git状态
        result = subprocess.run(["git", "add", "."], 
                            capture_output=True, text=True, check=True)
        
        # 获取提交消息
        commit_message = f"自动提交: 任务执行完成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        # 提交代码
        print(f"✅ 提交代码: {commit_message}")
        result = subprocess.run(["git", "commit", "-m", commit_message],
                            capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ 提交失败: {result.stderr}")
            return False
            
        # 推送到远程仓库
        print("🚀 推送到远程仓库...")
        result = subprocess.run(["git", "push", "origin", "openclaw"],
                            capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ 推送失败: {result.stderr}")
            return False
            
        print("✅ 代码提交成功！")
        return True
        
    except Exception as e:
        print(f"❌ 代码提交过程出错: {e}")
        import traceback
        print(traceback.format_exc())
        return False


def check_and_commit():
    """
    检查并提交代码的安全版本
    只有在有代码变更时才执行提交
    """
    try:
        # 检查是否有代码变更
        if not os.path.exists(".git"):
            return False
            
        result = subprocess.run(["git", "diff"], 
                            capture_output=True, text=True, check=True)
        
        if not result.stdout.strip():
            return True
            
        return auto_commit_code()
        
    except Exception as e:
        print(f"❌ 检查代码变更时出错: {e}")
        return False


def commit_with_message(message):
    """
    带自定义消息的代码提交
    """
    try:
        print(f"🚀 提交代码: {message}")
        
        result = subprocess.run(["git", "add", "."], 
                            capture_output=True, text=True, check=True)
        
        result = subprocess.run(["git", "commit", "-m", message],
                            capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ 提交失败: {result.stderr}")
            return False
            
        result = subprocess.run(["git", "push", "origin", "openclaw"],
                            capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ 推送失败: {result.stderr}")
            return False
            
        print("✅ 代码提交成功！")
        return True
        
    except Exception as e:
        print(f"❌ 代码提交过程出错: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        print("🔍 检查是否有代码变更...")
        result = check_and_commit()
        if result:
            print("✅ 代码提交检查完成")
        else:
            print("⚠️  代码提交检查失败")
    elif len(sys.argv) > 1:
        print("📝 使用自定义提交消息...")
        message = " ".join(sys.argv[1:])
        result = commit_with_message(message)
        if result:
            print("✅ 代码提交成功")
        else:
            print("❌ 代码提交失败")
    else:
        print("🚀 执行自动代码提交...")
        result = auto_commit_code()
        if result:
            print("✅ 代码提交成功")
        else:
            print("❌ 代码提交失败")
