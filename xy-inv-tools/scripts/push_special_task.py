#!/usr/bin/env python3
"""
专项问题推进脚本 - 发送提醒消息
用途：当专项超期或需要他人行动时，发送提醒消息
"""

import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def send_reminder_to_xiaoma():
    """发送提醒消息给小马"""
    message = """🐴 小马，PROJ-006消息频率控制优化专项已超期6天！

**专项状态**：
- 提出时间：2026-06-06
- 要求时间：2026-06-07
- 当前状态：等待你提交第1轮方案
- 超期天数：6天

**需要行动**：
请尽快提交第1轮方案到专项文档：
`docs/projects/PROJ-006-消息频率控制优化专项.md`

**三轮讨论机制**：
第1轮：各自给出方案 → 第2轮：整合建议 → 第3轮：向阳签字

---
🦞 小龙自动推进提醒（每4小时检查）"""

    # 使用sessions_send发送消息给小马
    # 小马的session key需要配置
    print("准备发送提醒消息给小马...")
    print(message)
    
    # TODO: 调用sessions_send工具
    # sessions_send(agentId="hermes", message=message)

if __name__ == "__main__":
    send_reminder_to_xiaoma()
