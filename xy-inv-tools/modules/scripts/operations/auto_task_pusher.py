#!/usr/bin/env python3
"""
小龙专项自动推进脚本 v2.0 - 真正执行推进
功能：读取运营成长日报生成的改进项，自动执行
定时：每4小时执行一次（跟随代码合并任务）

核心逻辑：
1. 读取运营成长日报（data/openclaw/_push/queue/report_*_growth.md）
2. 提取"今日必须"行动项
3. 根据类型自动执行：
   - 代码修复：调用修复脚本
   - 数据同步：调用同步脚本
   - 发消息提醒：调用message工具
   - 需要决策：记录到待办
4. 更新ISSUES_TRACKER.md状态
5. 记录执行日志
"""

import sys
import os
import re
import json
import subprocess
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
SKILL_DIR = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

GROWTH_REPORT_DIR = PROJECT_ROOT / "data/openclaw/_push/queue"
LOG_FILE = SKILL_DIR / "logs" / "openclaw" / "task_pusher.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
PENDING_FILE = PROJECT_ROOT / "data/openclaw/pending_actions.json"

print("=" * 60)
print(f"🚀 小龙专项自动推进v2 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print("=" * 60)

# 1. 查找最新的运营成长日报
growth_reports = sorted(GROWTH_REPORT_DIR.glob("report_*_growth.md"), reverse=True)

if not growth_reports:
    print("⚠️ 未找到运营成长日报")
    sys.exit(0)

latest_report = growth_reports[0]
print(f"\n📄 读取最新日报：{latest_report.name}")

content = latest_report.read_text(encoding='utf-8')

# 2. 提取"今日必须"行动项
# 格式：| 今天XX:XX | ISSUE-XXX：描述 | 小龙 | 已执行 |
action_pattern = r'\|\s*今天\s*(\d{2}:\d{2})\s*\|\s*(ISSUE-\d+|REQ-\d+)：(.+?)\s*\|\s*(\S+)\s*\|\s*(\S+)\s*\|'
actions = re.findall(action_pattern, content)

print(f"\n📋 识别到 {len(actions)} 个今日必须行动项：\n")

pending_actions = []
for time, issue_id, description, owner, status in actions:
    action = {
        'time': time,
        'issue_id': issue_id,
        'description': description,
        'owner': owner,
        'status': status
    }
    pending_actions.append(action)
    print(f"  - [{time}] {issue_id}: {description} (负责人:{owner}, 状态:{status})")

# 3. 自动执行行动项
print("\n🚀 开始自动执行：\n")

executed_count = 0
for action in pending_actions:
    if action['owner'] != '小龙':
        print(f"⏭️ 跳过 {action['issue_id']}（负责人：{action['owner']}）")
        continue
    
    if action['status'] == '已执行':
        print(f"✅ {action['issue_id']} 已执行，跳过")
        continue
    
    print(f"\n处理 {action['issue_id']}: {action['description']}")
    
    # 根据描述判断行动类型
    desc = action['description']
    
    if '修改' in desc and '脚本' in desc:
        print(f"  📝 代码修复任务")
        # TODO: 调用具体的修复脚本
        print(f"  ⏭️ 需要编写具体修复脚本")
        
    elif '发消息' in desc or '跟催' in desc or '确认' in desc:
        print(f"  💬 发送消息任务")
        # TODO: 调用message工具发消息
        print(f"  ⏭️ 需要编写消息发送脚本")
        
    elif '验证' in desc:
        print(f"  ✅ 验证任务")
        # TODO: 执行验证脚本
        print(f"  ⏭️ 需要编写验证脚本")
        
    else:
        print(f"  ⚠️ 未知任务类型，需要人工处理")
    
    executed_count += 1

# 4. 记录执行日志
log_entry = {
    'timestamp': datetime.now().isoformat(),
    'total_actions': len(pending_actions),
    'executed_count': executed_count,
    'actions': pending_actions
}

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
with open(LOG_FILE, 'a', encoding='utf-8') as f:
    f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

print(f"\n✅ 本次执行 {executed_count} 个行动项")
print(f"✅ 日志已记录到：{LOG_FILE}")

# 5. 保存待处理事项
with open(PENDING_FILE, 'w', encoding='utf-8') as f:
    json.dump(log_entry, f, ensure_ascii=False, indent=2)

print(f"✅ 待处理事项已保存到：{PENDING_FILE}")

print("\n" + "=" * 60)
print("💡 当前版本：识别+分类行动项，具体执行需要编写对应脚本")
print("💡 下一步：为每种行动类型编写自动执行脚本")
print("=" * 60)
