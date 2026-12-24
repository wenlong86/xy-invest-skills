#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
Cron 任务引用脚本存在性检查
=============================================================================
文件名：check_cron_scripts_exist.py
所属目录：~/xy-investment-brain/scripts/operations/
归属者：小马 🐴（向阳投资大脑 · 策略大脑）
创建日期：2026-05-31
最后更新：2026-05-31

【本脚本的作用】
  检查当前系统中所有 cron job 依赖的脚本是否实际存在。
  在 cron job 执行前运行，提前发现"配置了cron但脚本不存在"的问题。

【为什么需要这个脚本】
  今天（2026-05-30）发现：cron job "记忆系统整理" 配置了每日23点触发，
  但 modules/memory/ma_memory_manager.py 从规划到配置都OK，
  唯独配套脚本从未创建，导致每次跑都是 "File not found"。

  这个脚本的作用是：在问题发生之前把它找出来。

【使用方式】
  独立运行（开发自检）：
    python3 scripts/operations/check_cron_scripts_exist.py

  嵌入 cron job prompt（推荐做法）：
    在 cron job 的 prompt 最开头加一行：
    "运行前先执行：python3 scripts/operations/check_cron_scripts_exist.py
     如果报告任何 MISSING，停止并报告错误，不要继续执行主任务。"

【检查逻辑】
  1. 读取 ~/.hermes/jobs.json（cron 运行时配置）
  2. 从每个 job 的 prompt 中提取引用的脚本路径
     （匹配 pattern: python3 <path> 或 bash <path>）
  3. 检查脚本文件是否实际存在
  4. 报告 MISSING / OK 状态

【归属说明】
  本脚本归属小马。如其他团队成员需要类似功能，请另建文件。
=============================================================================
"""

import os
import re
import json
from datetime import datetime

WORKDIR     = os.path.expanduser("~/xy-investment-brain")
HERMES_HOME = os.path.expanduser("~/.hermes")
CRON_JSON   = os.path.join(HERMES_HOME, "cron/jobs.json")

# 正则：匹配 cron prompt 中引用的脚本调用
SCRIPT_PATTERNS = [
    re.compile(r'python3\s+([^\s\;]+)'),
    re.compile(r'python\s+([^\s\;]+)'),
    re.compile(r'bash\s+([^\s\;]+)'),
    re.compile(r'sh\s+([^\s\;]+)'),
]


def extract_script_paths(prompt: str) -> list:
    """从 prompt 文本中提所有脚本路径调用"""
    paths = []
    for pattern in SCRIPT_PATTERNS:
        for match in pattern.finditer(prompt):
            path = match.group(1).rstrip('.,;:')  # 去除末尾标点
            if path and not path.startswith('http'):
                paths.append(path)
    return paths


def check_script(path: str) -> tuple:
    """
    检查脚本是否存在。

    路径处理逻辑：
    - 如果是绝对路径（/开头），直接检查
    - 如果是相对路径，基于 WORKDIR 检查
    - 允许 .py/.sh 扩展名自动补全
    """
    if not path:
        return path, False, "空路径"

    # 绝对路径直接用
    if path.startswith('/'):
        full_path = path
    else:
        full_path = os.path.join(WORKDIR, path)

    # 自动补全常见扩展名
    if not os.path.isfile(full_path):
        for ext in ['.py', '.sh', '']:
            candidate = full_path + ext
            if os.path.isfile(candidate):
                full_path = candidate
                break

    exists = os.path.isfile(full_path)
    status = "OK" if exists else "MISSING"
    return path, exists, status


def main():
    print(f"[check_cron_scripts_exist] {datetime.now():%Y-%m-%d %H:%M}")
    print(f"  工作目录: {WORKDIR}")
    print(f"  任务配置: {CRON_JSON}")
    print("-" * 60)

    if not os.path.exists(CRON_JSON):
        print(f"❌ jobs.json 不存在（路径：{CRON_JSON}），无法检查")
        return

    with open(CRON_JSON, 'r', encoding='utf-8') as f:
        data = json.load(f)

    jobs = data.get('jobs', [])

    all_ok = True
    checked_count = 0
    missing_jobs = []

    for job in jobs:
        job_id   = job.get('id', job.get('job_id', 'unknown'))
        job_name = job.get('name', '未命名')
        prompt   = job.get('description', job.get('prompt', ''))

        script_paths = extract_script_paths(prompt)
        if not script_paths:
            continue  # 没有引用脚本的任务跳过

        for path in script_paths:
            checked_count += 1
            original_path, exists, status = check_script(path)
            job_marker = f"[{job_id}]"
            if status == "MISSING":
                all_ok = False
                print(f"❌ {job_marker} {job_name}")
                print(f"   脚本: {original_path}")
                print(f"   状态: MISSING（不存在）")
                missing_jobs.append({
                    'job_id': job_id,
                    'job_name': job_name,
                    'script': original_path
                })
                print()

    print("-" * 60)
    print(f"检查完成：共检查 {checked_count} 个脚本引用")
    if all_ok:
        print("✅ 全部正常，没有 MISSING")
    else:
        print(f"❌ 共 {len(missing_jobs)} 个 MISSING，请修复后再运行 cron")
        for mj in missing_jobs:
            print(f"   - [{mj['job_id']}] {mj['job_name']} → {mj['script']}")

    print()
    return all_ok


if __name__ == "__main__":
    ok = main()
    exit(0 if ok else 1)