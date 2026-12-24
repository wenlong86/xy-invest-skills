#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: push_daemon.py
# MIGRATED_AT: 2026-06-07
# ========================================

"""
Push reports from push_queue to all configured channels.
"""
import sys
import os
import json
import time
import shutil
from pathlib import Path

# Setup paths
BASE_DIR = Path("/home/ubuntu/xy-investment-brain")
QUEUE_DIR = BASE_DIR / "scripts" / "push_queue"
PUSHED_DIR = BASE_DIR / "scripts" / "pushed"
PUSHED_DIR.mkdir(exist_ok=True)

# Add hermes to path
sys.path.insert(0, "/home/ubuntu/.hermes/hermes-agent")
from tools.send_message_tool import send_message_tool

CHANNELS = [
    ("feishu", "oc_3a2f98cdefb626598dbfdf0d39881cb2"),
    ("weixin", "o9cq80xCsSTMV4ioThTvDkQJ5sWg@im.wechat"),
    ("qqbot", "65CE4F0DA6767E93CA68742FCDAA06C3"),
]

def sync_send(target: str, message: str, retries: int = 3, retry_delay: int = 30) -> dict:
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
            error = result.get("error", "")
            if any(x in error.lower() for x in ["timeout", "connection", "websocket", "network", "gateway"]):
                last_error = error
                if attempt < retries - 1:
                    print(f"  Attempt {attempt+1}/{retries} failed for {target}: {error}")
                    print(f"  Waiting {retry_delay}s before retry...")
                    time.sleep(retry_delay)
                    continue
            else:
                return {"success": False, "error": error, "target": target}
        except Exception as e:
            last_error = str(e)
            if attempt < retries - 1:
                print(f"  Attempt {attempt+1}/{retries} exception for {target}: {e}")
                print(f"  Waiting {retry_delay}s before retry...")
                time.sleep(retry_delay)
    return {"success": False, "error": last_error, "target": target}


def process_queue_file(filepath: Path) -> dict:
    """Process a single queue file. Returns success count."""
    filename = filepath.name
    message = filepath.read_text(encoding="utf-8")
    print(f"\nProcessing: {filename} ({len(message)} chars)")

    results = []
    for platform, chat_id in CHANNELS:
        target = f"{platform}:{chat_id}"
        print(f"\nSending to {platform}...")
        result = sync_send(target, message, retries=3, retry_delay=30)
        results.append((platform, result))
        if result["success"]:
            print(f"  SUCCESS on attempt {result['attempt']}")
        else:
            print(f"  FAILED: {result.get('error', 'unknown')}")

    success_count = sum(1 for _, r in results if r["success"])
    print(f"\nSummary: {success_count}/{len(CHANNELS)} channels succeeded")

    # Archive if at least one channel succeeded
    if success_count > 0:
        dst = PUSHED_DIR / filename
        shutil.move(str(filepath), str(dst))
        print(f"Archived to {dst}")
    else:
        print("All channels failed - keeping in queue")

    return {
        "filename": filename,
        "success_count": success_count,
        "total_channels": len(CHANNELS),
        "results": [(p, r["success"], r.get("error")) for p, r in results]
    }


def main():
    # Check for queue files
    queue_files = sorted(QUEUE_DIR.glob("*.txt"))
    if not queue_files:
        print("No files in push queue")
        return

    print(f"Found {len(queue_files)} files in queue")

    all_results = []
    for filepath in queue_files[:10]:  # Max 10 files
        try:
            result = process_queue_file(filepath)
            all_results.append(result)
        except Exception as e:
            print(f"Error processing {filepath}: {e}")
            all_results.append({
                "filename": filepath.name,
                "error": str(e),
                "success_count": 0
            })

    # Print summary
    print("\n" + "=" * 60)
    print("OVERALL SUMMARY")
    print("=" * 60)
    for r in all_results:
        if "error" in r:
            print(f"  FAIL: {r['filename']} - {r['error']}")
        else:
            status = "OK" if r["success_count"] > 0 else "FAIL"
            print(f"  {status}: {r['filename']} ({r['success_count']}/{r['total_channels']} channels)")

    return 0


if __name__ == "__main__":
    sys.exit(main())