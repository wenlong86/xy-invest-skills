#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: push_temp.py
# MIGRATED_AT: 2026-06-07
# ========================================

import sys
sys.path.insert(0, "/home/ubuntu/.hermes/hermes-agent")
from tools.send_message_tool import send_message_tool
import json
import shutil
from pathlib import Path

message = open("scripts/push_queue/evening_20260605_1800.txt").read()

channels = [
    ("feishu", "oc_3a2f98cdefb626598dbfdf0d39881cb2"),
    ("weixin", "o9cq80xCsSTMV4ioThTvDkQJ5sWg@im.wechat"),
    ("qqbot", "65CE4F0DA6767E93CA68742FCDAA06C3"),
]

results = []
for platform, chat_id in channels:
    target = f"{platform}:{chat_id}"
    print(f"Sending to {platform}...")
    result = send_message_tool({"action": "send", "target": target, "message": message})
    r = json.loads(result)
    if r.get("success"):
        print(f"  SUCCESS")
        results.append((platform, True, None))
    else:
        print(f"  FAILED: {r.get('error', 'unknown')}")
        results.append((platform, False, r.get('error')))

success_count = sum(1 for _, ok, _ in results if ok)
print(f"\nResults: {success_count}/{len(channels)} succeeded")

if success_count > 0:
    src = Path("scripts/push_queue/evening_20260605_1800.txt")
    dst = Path("scripts/pushed/evening_20260605_1800.txt")
    shutil.move(str(src), str(dst))
    print("Moved to pushed/")
else:
    print("All failed - keeping in queue")