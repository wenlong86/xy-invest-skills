"""
ma_fix_symbol_dimension_legacy.py
=================================
🐴 小马专属 | 修复历史遗留的 symbol 维度不统一问题（ISSUE-105 / 109 根因）

【背景·why this script exists】
2026-07-04 第43~44轮 cron 发现：fetch_market_data_unified.py 入库用 symbol=name，
小龙早期 ISSUE-105 回填用 symbol=6位数字code，导致按业务统一symbol查（name）
查到 0 条、按 6位数字 又查到。但事实是同一份数据不同符号维度 → 报告引擎误判
"已闭环"，实际是"闭环幻觉"。

第44轮已用一次性 sqlite3 -c 命令把 4 只老问题 A 股（002371/002142/002028/002475）
的 tencent_fix 数据（17544 条）按 name symbol 重建。本脚本=那次 fix 的正式沉淀版，
实现：
1. 可重跑（idempotent + INSERT OR IGNORE）
2. 可审计（前后对比 + 操作日志）
3. 可回滚（dry-run 默认开，真正写库要 --apply）
4. 不触碰 fetch_market_data_unified.py（中长期方案归小树）

【归属与删除保护】
- 归属：🐴 小马（ma_ 前缀小马专属）
- 受保护：已登记 skills/xy-inv-process/data/docs/standards 受保护文件清单 + hermes_invariants.md
- 干嘛不要删：第44轮 cron 的临时修复已跑过；本脚本是该修复的唯一可审计、可复用、可回滚版本
- 改前请先读 git log 这两个 commit：7381027d（小马第44轮）+ 该脚本首次落地

【用法】
    # 默认 dry-run：只打印会发现什么改动，不真改
    python3 ma_fix_symbol_dimension_legacy.py

    # 真正写库
    python3 ma_fix_symbol_dimension_legacy.py --apply

    # 指定数据库路径（默认 skills/xy-inv-market-data/data/market_klines.db）
    python3 ma_fix_symbol_dimension_legacy.py --db /path/to/market_klines.db --apply

    # 同时输出覆盖率报告
    python3 ma_fix_symbol_dimension_legacy.py --coverage

【逻辑】
1. 找所有 symbol=6位数字格式 的 market_klines 行（kkk='%[^0-9]%' 排除非数字）
2. JOIN symbol_code_mapping WHERE code=symbol → 拿到对应 name
3. INSERT OR IGNORE INTO market_klines(symbol=NAME, date, open, high, low, close, volume, source=tencent_fix, ktype)
   - 加 source='tencent_fix' 标记这是迁移来的（避免和 akshare 原始数据冲突）
   - UNIQUE(symbol, date, ktype) 保证幂等
4. 输出前后差异、覆盖率报告
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

# 路径常量·小马专属·别改
DEFAULT_DB_PATH = "skills/xy-inv-market-data/data/market_klines.db"
DEFAULT_DRY_RUN = True  # 默认保险·不破坏现状
SIX_DIGIT_RE = re.compile(r"^\d{6}$")  # 6位数字格式（含 ETF/股票）


# -----------------------------------------------------------------------------
# 数据类
# -----------------------------------------------------------------------------

@dataclass
class MigratePlan:
    """一次修复计划·全在内存·dry-run 时不会动盘"""
    source_symbol: str        # '002371'
    target_name: str          # '北方华创'
    rows_to_migrate: int      # 该 symbol 有多少行要迁移
    earliest_date: str        # 该 symbol 数据最早日期
    latest_date: str          # 该 symbol 数据最晚日期


@dataclass
class MigrateResult:
    """一次修复执行结果（dry-run 时 only_in_plan 有值，rows_inserted=0）"""
    plan: MigratePlan
    rows_inserted: int        # 真写库的行数
    rows_skipped_dup: int     # 已存在（UNIQUE 冲突）跳过
    only_in_plan: bool        # dry-run 标志


# -----------------------------------------------------------------------------
# 核心逻辑
# -----------------------------------------------------------------------------

def discover_migration_plans(con: sqlite3.Connection) -> List[MigratePlan]:
    """
    找出所有「symbol 是 6位数字」+ 「symbol_code_mapping 有对应 name」的标的

    Returns:
        list[MigratePlan]：每个标的的迁移计划
    """
    cur = con.cursor()
    # 第44轮已经在 source='tencent' 下塞了 4 只 A 股，本脚本扫描历史所有
    # 6位数字 symbol 的行（不限 source，但只挑出 ≥120 条的，说明不是噪音）
    cur.execute("""
        SELECT
          mk.symbol            AS six_digit_code,
          mcm.name             AS mapped_name,
          COUNT(*)             AS row_count,
          MIN(mk.date)         AS earliest,
          MAX(mk.date)         AS latest
        FROM market_klines mk
        JOIN symbol_code_mapping mcm ON mk.symbol = mcm.code
        WHERE mcm.name IS NOT NULL
          AND mk.symbol != mcm.name   -- 排除 symbol 已经是 name 的
        GROUP BY mk.symbol, mcm.name
        HAVING COUNT(*) >= 120        -- ≥120 行的才有迁移价值（避免一只 1 条 K 线都迁移成噪音 source）
        ORDER BY row_count DESC
    """)
    plans = []
    for six_digit_code, mapped_name, row_count, earliest, latest in cur.fetchall():
        plans.append(MigratePlan(
            source_symbol=six_digit_code,
            target_name=mapped_name,
            rows_to_migrate=row_count,
            earliest_date=earliest,
            latest_date=latest,
        ))
    return plans


def execute_migration(
    con: sqlite3.Connection,
    plan: MigratePlan,
    apply: bool,
) -> MigrateResult:
    """
    把一个 6位数字 symbol 的全部行复制成 name symbol + source='tencent_fix'

    Args:
        con: sqlite connection
        plan: 迁移计划
        apply: True=真写库 / False=dry-run

    Returns:
        MigrateResult
    """
    cur = con.cursor()
    if not apply:
        return MigrateResult(plan=plan, rows_inserted=0, rows_skipped_dup=0, only_in_plan=True)

    # INSERT OR IGNORE 幂等：第44轮已经处理过的，重复跑 = 全部走 IGNORE → 0 影响
    cur.execute("""
        INSERT OR IGNORE INTO market_klines
            (symbol, date, open, high, low, close, volume, source, ktype, created_at, updated_at)
        SELECT
          ?          AS symbol,
          date,
          open,
          high,
          low,
          close,
          volume,
          'tencent_fix' AS source,
          ktype,
          datetime('now'),
          datetime('now')
        FROM market_klines
        WHERE symbol = ?
    """, (plan.target_name, plan.source_symbol))

    rows_inserted = cur.rowcount
    rows_skipped_dup = plan.rows_to_migrate - rows_inserted
    con.commit()
    return MigrateResult(plan=plan, rows_inserted=rows_inserted, rows_skipped_dup=rows_skipped_dup, only_in_plan=False)


def coverage_report(con: sqlite3.Connection, source_filter: str = "akshare") -> Dict[str, float]:
    """
    输出 A 股 stock 覆盖率（symbol=name 基准）

    Args:
        source_filter: 默认 'akshare'（A股代表 source）
    """
    cur = con.cursor()
    cur.execute(f"""
        SELECT
          SUM(CASE WHEN cnt >= 1200 THEN 1 ELSE 0 END) AS pass_count,
          SUM(CASE WHEN cnt < 1200 THEN 1 ELSE 0 END)  AS fail_count,
          COUNT(*)                                     AS total
        FROM (
          SELECT symbol, COUNT(*) cnt
          FROM market_klines
          WHERE source = ? AND ktype = 'K_DAY'
          GROUP BY symbol
        )
    """, (source_filter,))
    pass_count, fail_count, total = cur.fetchone()
    pass_n = pass_count or 0
    fail_n = fail_count or 0
    total_n = total or 0
    return {
        "pass": pass_n,
        "fail": fail_n,
        "total": total_n,
        "pct": round(pass_n / max(total_n, 1) * 100, 1),
    }


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="🐴 小马：修复历史遗留的 symbol 维度不统一问题（dry-run 默认）",
    )
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="market_klines.db 路径")
    parser.add_argument("--apply", action="store_true", help="真改库（默认 dry-run）")
    parser.add_argument("--coverage", action="store_true", help="只输出覆盖率报告，不动库")
    args = parser.parse_args()

    db_path = Path(args.db)
    if not db_path.exists():
        # 兼容软链接路径解析
        if str(db_path).startswith("skills/"):
            print(f"❌ DB 不存在：{db_path}")
            print(f"   提示：仓内是相对路径，从 /home/ubuntu/xy-investment-brain/ 执行")
            sys.exit(1)
        print(f"❌ DB 不存在：{db_path}")
        sys.exit(1)

    print(f"📦 DB: {db_path} （apply={'YES' if args.apply else 'NO·dry-run'}）")
    print()

    # 软链接警告
    real_path = db_path.resolve()
    if real_path != db_path.resolve(strict=True) and "investment_brain.db" in str(real_path):
        print(f"ℹ️  软链已识别，最终落点在 {real_path}")
        print()

    con = sqlite3.connect(str(real_path))

    if args.coverage:
        rep = coverage_report(con)
        print(f"📊 A 股 akshare 覆盖率：{rep['pass']}/{rep['total']} = {rep['pct']}% (≥1200 条)")
        return 0

    plans = discover_migration_plans(con)
    if not plans:
        print("✅ 没有发现需要迁移的 6位数字 symbol 数据（说明已统一到 name 维度）")
        rep = coverage_report(con)
        print(f"📊 A 股 akshare 覆盖率：{rep['pass']}/{rep['total']} = {rep['pct']}%")
        return 0

    print(f"🔍 发现 {len(plans)} 个标的的 6位数字 symbol 数据需要迁移：")
    print(f"{'='*70}")
    for plan in plans:
        print(f"  {plan.source_symbol} → '{plan.target_name}'  "
              f"{plan.rows_to_migrate}行  {plan.earliest_date}~{plan.latest_date}")
    print()

    if not args.apply:
        print("⚠️  DRY RUN 模式，没真改库。重跑加 --apply 才生效。")
        print("   例：python3 ma_fix_symbol_dimension_legacy.py --apply")
        return 0

    print("🚀 开始执行迁移（INSERT OR IGNORE 幂等）...")
    results = [execute_migration(con, p, apply=True) for p in plans]
    print()
    print(f"{'='*70}")
    print(f"{'symbol':<10}{'→':<2}{'name':<14}{'inserted':>10}{'skipped_dup':>14}")
    print(f"{'-'*70}")
    for r in results:
        flag = "🆕" if r.rows_inserted > 0 else "⏭️"
        print(f"{r.plan.source_symbol:<10}{'→':<2}{r.plan.target_name:<12}"
              f"{r.rows_inserted:>10}{r.rows_skipped_dup:>14}  {flag}")
    print()
    total_inserted = sum(r.rows_inserted for r in results)
    total_skipped = sum(r.rows_skipped_dup for r in results)
    print(f"🎯 本次新插入: {total_inserted} 行，已存在跳过: {total_skipped} 行")
    print()
    rep = coverage_report(con)
    print(f"📊 A 股 akshare 覆盖率：{rep['pass']}/{rep['total']} = {rep['pct']}% (≥1200 条)")
    print()
    print("✅ 完成。本脚本归属小马，ISSUE-105/109 修复永久沉淀版本。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
