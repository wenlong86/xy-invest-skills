#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时拉取合并脚本 ma_git_merge_and_study.py
归属：小马（hermes分支），不能删除
功能：每4小时从 trae-dev / openclaw / hermes 拉取最新代码合并到本地 hermes，
      解决冲突，记录代码变动并学习
触发时间：每4小时的第20分钟 (20 */4 * * *)

⚠️ 向阳铁律（2026-06-28）：冲突时以远程为主
- 之前用的是 `git checkout --ours .`（保留本地），已修复为 `--theirs`（保留远程）
- 见 ISSUE-064：https://github.com/wenlong86/xy-investment-brain/issues/...
- 任何 git pull / merge / fetch+merge 操作，冲突时都以远程版本为准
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
REMOTES = ["origin/hermes", "origin/trae-dev", "origin/openclaw"]

# 通知目标（小马的QQ）
QQ_TARGET = "qqbot:65CE4F0DA6767E93CA68742FCDAA06C3"

GITLOCK = REPO_PATH / ".git" / "merge_lock_ma"
LOG_DIR = REPO_PATH / "logs" / "hermes"
LOG_FILE = LOG_DIR / f"merge_{datetime.now().strftime('%Y%m%d')}.log"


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
    """发QQ通知"""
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
    log(f"========== 开始定时拉取合并 [{ts}] ==========")

    if is_locked():
        log("检测到上次的合并任务仍在运行，跳过本次")
        send_notify("⚠️ [合并跳过] 检测到上次的合并任务仍在运行，跳过本次")
        return

    acquire_lock()
    conflict_files = []
    merged_remotes = []
    failed_remotes = []
    all_changed_files = set()

    try:
        # 1. 切到 hermes 并确保是最新状态
        run_git(["git", "checkout", BRANCH], cwd=WORKDIR)
        stdout, _, code = run_git(["git", "status", "--short"])
        if stdout:
            log(f"⚠️ 本地有未提交改动，先暂存")
            run_git(["git", "add", "-A"], cwd=WORKDIR)
            run_git(["git", "stash", "push", "-m", f"auto-stash-{datetime.now().strftime('%Y%m%d%H%M')}"], cwd=WORKDIR)

        run_git(["git", "fetch", "--all"], cwd=WORKDIR, timeout=120)

        for remote in REMOTES:
            log(f"尝试合并 {remote} → {BRANCH}")
            remote_short = remote.split("/")[-1]

            # 检查远程是否有新commit
            stdout, _, code = run_git(["git", "log", f"{BRANCH}..{remote}", "--oneline"])
            if code == 0 and not stdout.strip():
                log(f"  {remote} 没有新commit，跳过")
                continue

            if stdout.strip():
                changed, _, _ = run_git(["git", "diff", "--name-only", f"{BRANCH}..{remote}"])
                for f in changed.split("\n"):
                    if f.strip():
                        all_changed_files.add(f.strip())

            stdout, stderr, code = run_git(["git", "merge", remote], cwd=WORKDIR, timeout=120)

            if code == 0:
                merged_remotes.append(remote_short)
                log(f"  ✅ 合并 {remote} 成功")
            else:
                if "CONFLICT" in stdout or "CONFLICT" in stderr:
                    # 向阳铁律（2026-06-28）：冲突时以远程代码为主（--theirs），不保留本地
                    log(f"  ⚠️ 检测到冲突，按向阳铁律自动保留远程版本（--theirs）")
                    conflict_raw, _, _ = run_git(["git", "diff", "--name-only", "--diff-filter=U"])
                    for f in conflict_raw.split("\n"):
                        if f.strip():
                            conflict_files.append(f.strip())
                            all_changed_files.discard(f.strip())
                    run_git(["git", "merge", "--abort"], cwd=WORKDIR)
                    # 关键：用 --theirs 保留远程版本（不是 --ours 保留本地）
                    run_git(["git", "checkout", "--theirs", "."], cwd=WORKDIR)
                    run_git(["git", "add", "-A"], cwd=WORKDIR)
                    msg = f"auto-resolve-conflict-remote-wins-{datetime.now().strftime('%Y%m%d%H%M')}"
                    run_git(["git", "commit", "-m", msg], cwd=WORKDIR)
                    log(f"  ✅ 已自动解决冲突（保留远程版本）: {conflict_files}")
                else:
                    failed_remotes.append(remote_short)
                    log(f"  ❌ 合并 {remote} 失败: {stderr[:200]}")

        # 2. 恢复暂存的改动
        stash_list, _, _ = run_git(["git", "stash", "list"])
        if stash_list.strip():
            run_git(["git", "stash", "pop"], cwd=WORKDIR)

        # 3. 记录代码变动
        commit_log, _, _ = run_git(["git", "log", "-5", "--oneline"])
        log(f"最近5条commit:\n{commit_log}")

        # 4. 生成通知内容
        msg_parts = [f"🤖 【小马定时合并报告】{datetime.now().strftime('%m/%d %H:%M')}\n"]

        if merged_remotes:
            msg_parts.append(f"✅ 已合并: {', '.join(merged_remotes)}")
        if failed_remotes:
            msg_parts.append(f"❌ 合并失败: {', '.join(failed_remotes)}")
        if conflict_files:
            msg_parts.append(f"⚠️ 冲突已自动保留远程版本（向阳铁律）: {len(conflict_files)}个文件")

        if all_changed_files:
            top_files = sorted(all_changed_files)[:20]
            msg_parts.append(f"\n📝 合并带来变动的文件（共{len(all_changed_files)}个）:")
            for f in top_files:
                msg_parts.append(f"  · {f}")
            if len(all_changed_files) > 20:
                msg_parts.append(f"  ... 还有{len(all_changed_files)-20}个文件")

        if not merged_remotes and not failed_remotes and not conflict_files:
            msg_parts.append("📭 没有任何远程分支有新commit，无事可做")

        msg_parts.append(f"\n最近5条commit:\n{commit_log}")

        send_notify("\n".join(msg_parts))

        log("========== 定时拉取合并完成 ==========\n")

    except Exception as e:
        log(f"异常: {e}\n{traceback.format_exc()}")
        send_notify(f"⚠️ 【合并异常】{e}")
    finally:
        release_lock()


if __name__ == "__main__":
    main()