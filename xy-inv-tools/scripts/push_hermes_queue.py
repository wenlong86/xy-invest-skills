#!/usr/bin/env python3
"""
Hermes-native push script: reads from data/hermes/_push/queue/, sends via send_message_tool

修复记录（2026-06-12）：
- 新增脚本级重试：每文件失败后等60s再重试，最多3次
- QQ消息转文本表格格式，避免Markdown表格渲染失败
- 失败通知写入专门日志文件，供巡检发现
"""
import sys
import os
import json
import time
import shutil
from datetime import datetime
from pathlib import Path

BASE_DIR = Path("/home/ubuntu/xy-investment-brain")
QUEUE_DIR = BASE_DIR / "data" / "hermes" / "_push" / "queue"
PUSHED_DIR = BASE_DIR / "data" / "hermes" / "_push" / "pushed"
PUSHED_DIR.mkdir(parents=True, exist_ok=True)

# 失败日志（供成长日报巡检发现）
FAIL_LOG = BASE_DIR / "logs" / "hermes" / "push_failures.log"
FAIL_LOG.parent.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, "/home/ubuntu/.hermes/hermes-agent")
from tools.send_message_tool import send_message_tool

CHAT_IDS = {
    "feishu": "oc_3a2f98cdefb626598dbfdf0d39881cb2",
    "qqbot": "65CE4F0DA6767E93CA68742FCDAA06C3",
}
CHANNELS = list(CHAT_IDS.items())

def text_table(message: str) -> str:
    """
    QQ推送预处理：
    1. --- 分隔线 → ═ 分隔线（QQ不支持长划线渲染）
    2. 保留 Markdown 表格（QQ 支持 Markdown 表格渲染）
    """
    lines = message.split('\n')
    out = []
    for line in lines:
        stripped = line.strip()
        # --- 分隔线 → ═ 分隔线
        if stripped == '---':
            out.append('═══════════════════════════════')
        else:
            out.append(line)
    return '\n'.join(out)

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
            if "rate limited" in error.lower() or "rate_limit" in error.lower() or "iLink sendmessage" in error.lower():
                print(f"  Rate limited for {target}: skipping retries")
                return {"success": False, "error": error, "target": target, "rate_limited": True}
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

def read_message(filepath: Path) -> str:
    """读取队列文件，JSON文件解析content字段，md/txt文件直接读内容。"""
    raw = filepath.read_text(encoding="utf-8")
    if filepath.suffix == ".json":
        try:
            data = json.loads(raw)
            # JSON格式报告引擎：content字段是实际报告内容
            if isinstance(data, dict) and "content" in data:
                return data["content"]
        except json.JSONDecodeError:
            pass
    return raw

def process_queue_file(filepath: Path, script_retries: int = 3, script_retry_delay: int = 60) -> dict:
    """
    处理单个队列文件，失败时脚本级重试（每60s重试一次，最多3次）。
    script_retries: 总尝试次数（含第一次）
    """
    filename = filepath.name
    raw_message = read_message(filepath)
    print(f"\nProcessing: {filename} ({len(raw_message)} chars)")

    # QQ用文本格式，飞书用原始Markdown格式
    feishu_msg = raw_message
    qq_msg = text_table(raw_message)

    last_script_error = None
    for script_attempt in range(script_retries):
        results = []
        channel_messages = [("feishu", feishu_msg), ("qqbot", qq_msg)]

        for platform, msg in channel_messages:
            target = f"{platform}:{CHAT_IDS[platform]}"
            print(f"\nSending to {platform} (attempt {script_attempt+1}/{script_retries})...")
            result = sync_send(target, msg, retries=3, retry_delay=30)
            results.append((platform, result))
            if result["success"]:
                print(f"  SUCCESS on attempt {result['attempt']}")
            else:
                print(f"  FAILED: {result.get('error', 'unknown')}")

        success_count = sum(1 for _, r in results if r["success"])
        print(f"\nSummary: {success_count}/{len(CHANNELS)} channels succeeded")

        if success_count > 0:
            dst = PUSHED_DIR / filename
            shutil.move(str(filepath), str(dst))
            print(f"Archived to {dst}")
            if script_attempt > 0:
                print(f"  ✅ Recovered after {script_attempt} retries")
            return {
                "filename": filename,
                "success_count": success_count,
                "total_channels": len(CHANNELS),
                "results": [(p, r["success"], r.get("error")) for p, r in results],
                "script_attempts": script_attempt + 1,
            }
        else:
            last_script_error = "; ".join([f"{p}: {r.get('error','unknown')}" for p, r in results])
            print(f"\n  ⚠️ All channels failed (attempt {script_attempt+1}/{script_retries})")
            if script_attempt < script_retries - 1:
                print(f"  ⏳ Waiting {script_retry_delay}s before retry...")
                time.sleep(script_retry_delay)

    # 全部失败
    print(f"\n  🔴 All {script_retries} attempts failed - keeping in queue")
    # 写失败日志（供成长日报巡检发现）
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(FAIL_LOG, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {filename} FAILED after {script_retries} attempts: {last_script_error}\n")

    return {
        "filename": filename,
        "error": last_script_error,
        "success_count": 0,
        "total_channels": len(CHANNELS),
        "results": [],
        "script_attempts": script_retries,
    }

def main():
    if not QUEUE_DIR.exists():
        print("Queue directory does not exist")
        return 0  # 目录不存在不算错误

    queue_files = sorted(QUEUE_DIR.glob("*.txt")) + \
                   sorted(QUEUE_DIR.glob("*.json")) + \
                   sorted(QUEUE_DIR.glob("*.md"))
    if not queue_files:
        print("No files in push queue - nothing to do")
        return 0  # 队列空是正常状态，不是错误

    print(f"Found {len(queue_files)} files in queue")

    all_results = []
    for filepath in queue_files[:10]:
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

    print("\n" + "=" * 60)
    print("OVERALL SUMMARY")
    print("=" * 60)
    for r in all_results:
        if "error" in r:
            print(f"  FAIL: {r['filename']} - {r['error']}")
        else:
            status = "OK" if r["success_count"] > 0 else "FAIL"
            print(f"  {status}: {r['filename']} ({r['success_count']}/{r['total_channels']} channels)")
            for p, ok, err in r["results"]:
                mark = "✓" if ok else f"✗ ({err})"
                print(f"      {p}: {mark}")

    return 0

if __name__ == "__main__":
    sys.exit(main())