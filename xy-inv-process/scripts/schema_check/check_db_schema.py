#!/usr/bin/env python3
"""
数据库Schema巡检脚本（PROJ-012 #10 数据库 schema 规范）

检查范围：
- 真库（DB_PATH = xy-inv-market-data/data/hermes/investment_brain.db）
- 全系统所有 .db 文件（含历史实例/空壳）
- 检查表结构是否与设计文档一致

设计原则：
- "真库"是规范锚点：一切设计文档描述以真库为基准
- 历史实例/空壳文件：列出作为一致性观察项（不视为 ERROR）
- 设计文档不一致项：标记为 PROBLEM，需要修复设计文档或数据

Usage:
    python3 scripts/schema_check/check_db_schema.py
    python3 scripts/schema_check/check_db_schema.py --no-save  # 只打印不存盘
"""

import os
import sys
import json
import glob
import sqlite3
from datetime import datetime

# 路径计算：本文件在 skills/xy-inv-process/scripts/schema_check/check_db_schema.py
# 向上 5 层到仓库根
_THIS = os.path.abspath(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(_THIS)))))

# 导入统一路径配置（single source of truth）
sys.path.insert(0, os.path.join(REPO_ROOT, "skills", "xy-inv-tools", "modules", "core"))
from path_config import DB_PATH, LEGACY_REDUCED_DB, DEPRECATED_EMPTY_PATHS  # noqa: E402

CHECK_RECORDS_DIR = os.path.join(
    REPO_ROOT, "data", "openclaw", "specs", "check_records"
)

# === 设计文档期望的 schema（来源：数据模型/数据库设计.md）===
# 这些表必须在"真库"中存在
EXPECTED_TABLES_IN_TRUE_DB = {
    "market_klines": [
        "id", "date", "code", "name", "open", "high", "low", "close",
        "volume", "amount", "change", "change_rate", "created_at"
    ],
    "shadow_positions": [
        "code", "name", "quantity", "avg_cost", "current_price",
        "market_value", "profit", "profit_rate", "update_time"
    ],
    "shadow_transactions": [
        "id", "code", "name", "direction", "quantity", "price",
        "amount", "time", "fee", "tax"
    ],
    "macro_indicators": [
        "date", "indicator", "value", "unit", "source", "update_time"
    ],
    "market_sentiment": [
        "date", "indicator", "value", "level", "source", "update_time"
    ],
    "symbol_code_mapping": [
        "code", "name", "market", "exchange", "type", "category"
    ],
}

# 设计文档提到的旧 schema（仅作差异检查，不视为违规）
LEGACY_SCHEMA_NOTES = {
    "positions": "数据模型/数据库设计.md §4.1 描述的旧持仓表，实际已重命名为 shadow_positions",
    "transactions": "数据模型/数据库设计.md §4.2 描述的旧交易表，实际已重命名为 shadow_transactions",
    "snapshots": "数据模型/数据库设计.md §4.3 描述的持仓快照表，实际由 portfolio_history.db 提供",
}


def get_db_tables(db_path: str) -> dict:
    """获取 db 中所有表与列定义"""
    if not os.path.exists(db_path):
        return {}
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        out = {}
        for t in tables:
            cur.execute(f"PRAGMA table_info([{t}])")
            cols = [c[1] for c in cur.fetchall()]
            cur.execute(f"SELECT count(*) FROM [{t}]")
            row_count = cur.fetchone()[0]
            out[t] = {"columns": cols, "row_count": row_count}
        conn.close()
        return out
    except Exception as e:
        return {"_error": str(e)}


def discover_all_dbs() -> list:
    """扫描全系统所有 .db 文件"""
    patterns = [
        os.path.join(REPO_ROOT, "skills", "*", "data", "**", "*.db"),
        os.path.join(REPO_ROOT, "data", "**", "*.db"),
    ]
    files = set()
    for pat in patterns:
        files.update(glob.glob(pat, recursive=True))
    return sorted(files)


def classify_db(db_path: str) -> str:
    """分类 db：TRUE_DB / LEGACY_REDUCED / EMPTY_SHELL / DUPLICATE_INSTANCE / BACKUP / UNKNOWN"""
    if not os.path.exists(db_path):
        return "MISSING"
    norm = os.path.normpath(db_path)
    if os.path.normpath(DB_PATH) == norm:
        return "TRUE_DB"
    if os.path.normpath(LEGACY_REDUCED_DB) == norm:
        return "LEGACY_REDUCED"
    if any(os.path.normpath(p) == norm for p in DEPRECATED_EMPTY_PATHS):
        return "EMPTY_SHELL"
    if "/backups/" in norm:
        return "BACKUP"
    if os.path.getsize(db_path) == 0:
        return "EMPTY_SHELL"
    return "DUPLICATE_INSTANCE"


def check_true_db() -> dict:
    """核心检查：真库表结构是否与设计文档一致"""
    result = {
        "db_path": DB_PATH,
        "exists": os.path.exists(DB_PATH),
        "size_bytes": os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0,
        "expected_tables": {},
        "actual_tables": {},
        "missing_tables": [],
        "extra_tables": [],
        "column_mismatches": [],
        "issues": [],
        "status": "PASS",
    }
    if not os.path.exists(DB_PATH):
        result["status"] = "FAIL"
        result["issues"].append(f"真库不存在: {DB_PATH}")
        return result

    actual = get_db_tables(DB_PATH)
    result["actual_tables"] = {t: v["row_count"] for t, v in actual.items() if t != "sqlite_sequence"}

    actual_table_names = set(actual.keys()) - {"sqlite_sequence"}
    expected_table_names = set(EXPECTED_TABLES_IN_TRUE_DB.keys())

    # 缺少的表
    for t in expected_table_names - actual_table_names:
        result["missing_tables"].append(t)
        result["issues"].append(f"设计文档要求表 [{t}] 不存在")
        result["status"] = "FAIL"

    # 多余的表（仅 WARNING）
    for t in actual_table_names - expected_table_names:
        result["extra_tables"].append(t)
        if t not in LEGACY_SCHEMA_NOTES:
            result["issues"].append(f"真库存在额外表 [{t}]，设计文档未覆盖（需要补充设计）")

    # 列检查
    # 判断原则：
    # - 业务关键列（positions/transactions 的核心字段）缺失 → FAIL（业务无法跑）
    # - 仅多出审计/辅助列 → WARNING（演进合理）
    # - 字段命名微变（code↔symbol、update_time↔updated_at）→ WARNING（设计文档需同步）
    critical_columns = {
        "shadow_positions": {"symbol", "quantity", "avg_cost"},
        "shadow_transactions": {"symbol", "quantity", "price"},
        "market_klines": {"symbol", "open", "high", "low", "close", "volume"},
        "macro_indicators": {"date", "indicator", "value"},
        "market_sentiment": {"date", "indicator", "value"},
        "symbol_code_mapping": {"symbol"},
    }
    for t in expected_table_names & actual_table_names:
        expected_cols = set(EXPECTED_TABLES_IN_TRUE_DB[t])
        actual_cols = set(actual[t]["columns"])
        missing = expected_cols - actual_cols
        extra = actual_cols - expected_cols
        if missing or extra:
            mismatch = {"table": t, "missing_columns": sorted(missing), "extra_columns": sorted(extra)}
            result["column_mismatches"].append(mismatch)
            # 仅当核心业务列缺失才标 FAIL（业务真的跑不了）
            critical_missing = missing & critical_columns.get(t, set())
            if critical_missing:
                result["status"] = "FAIL"
                result["issues"].append(f"表 [{t}] 缺少核心业务列: {sorted(critical_missing)}")
            elif missing:
                result["issues"].append(
                    f"表 [{t}] 设计文档期望的列 {sorted(missing)} 在真库中缺失/改名（设计文档需同步）"
                )

    return result


def check_all_instances() -> list:
    """全系统 db 实例清单（一致性观察项）"""
    all_dbs = discover_all_dbs()
    inventory = []
    for db in all_dbs:
        size = os.path.getsize(db)
        cls = classify_db(db)
        item = {
            "path": os.path.relpath(db, REPO_ROOT),
            "size_bytes": size,
            "classification": cls,
            "tables": [],
            "notes": "",
        }
        if cls == "EMPTY_SHELL":
            item["notes"] = "0 字节空壳，链断或残留，不要写入数据"
        elif cls == "TRUE_DB":
            item["notes"] = "规范锚点（DB_PATH）"
        elif cls == "LEGACY_REDUCED":
            item["notes"] = "精简版（仅 market_klines 单表），业务写入请用 TRUE_DB"
        elif cls == "DUPLICATE_INSTANCE":
            item["notes"] = "重复实例，可能导致写入不一致"
        elif cls == "BACKUP":
            item["notes"] = "备份文件"
        elif cls == "MISSING":
            item["notes"] = "文件不存在"

        if size > 0 and cls not in ("EMPTY_SHELL", "MISSING"):
            info = get_db_tables(db)
            item["tables"] = sorted([
                f"{t}({info[t]['row_count']}行)" for t in info if t != "sqlite_sequence" and t != "_error"
            ])
            if "_error" in info:
                item["notes"] += f" | 读取错误: {info['_error']}"

        inventory.append(item)
    return inventory


def build_report() -> dict:
    """生成完整巡检报告"""
    true_db_check = check_true_db()
    inventory = check_all_instances()

    # 一致性问题统计
    consistency_warnings = []
    for item in inventory:
        if item["classification"] == "DUPLICATE_INSTANCE":
            consistency_warnings.append(f"重复实例: {item['path']}（{item['size_bytes']} bytes）")
        if item["classification"] == "EMPTY_SHELL":
            consistency_warnings.append(f"空壳: {item['path']}")

    # 与设计文档的差异（额外的表需要在文档里说明）
    design_doc_notes = []
    for t, note in LEGACY_SCHEMA_NOTES.items():
        if t not in true_db_check.get("extra_tables", []):
            continue
        design_doc_notes.append({"table": t, "note": note})

    # 汇总
    status = "PASS"
    if true_db_check["status"] == "FAIL":
        status = "FAIL"
    elif consistency_warnings:
        status = "WARN"

    summary = {
        "check_time": datetime.now().isoformat(timespec="seconds"),
        "checker": "🐴 小马",
        "spec_id": 10,
        "spec_name": "数据库 schema 规范",
        "check_scope": "全系统 .db 实例清单 + 真库表结构与设计文档一致性",
        "design_doc": "skills/xy-inv-process/data/docs/design/数据模型/数据库设计.md",
        "true_db_path": DB_PATH,
        "status": status,
        "true_db_check": true_db_check,
        "design_doc_notes": design_doc_notes,
        "consistency_warnings_count": len(consistency_warnings),
        "consistency_warnings": consistency_warnings,
        "all_db_inventory": inventory,
        "checked_db_count": len(inventory),
        "violations_found": len(true_db_check["issues"]) + len(consistency_warnings),
        "next_action": _suggest_next_action(true_db_check, consistency_warnings),
    }
    return summary


def _suggest_next_action(true_check: dict, warnings: list) -> str:
    if true_check["status"] == "FAIL":
        issues = "; ".join(true_check["issues"][:3])
        return f"真库有结构性问题需修复: {issues}"
    if warnings:
        return f"全系统存在 {len(warnings)} 个重复实例/空壳，需清理或迁移到 DB_PATH 唯一源"
    return "PASS：真库结构与设计文档一致，无重复实例"


def print_report(report: dict) -> None:
    print("\n" + "=" * 60)
    print(f"PROJ-012 #10 数据库 schema 规范巡检")
    print("=" * 60)
    print(f"检查时间: {report['check_time']}")
    print(f"检查者  : {report['checker']}")
    print(f"设计文档: {report['design_doc']}")
    print(f"真库路径: {report['true_db_path']}")
    print(f"扫描库数: {report['checked_db_count']}")
    print(f"违规数  : {report['violations_found']}")
    print(f"状态    : {'✅ PASS' if report['status'] == 'PASS' else ('⚠️ WARN' if report['status'] == 'WARN' else '❌ FAIL')}")
    print(f"下一步  : {report['next_action']}")

    tc = report["true_db_check"]
    print("\n--- 真库表结构检查 ---")
    print(f"  存在: {tc['exists']}, 大小: {tc['size_bytes']} bytes")
    print(f"  实际表 ({len(tc['actual_tables'])}): {list(tc['actual_tables'].keys())}")
    print(f"  缺失表: {tc['missing_tables']}")
    print(f"  多余表: {tc['extra_tables']}")
    if tc["column_mismatches"]:
        for m in tc["column_mismatches"]:
            print(f"  列不一致 [{m['table']}]: 缺{m['missing_columns']}, 多{m['extra_columns']}")
    if tc["issues"]:
        for i in tc["issues"]:
            print(f"  ⚠️ {i}")

    print("\n--- 全系统 db 实例清单 ---")
    cls_count = {}
    for item in report["all_db_inventory"]:
        cls = item["classification"]
        cls_count[cls] = cls_count.get(cls, 0) + 1
    for cls, n in sorted(cls_count.items()):
        print(f"  {cls}: {n} 个")

    # 重点展示问题实例
    problem_items = [i for i in report["all_db_inventory"]
                     if i["classification"] in ("DUPLICATE_INSTANCE", "EMPTY_SHELL")]
    if problem_items:
        print("\n--- 问题实例 ---")
        for i in problem_items:
            print(f"  [{i['classification']}] {i['path']} ({i['size_bytes']} bytes)")
            if i["tables"]:
                print(f"    表: {', '.join(i['tables'][:5])}")
            if i["notes"]:
                print(f"    说明: {i['notes']}")


def save_report(report: dict) -> str:
    os.makedirs(CHECK_RECORDS_DIR, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    filepath = os.path.join(CHECK_RECORDS_DIR, f"{date_str}-10-db_schema.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return filepath


def main():
    no_save = "--no-save" in sys.argv
    report = build_report()
    print_report(report)
    if not no_save:
        path = save_report(report)
        print(f"\n检查记录已保存到: {path}")
    sys.exit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()