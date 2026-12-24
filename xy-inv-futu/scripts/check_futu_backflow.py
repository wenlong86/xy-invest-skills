#!/usr/bin/env python3
"""
检查富途回流的策略验证结果
职责：定期git pull查看backflow目录的新文件，并记录日志

作者：小龙 🦞
日期：2026-05-21
版本：v1.0
"""
import os
import sys
import json
import glob
import subprocess
from datetime import datetime
from pathlib import Path

# 子技能根目录
SKILL_ROOT = Path(__file__).parent.parent
BACKFLOW_DIR = SKILL_ROOT / "data" / "backflow"
LOG_FILE = SKILL_ROOT / "logs" / "futu_backflow_checker.log"

# 上次检查的文件记录
LAST_CHECK_FILE = SKILL_ROOT / "logs" / ".futu_backflow_last_check"

def log(message: str):
    """写日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] {message}"
    print(log_line)
    
    # 写入日志文件
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_line + "\n")

def git_pull():
    """执行git pull拉取最新代码"""
    try:
        log("开始执行 git pull...")
        PROJECT_ROOT = SKILL_ROOT.parent.parent
        result = subprocess.run(
            ["git", "pull", "origin", "openclaw"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            log(f"✅ git pull 成功: {result.stdout.strip()}")
            return True
        else:
            log(f"❌ git pull 失败: {result.stderr.strip()}")
            return False
    except subprocess.TimeoutExpired:
        log("❌ git pull 超时")
        return False
    except Exception as e:
        log(f"❌ git pull 异常: {e}")
        return False

def get_last_check_files():
    """获取上次检查的文件列表"""
    if LAST_CHECK_FILE.exists():
        with open(LAST_CHECK_FILE, "r", encoding="utf-8") as f:
            return set(line.strip() for line in f if line.strip())
    return set()

def save_last_check_files(files: set):
    """保存本次检查的文件列表"""
    with open(LAST_CHECK_FILE, "w", encoding="utf-8") as f:
        for file in files:
            f.write(file + "\n")

def check_backflow():
    """检查backflow目录的新文件"""
    log("=" * 70)
    log("开始检查富途回流结果...")
    log("=" * 70)
    
    # 先执行git pull
    if not git_pull():
        log("⚠️ git pull 失败，但继续检查本地文件")
    
    # 确保backflow目录存在
    BACKFLOW_DIR.mkdir(parents=True, exist_ok=True)
    
    # 获取所有回流文件
    backflow_files = sorted(BACKFLOW_DIR.glob("futu_result_*.json"))
    
    if not backflow_files:
        log("ℹ️ backflow目录没有回流文件")
        return
    
    log(f"📁 发现 {len(backflow_files)} 个回流文件")
    
    # 获取上次检查的文件列表
    last_check_files = get_last_check_files()
    
    # 找出新文件
    new_files = []
    for file_path in backflow_files:
        file_name = file_path.name
        if file_name not in last_check_files:
            new_files.append(file_path)
    
    if not new_files:
        log("ℹ️ 没有新的回流文件")
        return
    
    log(f"🆕 发现 {len(new_files)} 个新回流文件:")
    
    # 解析每个新文件
    for file_path in new_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            log(f"\n📄 文件: {file_path.name}")
            log(f"   策略: {data.get('strategy_name', '未知')}")
            log(f"   时间: {data.get('ts', '未知')}")
            
            # 解析验证结果
            results = data.get('futu_verification_result', [])
            if results:
                log(f"   结果数: {len(results)}")
                
                # 统计金叉数量
                golden_cross_count = sum(1 for r in results if r.get('golden_cross', False))
                log(f"   金叉数: {golden_cross_count}")
                
                # 显示前5个结果
                log("   前5个结果:")
                for i, r in enumerate(results[:5], 1):
                    code = r.get('code', '未知')
                    last = r.get('last', 0)
                    golden = "✅金叉" if r.get('golden_cross', False) else "❌"
                    log(f"     {i}. {code:15s} 价格={last:8.2f} {golden}")
            
        except Exception as e:
            log(f"❌ 解析文件失败 {file_path.name}: {e}")
    
    # 更新上次检查的文件列表
    current_files = set(f.name for f in backflow_files)
    save_last_check_files(current_files)
    
    log("\n" + "=" * 70)
    log(f"✅ 检查完成，发现 {len(new_files)} 个新回流文件")
    log("=" * 70)

def main():
    """主函数"""
    # 确保日志目录存在
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    check_backflow()

if __name__ == "__main__":
    main()
