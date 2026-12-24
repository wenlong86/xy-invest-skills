#!/usr/bin/env python3
"""Process push_queue files and send to all channels."""
import sys
import json
import time
import shutil
from pathlib import Path

sys.path.insert(0, "/home/ubuntu/.hermes/hermes-agent")
from tools.send_message_tool import send_message_tool

CHANNELS = [
    ("feishu", "oc_3a2f98cdefb626598dbfdf0d39881cb2"),
    ("weixin", "o9cq80xCsSTMV4ioThTvDkQJ5sWg@im.wechat"),
    ("qqbot", "65CE4F0DA6767E93CA68742FCDAA06C3"),
]

QUEUE_DIR = Path("/home/ubuntu/xy-investment-brain/scripts/push_queue")
PUSHED_DIR = Path("/home/ubuntu/xy-investment-brain/scripts/pushed")
PUSHED_DIR.mkdir(exist_ok=True)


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
                    print(f"  ⚠️ Attempt {attempt+1}/{retries} failed for {target}: {error}")
                    print(f"  ⏳ Waiting {retry_delay}s before retry...")
                    time.sleep(retry_delay)
                    continue
            else:
                return {"success": False, "error": error, "target": target}
        except Exception as e:
            last_error = str(e)
            if attempt < retries - 1:
                print(f"  ⚠️ Attempt {attempt+1}/{retries} exception for {target}: {e}")
                print(f"  ⏳ Waiting {retry_delay}s before retry...")
                time.sleep(retry_delay)
    return {"success": False, "error": last_error, "target": target}


def determine_report_type(filename: str) -> str:
    """Determine report type from filename."""
    name = filename.lower()
    if "weekly" in name:
        return "weekly"
    if "noon" in name:
        return "noon"
    if "evening" in name:
        return "evening"
    if "daily" in name:
        return "daily"
    if "opportunity" in name:
        return "opportunity"
    return "unknown"


def process_file(filepath: Path):
    """Process a single queue file."""
    print(f"\n{'='*60}")
    print(f"📄 Processing: {filepath.name}")
    
    content = filepath.read_text(encoding="utf-8")
    print(f"📝 Report type: {determine_report_type(filepath.name)}, chars: {len(content)}")
    
    results = []
    for platform, chat_id in CHANNELS:
        target = f"{platform}:{chat_id}"
        print(f"\n📤 Pushing to {platform} ({chat_id[:20]}...)...")
        result = sync_send(target, content, retries=3, retry_delay=30)
        results.append((platform, result))
        if result["success"]:
            print(f"  ✅ Success on attempt {result['attempt']}")
        else:
            print(f"  ❌ Failed: {result.get('error', 'unknown')}")
    
    print(f"\n{'='*60}")
    success_count = sum(1 for _, r in results if r["success"])
    print(f"📊 Push summary: {success_count}/{len(CHANNELS)} channels succeeded")
    
    for platform, r in results:
        status = "✅" if r["success"] else "❌"
        print(f"  {status} {platform}")
    
    if success_count > 0:
        print(f"\n📝 Marking as pushed: {filepath.name}")
        dst = PUSHED_DIR / filepath.name
        shutil.move(str(filepath), str(dst))
        print(f"  ✅ Moved to {dst}")
        return True
    else:
        print(f"\n⚠️ All channels failed - keeping file for retry")
        return False


def main():
    # Get all queue files, sorted oldest first
    files = sorted(QUEUE_DIR.glob("*.txt"))
    if not files:
        print("✅ No files in queue")
        return
    
    print(f"📋 Found {len(files)} files in queue")
    
    # Limit to 10 files
    files = files[:10]
    print(f"📋 Processing up to {len(files)} files")
    
    success_files = []
    fail_files = []
    
    for f in files:
        try:
            if process_file(f):
                success_files.append(f.name)
            else:
                fail_files.append(f.name)
        except Exception as e:
            print(f"❌ Error processing {f.name}: {e}")
            fail_files.append(f.name)
    
    print(f"\n{'='*60}")
    print(f"🎉 Queue processing complete!")
    print(f"  ✅ Success: {len(success_files)} - {success_files}")
    print(f"  ❌ Failed: {len(fail_files)} - {fail_files}")


if __name__ == "__main__":
    sys.exit(main())