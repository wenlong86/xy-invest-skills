#!/usr/bin/env python3
"""
AI任务日志记录宏
在AI对话中直接使用，无需切换到命令行

用法：
  在AI对话中说：
  "记录任务：git | 代码合并巡检 | success | 合并完成"

  或者更详细：
  "记录：service=git, task=数据源探索, status=success, summary=发现新数据源, details=富途开放接口可用"
"""

import sys
import os

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

def parse_and_log(input_text: str):
    """
    解析自然语言输入并记录日志

    输入格式：
    - 简单格式："记录任务：git | 代码合并巡检 | success | 合并完成"
    - 详细格式："记录：service=git, task=数据源探索, status=success, ..."
    """
    from scripts.operations.log_task import log_task

    # 尝试解析简单格式（用 | 分隔）
    if "|" in input_text:
        parts = [p.strip() for p in input_text.split("|")]
        if len(parts) >= 4:
            service = parts[0].replace("记录任务：", "").strip()
            task = parts[1].strip()
            status = parts[2].strip()
            summary = parts[3].strip() if len(parts) > 3 else ""
            details = parts[4].strip() if len(parts) > 4 else ""

            log_task(service=service, task=task, status=status, summary=summary, details=details)
            return True

    # 尝试解析详细格式（用逗号分隔的key=value）
    if "=" in input_text:
        import re
        pattern = r'(\w+)=(.+?)(?=,\s*\w+=|$)'
        matches = re.findall(pattern, input_text)

        params = {}
        for key, value in matches:
            params[key.strip()] = value.strip()

        if 'service' in params and 'task' in params:
            log_task(
                service=params.get('service', ''),
                task=params.get('task', ''),
                status=params.get('status', 'success'),
                summary=params.get('summary', ''),
                details=params.get('details', '')
            )
            return True

    return False


if __name__ == '__main__':
    if len(sys.argv) > 1:
        # 从命令行参数读取
        input_text = ' '.join(sys.argv[1:])
        if not parse_and_log(input_text):
            print("❌ 格式错误，请使用以下格式之一：")
            print("  1. 记录任务：git | 代码合并巡检 | success | 合并完成")
            print("  2. 记录：service=git, task=数据源探索, status=success, summary=发现新数据源")
    else:
        # 交互模式
        print("请输入任务记录（格式：service | task | status | summary）:")
        input_text = input()
        parse_and_log(input_text)
