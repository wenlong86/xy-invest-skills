#!/usr/bin/env python3
"""
定时任务日志记录工具
供大模型触发的任务记录日志

用法：
  python3 scripts/operations/log_task.py \\
    --service "git" \\
    --task "代码合并巡检" \\
    --status "success" \\
    --summary "合并3个分支，无冲突" \\
    --details "hermes/trae-dev/openclaw都已最新"

或者作为模块导入：
  from scripts.operations.log_task import log_task
  log_task(service="git", task="代码合并巡检", status="success", ...)
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os
import json
from datetime import datetime

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from modules.core.path_config import configure_path, LOGS_PATH
configure_path()

LOG_DIR = LOGS_PATH
PROGRESS_DIR = os.path.join(LOG_DIR, "daily_progress")


def log_task(service: str, task: str, status: str, summary: str = "", details: str = "", **kwargs):
    """
    记录定时任务执行日志

    Args:
        service: 服务类型（data_fetch/report/risk/git/learning/trading等）
        task: 任务名称（如"代码合并巡检"）
        status: 执行状态（success/failed/partial）
        summary: 简要总结（如"合并3个分支"）
        details: 详细信息（如具体冲突、错误信息等）
        **kwargs: 扩展字段（支持记录完整的执行明细）

    示例（简单格式）：
        log_task(service="git", task="代码合并巡检", status="success")

    示例（完整明细）：
        log_task(
            service="git",
            task="代码合并巡检",
            status="success",
            merge={"branches": ["origin/hermes"], "commits": 1},
            inspection={"type": "日常", "result": "通过"},
            tasks=[{"name": "ISSUE-018", "result": "已完成"}]
        )
    """
    # 确保目录存在
    os.makedirs(PROGRESS_DIR, exist_ok=True)

    # 生成记录
    now = datetime.now()
    record = {
        "id": now.strftime("%H%M%S"),
        "time": now.strftime("%H:%M"),
        "round": "",  # 可选：轮次标记
        "service": service,
        "task_name": task,
        "status": status,
        "summary": summary,
        "details": details,
        "timestamp": now.isoformat()
    }

    # 合并扩展字段（支持记录完整的执行明细）
    record.update(kwargs)

    # 写入当天的日志文件
    date_str = now.strftime("%Y-%m-%d")
    log_file = os.path.join(PROGRESS_DIR, f"{date_str}.json")

    # 读取现有记录
    records = []
    if os.path.exists(log_file):
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                records = json.load(f)
        except:
            records = []

    # 添加新记录
    records.append(record)

    # 写回文件
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    # 打印确认
    print(f"✅ 日志已记录：{service} | {task} | {status}")
    print(f"   文件：{log_file}")
    print(f"   时间：{record['time']}")


if __name__ == '__main__':
    import argparse
    import json

    parser = argparse.ArgumentParser(description='定时任务日志记录工具')
    parser.add_argument('--service', required=True, help='服务类型')
    parser.add_argument('--task', required=True, help='任务名称')
    parser.add_argument('--status', required=True, help='执行状态（success/failed/partial）')
    parser.add_argument('--summary', default='', help='简要总结')
    parser.add_argument('--details', default='', help='详细信息')
    parser.add_argument('--json', default='', help='完整明细（JSON格式，支持记录完整的执行过程）')

    args = parser.parse_args()

    # 解析JSON格式的完整明细
    kwargs = {}
    if args.json:
        try:
            kwargs = json.loads(args.json)
        except json.JSONDecodeError as e:
            print(f"❌ JSON解析失败: {e}")
            print("示例格式: '{\"merge\": {\"branches\": [\"origin/hermes\"]}}'")
            sys.exit(1)

    log_task(
        service=args.service,
        task=args.task,
        status=args.status,
        summary=args.summary,
        details=args.details,
        **kwargs
    )
