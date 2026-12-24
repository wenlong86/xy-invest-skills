#!/usr/bin/env python3
"""
财务数据采集脚本 - CLI入口
- 调 individual_fetcher.fetch_financial() 拉A股/港股多年财报
- 写入 individual_indicators.db.financial_indicators 表（EAV 模式）
- moat_scorer/dcf_valuation 等通过 moat_scorer_live.py / eav_to_wide 适配层读取

👤 作者: 小马
📅 创建日期: 2026-06-30
🎯 目的: 解决 ISSUE-088 (moat_scorer真实数据链路阻塞)
   - 现状: financial_indicators 表存在但0行（脚本从未被调用过）
   - 本脚本暴露 fetch_financial + save_financial 为可执行命令
   - 与 individual_fetcher 的 schema 一致（EAV 模式）

使用:
  python3 fetch_financial_data.py --stock 600519        # 单只A股
  python3 fetch_financial_data.py --stock 00700.HK      # 单只港股
  python3 fetch_financial_data.py --top 30             # 标的列表前30只
  python3 fetch_financial_data.py --batch stocks.txt   # 批量（每行一代码）
"""
import os
import sys
import argparse
from datetime import datetime

# 兼容 hyphen-aware import：直接拼绝对路径
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# SCRIPT_DIR = .../xy-investment-brain/skills/xy-inv-stock-analysis/scripts/data/
# 4 个 .. 回到 xy-investment-brain/
SKILL_PARENT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(SKILL_PARENT, "skills", "xy-inv-market-data", "modules", "data_fetch"))

from individual_fetcher import fetch_financial, save_financial, get_individual_db

INDIVIDUAL_DB_PATH = os.path.join(
    SKILL_PARENT, "skills", "xy-inv-market-data", "data", "individual_indicators.db"
)


def fetch_one(symbol: str) -> int:
    """采集单只标的，返回写入条数"""
    print(f"\n📊 拉取 {symbol} 财务指标...")
    records = fetch_financial(symbol)
    if not records:
        print(f"  ⚠️  {symbol} 无数据")
        return 0
    save_financial(records)
    print(f"  ✅ {symbol}: {len(records)} 条写入 {INDIVIDUAL_DB_PATH}")
    return len(records)


def fetch_batch(symbols: list) -> dict:
    """批量采集"""
    result = {"success": 0, "fail": 0, "records": 0}
    for sym in symbols:
        try:
            n = fetch_one(sym.strip())
            if n > 0:
                result["success"] += 1
                result["records"] += n
            else:
                result["fail"] += 1
        except Exception as e:
            print(f"  ❌ {sym} 异常: {type(e).__name__}: {str(e)[:80]}")
            result["fail"] += 1
    return result


def main():
    parser = argparse.ArgumentParser(description="财务数据采集")
    parser.add_argument("--stock", help="单只标的代码（A股6位 / 港股5位.HK）")
    parser.add_argument("--top", type=int, help="从 symbol_code_mapping 拉 top N 标的批量采集（按 type 过滤）")
    parser.add_argument("--type", default="stock", help="标的类型过滤（stock=A股个股 / etf，默认 stock）")
    parser.add_argument("--batch", help="标的代码列表文件路径（每行一只）")
    args = parser.parse_args()

    if args.stock:
        n = fetch_one(args.stock)
        sys.exit(0 if n > 0 else 1)

    elif args.top:
        # ISSUE-089 修复：用 symbol_code_mapping 表做中文名↔数字代码桥接
        import sqlite3
        DB_PATH = os.path.join(
            SKILL_PARENT, "skills", "xy-inv-market-data", "data", "hermes", "investment_brain.db"
        )
        if not os.path.exists(DB_PATH):
            print(f"❌ 找不到 DB: {DB_PATH}")
            sys.exit(2)
        conn = sqlite3.connect(DB_PATH)
        target_type = args.type if args.type else "stock"
        rows = conn.execute("""
            SELECT DISTINCT m.name, m.code, m.type
            FROM symbol_code_mapping m
            WHERE m.type = ? AND m.code GLOB '[0-9]*' AND length(m.code) = 6
            ORDER BY m.code LIMIT ?
        """, (target_type, args.top)).fetchall()
        conn.close()
        # 用数字代码（6位）采集，display_name 用于日志
        symbols = [(r[0], r[1]) for r in rows]
        print(f"\n🚀 批量采集 {len(symbols)} 只标的（类型={target_type}）...")
        result = {"success": 0, "fail": 0, "records": 0}
        for name, code in symbols:
            try:
                n = fetch_one(code)
                if n > 0:
                    result["success"] += 1
                    result["records"] += n
                else:
                    result["fail"] += 1
            except Exception as e:
                print(f"  ❌ {name}({code}) 异常: {type(e).__name__}: {str(e)[:80]}")
                result["fail"] += 1
        print(f"\n📋 汇总: 成功 {result['success']} / 失败 {result['fail']} / 共写入 {result['records']} 条")
        sys.exit(0 if result["fail"] == 0 else 1)

    elif args.batch:
        if not os.path.exists(args.batch):
            print(f"❌ 文件不存在: {args.batch}")
            sys.exit(2)
        with open(args.batch) as f:
            symbols = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        result = fetch_batch(symbols)
        print(f"\n📋 汇总: 成功 {result['success']} / 失败 {result['fail']} / 共写入 {result['records']} 条")
        sys.exit(0 if result["fail"] == 0 else 1)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()