#!/usr/bin/env python3
"""
memory_consolidator.py - 记忆整理与提炼（每日凌晨1点）

【设计目标】解决「只写入不整理」的问题
【背景】2026-06-28 向阳指出：现在的记忆数据只写不整，需要配一个定时整理任务
【职责】读 MEMORY.md + chat_records，做 5 件事：
  1. 读（read）    - 读 L1/L2/L3 三层记忆 + 最近 N 天 chat_records
  2. 分类（classify）- 按重要度分 4 类：铁律/规范/教训/临时
  3. 去重（dedup）  - 同主题合并（基于关键词 + 时间窗口）
  4. 提炼（distill）- 长段落提炼成短句，删过期
  5. 写回（write）  - 原地更新 MEMORY.md + 归档过期内容到 _archive/

【修改时间】2026-06-28
【修改人】[xl]小龙

【设计文档】skills/xy-inv-process/data/docs/design/设计_记忆整理任务.md（待补）

用法：
  python3 memory_consolidator.py                # dry-run 默认：只报告，不改文件
  python3 memory_consolidator.py --apply        # 真正整理（写回 + 归档）
  python3 memory_consolidator.py --apply --backup  # 整理前先备份
  python3 memory_consolidator.py --layer L1     # 只整理 L1（项目根 MEMORY.md）
  python3 memory_consolidator.py --layer L2     # 只整理 L2（共享记忆）
  python3 memory_consolidator.py --layer L3     # 只整理 L3（小龙专属）
  python3 memory_consolidator.py --days 14      # 看最近 14 天 chat_records（默认 7）
  python3 memory_consolidator.py --status       # 报告当前状态（行数/分类/重复数）
"""

import argparse
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

# ============================================================
# 路径常量
# ============================================================

# 脚本位置：workspace/skills/xy-investment-brain/skills/xy-inv-memory/scripts/memory_consolidator.py
# ⚠️ 【修改原因】真实路径：workspace/skills/xy-investment-brain/skills/xy-inv-memory/scripts/
#   WORKSPACE_ROOT 不是 REPO_ROOT.parent（xy-investment-brain 不在 workspace/ 直接子层，
#   而是在 workspace/skills/ 下），需要多走一层 .parent.parent
# 【问题现象】第一/二版 WORKSPACE_ROOT 算到 skills/，L1 路径变 skills/MEMORY.md
# 【解决方案】WORKSPACE_ROOT = REPO_ROOT.parent.parent（xy-investment-brain → skills/ → workspace）
# 【修改时间】2026-06-28
# 【修改人】[xl]小龙
SCRIPT_DIR = Path(__file__).resolve().parent  # .../scripts/
SKILL_DIR = SCRIPT_DIR.parent  # .../xy-inv-memory
REPO_ROOT = SKILL_DIR.parent.parent  # .../xy-investment-brain（中间隔了 skills/）
WORKSPACE_ROOT = REPO_ROOT.parent.parent  # .../xy-investment-brain → skills/ → workspace/

# 三层记忆位置
LAYER_PATHS = {
    "L1": WORKSPACE_ROOT / "MEMORY.md",  # ~/.openclaw/workspace/MEMORY.md
    "L2": SKILL_DIR / "data" / "shared" / "MEMORY.md",  # 共享项目记忆
    "L3_openclaw": SKILL_DIR / "data" / "openclaw" / "MEMORY.md",  # 小龙专属
    "L3_hermes": SKILL_DIR / "data" / "hermes" / "MEMORY.md",  # 小马专属（预留）
}

# 归档目录
ARCHIVE_DIR = SKILL_DIR / "data" / "_archive" / "memory_consolidation"

# chat_records 目录
CHAT_RECORDS_DIRS = {
    "L3_openclaw": SKILL_DIR / "data" / "openclaw" / "chat_records",
    "L3_hermes": SKILL_DIR / "data" / "hermes" / "chat_records",
}


# ============================================================
# 分类与去重规则
# ============================================================

# 4 个分类标签（按重要度降序）
CATEGORY_PATTERNS = {
    "铁律": [
        r"^##\s*⚠️\s*重要铁律",
        r"^##\s*⚠️\s*最高原则",
        r"^##\s*⚠️\s*最高纲领",
        r"^##\s*⚠️\s*重要原则",
    ],
    "规范": [
        r"^##\s*⚠️\s*重要规范",
        r"^##\s*⚠️\s*规范",
        r"^##\s*📋\s*规范",
    ],
    "经验/教训": [
        r"^##\s*🦞\s*重要经验",
        r"^##\s*重要经验",
        r"^##\s*经验沉淀",
        r"^##\s*⚠️\s*重要记忆",
    ],
    "临时/状态": [
        r"^##\s*📊\s*当前",
        r"^##\s*待处理",
        r"^##\s*项目状态",
        r"^##\s*今日",
        r"^##\s*本次",
    ],
}

# 过期判定（多少天没更新就视为过期）
EXPIRY_DAYS = {
    "铁律": 365,  # 铁律 1 年内有效
    "规范": 180,  # 规范半年内有效
    "经验/教训": 90,  # 经验 3 个月内有效
    "临时/状态": 7,  # 临时 1 周内有效
}


# ============================================================
# 读（read）
# ============================================================

def read_memory_file(path: Path) -> dict:
    """读一个 MEMORY.md，返回 {sections, raw, modified_time, exists}"""
    result = {
        "path": str(path),
        "exists": path.exists(),
        "raw": "",
        "sections": [],
        "modified_time": None,
        "line_count": 0,
    }
    if not path.exists():
        return result

    result["raw"] = path.read_text(encoding="utf-8")
    result["line_count"] = len(result["raw"].splitlines())
    result["modified_time"] = datetime.fromtimestamp(path.stat().st_mtime)

    # 按 ## 切分（保留 ## 标题行）
    lines = result["raw"].splitlines()
    sections = []
    current = None
    for line in lines:
        if line.startswith("## "):
            if current:
                sections.append(current)
            current = {
                "title": line[3:].strip(),
                "level": "H2",
                "content_lines": [line],
                "category": classify_title(line[3:].strip()),
            }
        elif current is not None:
            current["content_lines"].append(line)
    if current:
        sections.append(current)

    result["sections"] = sections
    return result


def classify_title(title: str) -> str:
    """根据标题判定分类"""
    for category, patterns in CATEGORY_PATTERNS.items():
        for p in patterns:
            if re.search(p, "## " + title):
                return category
    return "未分类"


def read_recent_chat_records(days: int = 7, layer: str = "L3_openclaw") -> list:
    """读最近 N 天的 chat_records"""
    chat_dir = CHAT_RECORDS_DIRS.get(layer)
    if not chat_dir or not chat_dir.exists():
        return []
    cutoff = datetime.now() - timedelta(days=days)
    files = []
    for f in sorted(chat_dir.glob("*.md"), reverse=True):
        try:
            file_date = datetime.strptime(f.stem[:10], "%Y-%m-%d")
            if file_date >= cutoff:
                files.append({
                    "path": str(f),
                    "date": file_date,
                    "content": f.read_text(encoding="utf-8"),
                })
        except ValueError:
            pass
    return files


# ============================================================
# 分类 / 去重 / 提炼
# ============================================================

def analyze_layer(memory: dict, today: datetime) -> dict:
    """分析单层记忆：分类 + 去重 + 过期"""
    if not memory["exists"]:
        return {"stats": {"total_sections": 0, "expired": 0, "duplicates": 0, "by_category": {}}, "actions": []}

    sections = memory["sections"]
    stats = {
        "total_sections": len(sections),
        "expired": 0,
        "duplicates": 0,
        "by_category": {},
    }
    actions = []

    # 分类统计 + 过期判定
    for sec in sections:
        cat = sec["category"]
        stats["by_category"][cat] = stats["by_category"].get(cat, 0) + 1
        # 过期判定（基于 modified_time 和分类）
        age_days = (today - memory["modified_time"]).days
        threshold = EXPIRY_DAYS.get(cat, 180)
        if age_days > threshold:
            stats["expired"] += 1
            actions.append({
                "type": "archive_expired",
                "section_title": sec["title"],
                "category": cat,
                "age_days": age_days,
                "threshold": threshold,
                "preview": "\n".join(sec["content_lines"][:3]),
            })

    # 去重（标题相似度简单判定：去掉标点/空格后比较）
    seen_titles = {}
    for sec in sections:
        norm = re.sub(r"[\s\W_]+", "", sec["title"]).lower()
        if norm in seen_titles:
            stats["duplicates"] += 1
            actions.append({
                "type": "deduplicate",
                "keep_title": seen_titles[norm]["title"],
                "remove_title": sec["title"],
                "preview": "\n".join(sec["content_lines"][:3]),
            })
        else:
            seen_titles[norm] = sec

    return {"stats": stats, "actions": actions}


def generate_report(layers_data: dict, today: datetime) -> str:
    """生成整理报告（人读格式）"""
    lines = []
    lines.append("=" * 70)
    lines.append(f"📋 记忆整理报告  {today.strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 70)
    lines.append("")

    total_sections = 0
    total_expired = 0
    total_duplicates = 0

    for layer_name, data in layers_data.items():
        if not data.get("memory", {}).get("exists"):
            lines.append(f"## {layer_name}: ❌ 文件不存在")
            lines.append(f"   路径: {data.get('memory', {}).get('path', '?')}")
            lines.append("")
            continue

        m = data["memory"]
        analysis = data["analysis"]
        stats = analysis["stats"]

        lines.append(f"## {layer_name}: {Path(m['path']).name}")
        lines.append(f"   路径: {m['path']}")
        lines.append(f"   行数: {m['line_count']}  章节数: {stats['total_sections']}")
        lines.append(f"   最后修改: {m['modified_time'].strftime('%Y-%m-%d %H:%M')}")
        lines.append(f"   分类分布: {stats['by_category']}")
        lines.append(f"   ⚠️ 过期: {stats['expired']}  🔁 重复: {stats['duplicates']}")
        lines.append("")

        total_sections += stats["total_sections"]
        total_expired += stats["expired"]
        total_duplicates += stats["duplicates"]

    lines.append("=" * 70)
    lines.append(f"📊 汇总: {total_sections} 章节 / {total_expired} 过期 / {total_duplicates} 重复")
    lines.append("=" * 70)

    # 行动列表（每个 layer 单独列）
    any_action = False
    for layer_name, data in layers_data.items():
        actions = data.get("analysis", {}).get("actions", [])
        if not actions:
            continue
        any_action = True
        lines.append("")
        lines.append(f"### 🔧 {layer_name} 建议行动 ({len(actions)} 条)")
        for i, a in enumerate(actions, 1):
            if a["type"] == "archive_expired":
                lines.append(f"  {i}. [归档过期] {a['section_title']} "
                             f"(已 {a['age_days']} 天 > 阈值 {a['threshold']})")
            elif a["type"] == "deduplicate":
                lines.append(f"  {i}. [去重] 保留「{a['keep_title']}」, "
                             f"移除「{a['remove_title']}」")
    if not any_action:
        lines.append("")
        lines.append("✨ 无需行动，记忆状态良好")

    return "\n".join(lines)


def apply_actions(layers_data: dict, today: datetime, backup: bool = False) -> dict:
    """执行整理行动：归档过期 + 去重，返回 {layer: changes}"""
    results = {}
    archive_subdir = ARCHIVE_DIR / today.strftime("%Y-%m-%d_%H%M%S")
    archive_subdir.mkdir(parents=True, exist_ok=True)

    for layer_name, data in layers_data.items():
        m = data.get("memory", {})
        if not m.get("exists"):
            continue
        actions = data.get("analysis", {}).get("actions", [])
        if not actions:
            results[layer_name] = {"archived": 0, "deduplicated": 0}
            continue

        # 备份
        if backup:
            backup_path = archive_subdir / f"{layer_name}_backup.md"
            shutil.copy2(m["path"], backup_path)

        # 收集要归档的章节
        to_archive = []
        # 收集要删除的章节（去重）
        to_remove_titles = set()
        for a in actions:
            if a["type"] == "archive_expired":
                to_archive.append(a["section_title"])
            elif a["type"] == "deduplicate":
                to_remove_titles.add(a["remove_title"])

        # 写归档文件
        if to_archive:
            archive_path = archive_subdir / f"{layer_name}_archived.md"
            with open(archive_path, "w", encoding="utf-8") as f:
                f.write(f"# {layer_name} 归档（{today.strftime('%Y-%m-%d')}）\n\n")
                for sec in m["sections"]:
                    if sec["title"] in to_archive:
                        f.write("\n".join(sec["content_lines"]) + "\n\n")

        # 重写 MEMORY.md（去掉过期 + 去重）
        new_sections = []
        for sec in m["sections"]:
            if sec["title"] in to_archive:
                continue
            if sec["title"] in to_remove_titles:
                continue
            new_sections.append(sec)

        new_content = "\n".join(
            "\n".join(sec["content_lines"]) for sec in new_sections
        )
        m["path_obj" if False else "path"]  # 占位
        Path(m["path"]).write_text(new_content, encoding="utf-8")

        results[layer_name] = {
            "archived": len(to_archive),
            "deduplicated": len(to_remove_titles),
            "backup": str(archive_subdir / f"{layer_name}_backup.md") if backup else None,
        }

    return results


# ============================================================
# 主入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="记忆整理与提炼")
    parser.add_argument("--apply", action="store_true", help="真正整理（默认 dry-run）")
    parser.add_argument("--backup", action="store_true", help="整理前先备份")
    parser.add_argument("--layer", choices=["L1", "L2", "L3", "all"], default="all",
                        help="整理哪一层（默认 all）")
    parser.add_argument("--days", type=int, default=7, help="看最近 N 天 chat_records")
    parser.add_argument("--status", action="store_true", help="只报告状态不分析行动")
    args = parser.parse_args()

    today = datetime.now()

    # 选 layer
    if args.layer == "all":
        layers = {
            "L1": LAYER_PATHS["L1"],
            "L2": LAYER_PATHS["L2"],
            "L3_openclaw": LAYER_PATHS["L3_openclaw"],
        }
    elif args.layer == "L3":
        layers = {"L3_openclaw": LAYER_PATHS["L3_openclaw"]}
    else:
        layers = {args.layer: LAYER_PATHS[args.layer]}

    # 读 + 分析
    layers_data = {}
    for layer_name, path in layers.items():
        memory = read_memory_file(path)
        analysis = analyze_layer(memory, today)
        # 也读 chat_records
        chat_layer = layer_name if layer_name in CHAT_RECORDS_DIRS else "L3_openclaw"
        chat = read_recent_chat_records(args.days, chat_layer)
        layers_data[layer_name] = {
            "memory": memory,
            "analysis": analysis,
            "chat_records_count": len(chat),
        }

    # 输出报告
    report = generate_report(layers_data, today)
    print(report)

    if args.status:
        return 0

    # 写日志
    log_path = SKILL_DIR / "logs" / "openclaw" / "memory_consolidation.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"\n[{today.strftime('%Y-%m-%d %H:%M:%S')}] mode={'apply' if args.apply else 'dry-run'}\n")
        f.write(report + "\n")

    # 执行
    if args.apply:
        print()
        print("=" * 70)
        print("🚀 开始执行整理（apply 模式）")
        print("=" * 70)
        results = apply_actions(layers_data, today, backup=args.backup)
        for layer_name, r in results.items():
            print(f"  {layer_name}: 归档 {r['archived']} 章节, 去重 {r['deduplicated']} 章节")
            if r.get("backup"):
                print(f"    备份: {r['backup']}")
        print()
        print("✅ 整理完成")
    else:
        print()
        print("💡 当前是 dry-run 模式。真正执行请加 --apply（推荐加 --backup）")

    return 0


if __name__ == "__main__":
    sys.exit(main())
