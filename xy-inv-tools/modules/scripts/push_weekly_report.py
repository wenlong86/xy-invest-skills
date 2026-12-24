#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: push_weekly.py
# MIGRATED_AT: 2026-06-07
# ========================================

"""
Weekly report push script.
Pushes the weekly report to all enabled channels via Hermes send_message tool.
"""

import sys
import json
import time
import shutil
from pathlib import Path

# Add hermes-agent to path
sys.path.insert(0, "/home/ubuntu/.hermes/hermes-agent")

from tools.send_message_tool import send_message_tool
from gateway.config import load_gateway_config, Platform


def sync_send(target: str, message: str, retries: int = 3, retry_delay: int = 30) -> dict:
    """Send a message synchronously with retry logic."""
    last_error = None
    
    for attempt in range(retries):
        try:
            result_json = send_message_tool({
                "action": "send",
                "target": target,
                "message": message
            })
            result = json.loads(result_json)
            
            if result.get("success"):
                return {"success": True, "target": target, "attempt": attempt + 1}
            
            # Check if it's a network error that warrants retry
            error = result.get("error", "")
            if any(x in error.lower() for x in ["timeout", "connection", "websocket", "network", "gateway"]):
                last_error = error
                if attempt < retries - 1:
                    print(f"  ⚠️ Attempt {attempt+1}/{retries} failed for {target}: {error}")
                    print(f"  ⏳ Waiting {retry_delay}s before retry...")
                    time.sleep(retry_delay)
                    continue
            else:
                # Non-retryable error
                return {"success": False, "error": error, "target": target}
        except Exception as e:
            last_error = str(e)
            if attempt < retries - 1:
                print(f"  ⚠️ Attempt {attempt+1}/{retries} exception for {target}: {e}")
                print(f"  ⏳ Waiting {retry_delay}s before retry...")
                time.sleep(retry_delay)
    
    return {"success": False, "error": last_error, "target": target}


def main():
    # Channels to push to (from task description)
    # Note: QQ uses "qqbot" but QQ_CLIENT_SECRET is NOT set in .env
    # so QQ will fail with "not configured" - this is expected
    channels = [
        ("qqbot", "65CE4F0DA6767E93CA68742FCDAA06C3"),
        ("weixin", "o9cq80xCsSTMV4ioThTvDkQJ5sWg@im.wechat"),
        ("feishu", "oc_3a2f98cdefb626598dbfdf0d39881cb2"),
    ]
    
    # Read weekly report
    report_path = Path("/home/ubuntu/xy-investment-brain/scripts/push_queue/weekly_20260530.txt")
    if not report_path.exists():
        print("❌ Weekly report not found")
        sys.exit(1)
    
    message = report_path.read_text(encoding="utf-8")
    print(f"📄 Weekly report loaded: {len(message)} chars")
    
    # Push to each channel
    results = []
    for platform, chat_id in channels:
        target = f"{platform}:{chat_id}"
        print(f"\n📤 Pushing to {platform} ({chat_id[:20]}...)...")
        result = sync_send(target, message, retries=3, retry_delay=30)
        results.append(result)
        if result["success"]:
            print(f"  ✅ Success on attempt {result['attempt']}")
        else:
            print(f"  ❌ Failed: {result.get('error', 'unknown')}")
    
    # Summary
    print("\n" + "=" * 52)
    success_count = sum(1 for r in results if r["success"])
    print(f"📊 Push summary: {success_count}/{len(channels)} channels succeeded")
    for r in results:
        status = "✅" if r["success"] else "❌"
        print(f"  {status} {r['target'].split(':')[0]}")
    
    if success_count > 0:
        # Mark as pushed
        print("\n📝 Marking queue file as pushed...")
        push_dir = Path("/home/ubuntu/xy-investment-brain/scripts/push_queue")
        pushed_dir = Path("/home/ubuntu/xy-investment-brain/scripts/pushed")
        pushed_dir.mkdir(exist_ok=True)
        
        src = push_dir / "weekly_20260530.txt"
        dst = pushed_dir / "weekly_20260530.txt"
        if src.exists():
            shutil.move(str(src), str(dst))
            print(f"  ✅ Moved to {dst}")
    else:
        print("\n⚠️ All channels failed - keeping queue file for retry")
    
    return 0 if success_count > 0 else 1


if __name__ == "__main__":
    sys.exit(main())