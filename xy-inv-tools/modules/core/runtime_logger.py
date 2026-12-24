#!/usr/bin/env python3
"""
向阳投资大脑 — 运行时日志系统

每日自动记录系统的运行状态：
  - 数据抓取：时间、数量、成功/失败
  - 报告生成：生成时间、内容摘要
  - 推送状态：推送目标、成功/失败

日志存储：~/xy-investment-brain/logs/YYYY-MM-DD.log
健康看板：~/xy-investment-brain/logs/health.json

用法：
  python runtime_logger.py                             # 查看今日日志
  python runtime_logger.py --today                     # 查看今日日志
  python runtime_logger.py --date 2026-04-26           # 查看指定日期
  python runtime_logger.py --health                    # 查看健康状态
  python runtime_logger.py --summary                   # 打印摘要
"""

import json
import os
import sys
from datetime import datetime, date
from typing import Dict, List, Optional


LOG_DIR = os.path.expanduser("~/xy-investment-brain/logs")
HEALTH_FILE = os.path.join(LOG_DIR, "health.json")


def ensure_dir():
    """确保日志目录存在"""
    os.makedirs(LOG_DIR, exist_ok=True)


def daily_log_path(dt: date = None) -> str:
    """获取当日日志文件路径"""
    if dt is None:
        dt = date.today()
    return os.path.join(LOG_DIR, f"{dt.isoformat()}.log")


def log_entry(
    category: str,
    event: str,
    status: str = "ok",
    detail: str = "",
    data: dict = None,
):
    """写入一条日志

    参数:
        category: 分类 (fetch/report/push)
        event: 事件名
        status: ok/warn/error
        detail: 文字描述
        data: 附加数据
    """
    ensure_dir()
    log_path = daily_log_path()

    entry = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "category": category,
        "event": event,
        "status": status,
        "detail": detail,
    }
    if data:
        entry["data"] = data

    # 写入日志文件
    emoji = {"ok": "✅", "warn": "⚠️", "error": "❌"}.get(status, "ℹ️")
    line = f"[{entry['time']}] {emoji} [{category.upper()}] {event}"
    if detail:
        line += f" — {detail}"
    if data:
        extra = " | ".join(f"{k}={v}" for k, v in data.items())
        line += f" | {extra}"

    with open(log_path, "a", encoding="utf-8") as f:
        f.write(line + "\n")

    # 更新健康看板
    _update_health(category, status, entry)

    return entry


def log_fetch(status: str, count: int, symbols: int, detail: str = ""):
    """记录数据抓取"""
    return log_entry(
        "fetch", "行情数据抓取", status,
        detail=detail or f"{symbols}只标的, {count}条",
        data={"symbols": symbols, "count": count},
    )


def log_report(report_type: str, status: str = "ok", detail: str = ""):
    """记录报告生成"""
    return log_entry(
        "report", f"{report_type}生成", status,
        detail=detail,
    )


def log_push(platform: str, report_type: str, status: str = "ok", detail: str = ""):
    """记录推送"""
    return log_entry(
        "push", f"{report_type}推送({platform})", status,
        detail=detail,
    )


def _update_health(category: str, status: str, entry: dict):
    """更新健康看板"""
    ensure_dir()
    health = {"last_updated": datetime.now().isoformat(), "today": {}, "recent": []}

    # 读取现有健康看板
    if os.path.exists(HEALTH_FILE):
        try:
            with open(HEALTH_FILE, "r") as f:
                health = json.load(f)
        except (json.JSONDecodeError, IOError):
            pass

    # 确保今天的数据存在
    today = date.today().isoformat()
    if "today" not in health:
        health["today"] = {}
    if today not in health["today"]:
        health["today"][today] = {"fetch": {"ok": 0, "warn": 0, "error": 0},
                                  "report": {"ok": 0, "warn": 0, "error": 0},
                                  "push": {"ok": 0, "warn": 0, "error": 0}}

    # 更新计数
    day_stats = health["today"][today]
    if category in day_stats:
        day_stats[category][status] = day_stats[category].get(status, 0) + 1

    # 保留最近50条事件
    if "recent" not in health:
        health["recent"] = []
    health["recent"].insert(0, entry)
    health["recent"] = health["recent"][:50]

    health["last_updated"] = datetime.now().isoformat()

    with open(HEALTH_FILE, "w", encoding="utf-8") as f:
        json.dump(health, f, ensure_ascii=False, indent=2)


def read_today_log() -> List[str]:
    """读取今日日志内容"""
    path = daily_log_path()
    if not os.path.exists(path):
        return ["📭 今日暂无日志记录"]
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    return [line.strip() for line in lines]


def read_log_by_date(dt_str: str) -> List[str]:
    """读取指定日期的日志"""
    path = os.path.join(LOG_DIR, f"{dt_str}.log")
    if not os.path.exists(path):
        return [f"📭 {dt_str} 无日志记录"]
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    return [line.strip() for line in lines]


def get_health_summary() -> str:
    """获取健康状态摘要"""
    if not os.path.exists(HEALTH_FILE):
        return "📭 暂无健康数据"

    try:
        with open(HEALTH_FILE, "r") as f:
            health = json.load(f)
    except (json.JSONDecodeError, IOError):
        return "⚠️ 健康数据损坏"

    lines = []
    today = date.today().isoformat()
    day_stats = health.get("today", {}).get(today, {})

    lines.append(f"🩺 系统健康看板")
    lines.append(f"📅 {today}")
    lines.append("")

    for category in ["fetch", "report", "push"]:
        stats = day_stats.get(category, {})
        ok_count = stats.get("ok", 0)
        warn_count = stats.get("warn", 0)
        err_count = stats.get("error", 0)
        total = ok_count + warn_count + err_count
        if total == 0:
            continue

        name_map = {"fetch": "📡 数据抓取", "report": "📋 报告生成", "push": "📬 推送服务"}
        emoji = "✅" if err_count == 0 else ("⚠️" if warn_count > 0 else "❌")
        lines.append(f"  {emoji} {name_map.get(category, category)}: {total}次")
        if ok_count > 0:
            lines.append(f"    ✅ 成功 {ok_count}")
        if warn_count > 0:
            lines.append(f"    ⚠️ 警告 {warn_count}")
        if err_count > 0:
            lines.append(f"    ❌ 失败 {err_count}")

    # 最近事件
    recent = health.get("recent", [])
    if recent:
        lines.append("")
        lines.append(f"📋 最近事件 (最多50条)")
        for entry in recent[:10]:
            emoji = {"ok": "✅", "warn": "⚠️", "error": "❌"}.get(entry.get("status", ""), "ℹ️")
            lines.append(f"  {emoji} [{entry.get('time','')}] {entry.get('event','')}")

    return "\n".join(lines)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="运行时日志系统")
    parser.add_argument("--today", action="store_true", help="查看今日日志")
    parser.add_argument("--date", type=str, help="查看指定日期日志 (YYYY-MM-DD)")
    parser.add_argument("--health", action="store_true", help="查看系统健康状态")
    parser.add_argument("--summary", action="store_true", help="打印摘要统计")
    args = parser.parse_args()

    if args.health:
        print(get_health_summary())
        return

    if args.date:
        logs = read_log_by_date(args.date)
        print(f"📋 {args.date} 运行日志")
        print("=" * 50)
        for line in logs:
            print(line)
        return

    # 默认：查看今日
    logs = read_today_log()
    print(f"📋 今日运行日志 ({date.today().isoformat()})")
    print("=" * 50)
    for line in logs:
        print(line)

    print("")
    print(get_health_summary())


if __name__ == "__main__":
    main()
