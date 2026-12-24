#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时推送脚本 ma_git_push_all.py
归属：小马（hermes分支），不能删除
功能：每4小时的第20分钟，检查本地所有变动，按.gitignore规则提交并推送到远程hermes
触发时间：每4小时的第20分钟 (20 1/4 * * *)
"""
import os
import sys
import json
import subprocess
import traceback
from datetime import datetime
from pathlib import Path

# ========== 配置 ==========
REPO_PATH = Path(__file__).parent.parent.resolve()
WORKDIR = str(REPO_PATH)
BRANCH = "hermes"

QQ_TARGET = "qqbot:65CE4F0DA6767E93CA68742FCDAA06C3"

GITLOCK = REPO_PATH / ".git" / "push_lock_ma"
LOG_DIR = REPO_PATH / "logs" / "hermes"
LOG_FILE = LOG_DIR / f"push_{datetime.now().strftime('%Y%m%d')}.log"


def log(msg):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def run_git(cmd, cwd=None, timeout=60):
    cwd = cwd or WORKDIR
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return result.stdout.strip(), result.stderr.strip(), result.returncode


def is_locked():
    return GITLOCK.exists() and (datetime.now() - datetime.fromtimestamp(GITLOCK.stat().st_mtime)).seconds < 3600


def acquire_lock():
    GITLOCK.parent.mkdir(parents=True, exist_ok=True)
    GITLOCK.touch()


def release_lock():
    if GITLOCK.exists():
        GITLOCK.unlink()


def send_notify(message: str):
    try:
        sys.path.insert(0, "/home/ubuntu/.hermes/hermes-agent")
        from tools.send_message_tool import send_message_tool
        result_json = send_message_tool({
            "action": "send",
            "target": QQ_TARGET,
            "message": message
        })
        result = json.loads(result_json)
        if result.get("success"):
            log("QQ通知发送成功")
        else:
            log(f"QQ通知发送失败: {result.get('error')}")
    except Exception as e:
        log(f"QQ通知异常: {e}")


def main():
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    log(f"========== 开始定时推送 [{ts}] ==========")

    if is_locked():
        log("检测到上次的推送任务仍在运行，跳过本次")
        send_notify("⚠️ [推送跳过] 检测到上次的推送任务仍在运行，跳过本次")
        return

    acquire_lock()

    try:
        run_git(["git", "checkout", BRANCH], cwd=WORKDIR)

        status_raw, _, _ = run_git(["git", "status", "--short"])
        has_changes = bool(status_raw.strip())

        if not has_changes:
            log("本地没有任何变动，无需推送")
            send_notify(f"📭 [{ts}] 本地无变动，跳过推送")
            return

        # 按.gitignore规则add
        run_git(["git", "add", "-A"], cwd=WORKDIR)

        # 检查实际暂存了哪些文件
        staged_raw, _, _ = run_git(["git", "diff", "--cached", "--name-only"])
        staged_files = [f.strip() for f in staged_raw.split("\n") if f.strip()]

        if not staged_files:
            log("add后没有文件被暂存（可能全被.gitignore忽略），跳过推送")
            return

        log(f"即将提交并推送 {len(staged_files)} 个文件")

        timestamp = datetime.now().strftime("%Y%m%d%H%M")
        commit_msg = f"sync: local changes {timestamp}"
        stdout, stderr, code = run_git(["git", "commit", "-m", commit_msg], cwd=WORKDIR)

        if code != 0:
            log(f"提交失败: {stderr[:300]}")
            send_notify(f"❌ 提交失败: {stderr[:200]}")
            return

        log(f"提交成功: {commit_msg}")

        stdout, stderr, code = run_git(["git", "push", "origin", BRANCH], cwd=WORKDIR, timeout=120)

        if code == 0:
            log("推送成功")
            top_files = staged_files[:20]
            msg = [
                f"✅ 【小马定时推送报告】{datetime.now().strftime('%m/%d %H:%M')}",
                f"📦 已提交并推送 {len(staged_files)} 个文件到 {BRANCH}",
                "",
                "📝 本次提交的文件:"
            ]
            for f in top_files:
                msg.append(f"  · {f}")
            if len(staged_files) > 20:
                msg.append(f"  ... 还有{len(staged_files)-20}个文件")
            send_notify("\n".join(msg))
        else:
            log(f"推送失败: {stderr[:300]}")
            send_notify(f"❌ 推送失败: {stderr[:200]}")

        log("========== 定时推送完成 ==========\n")

    except Exception as e:
        log(f"异常: {e}\n{traceback.format_exc()}")
        send_notify(f"⚠️ 【推送异常】{e}")
    finally:
        release_lock()


if __name__ == "__main__":
    main()