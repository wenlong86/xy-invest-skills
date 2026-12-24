#!/usr/bin/env python3
"""
valuation_moat_report.py - 估值水位 + 护城河综合报告（第25轮小马 cron 落地）
- 联动 profile_valuator.py + moat_scorer_live.py 两个数据源
- 输出"低估+高护城河"等业务可执行结论
- 用于日报/投资建议的"画像推荐池"

👤 作者: 小马
📅 创建: 2026-07-01
🎯 目的: 25轮 cron "画像能力启动" 后的首个综合报告

输出:
  按综合得分排序 → 推荐/谨慎/规避 三档
  推荐 = 低估值 + 高护城河（S/A + 低估/合理）
  规避 = 高估值 + 低护城河（B + 高估）

使用:
  python3 valuation_moat_report.py
  python3 valuation_moat_report.py --output data/hermes/20260701_valuation_moat.md
"""
import os
import sys
import json
import argparse
import sqlite3
from datetime import datetime
from typing import Optional

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))

# 路径
INDIVIDUAL_DB = os.path.abspath(os.path.join(
    SKILL_DIR, "..", "xy-inv-market-data", "data", "individual_indicators.db"
))
MARKET_DB = os.path.abspath(os.path.join(
    SKILL_DIR, "..", "xy-inv-market-data", "data", "hermes", "investment_brain.db"
))
DEFAULT_INDUSTRY_MAP = os.path.abspath(os.path.join(SKILL_DIR, "data", "industry_mapping.json"))


def load_industry_map(path: str = DEFAULT_INDUSTRY_MAP) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return {k: v for k, v in raw.items() if not k.startswith("_")}


# 复用 profile_valuator 的阈值和水位判断
sys.path.insert(0, SCRIPT_DIR)
from profile_valuator import value_water_level  # noqa


def fetch_valuation_from_db(symbol: str) -> dict | None:
    if not os.path.exists(INDIVIDUAL_DB):
        return None
    conn = sqlite3.connect(INDIVIDUAL_DB)
    row = conn.execute(
        "SELECT pe_ttm, pb, market_cap, date FROM individual_indicators WHERE symbol=? ORDER BY date DESC LIMIT 1",
        (symbol,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    return {"pe_ttm": row[0], "pb": row[1], "market_cap": row[2], "date": row[3]}


# 复用 moat_scorer_live 的评分
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
sys.path.insert(0, SCRIPT_DIR)
from moat_scorer_live import load_wide_for_symbol  # noqa

import moat_scorer  # noqa


def fetch_moat_score(symbol: str, sector: str) -> dict | None:
    wide = load_wide_for_symbol(symbol)
    if not wide:
        return None
    try:
        calc = moat_scorer.MoatCalculator(sector=sector)
        scores = calc.calculate_moat_score(wide, industry=sector)
        level = calc.get_moat_level(scores["overall"])
        return {
            "overall": scores["overall"],
            "level": level,
            "report_date": wide["report_date"],
            "scores": scores,
        }
    except Exception as e:
        print(f"  ❌ {symbol} 评分异常: {e}")
        return None


def list_stock_symbols(limit: int = 50) -> list:
    conn = sqlite3.connect(MARKET_DB)
    rows = conn.execute(
        "SELECT DISTINCT code FROM symbol_code_mapping WHERE type='stock' AND code != '600703' AND code GLOB '[0-9]*' ORDER BY code LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def generate_report(output_path: str | None = None) -> dict:
    imap = load_industry_map()
    symbols = list_stock_symbols(50)
    print(f"📂 行业映射: {len(imap)} 只 / 标的池: {len(symbols)} 只\n")

    rows = []
    for sym in symbols:
        sector, sw, src = imap.get(sym, {}).get("sector", "未知"), imap.get(sym, {}).get("sw_industry", ""), "mapping" if sym in imap else "fallback"
        val = fetch_valuation_from_db(sym)
        moat = fetch_moat_score(sym, sector) if sector != "未知" else None
        if not val or not moat:
            continue
        water = value_water_level(val["pe_ttm"], val["pb"], sector)
        rows.append({
            "symbol": sym,
            "name": imap.get(sym, {}).get("name", sym),
            "sector": sector,
            "sw_industry": sw,
            "pe_ttm": val["pe_ttm"],
            "pb": val["pb"],
            "market_cap_yi": val["market_cap"],
            "moat_overall": moat["overall"],
            "moat_level": moat["level"],
            "water_combined": water["combined_level"],
            "water_pe": water["pe_level"],
            "water_pb": water["pb_level"],
            "report_date": moat["report_date"],
        })

    rows.sort(key=lambda r: r["moat_overall"], reverse=True)

    # 推荐/谨慎/规避 三档
    recommend = [r for r in rows if r["moat_level"].startswith(("S", "A")) and r["water_combined"] in ("低估区间", "合理区间")]
    cautious = [r for r in rows if r["moat_level"].startswith("B") or r["water_combined"] == "高估区间"]
    avoid = [r for r in rows if r["moat_level"].startswith("B") and r["water_combined"] == "高估区间"]

    # 输出 markdown
    md_lines = []
    md_lines.append(f"# 估值水位 × 护城河综合画像报告")
    md_lines.append(f"\n> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    md_lines.append(f"> 数据源: individual_indicators.db + financial_indicators.db（真实 akshare 接口）")
    md_lines.append(f"> 样本: {len(rows)} 只 A 股（覆盖 7 大行业）")
    md_lines.append("")

    md_lines.append(f"## 🏆 推荐池（{len(recommend)} 只）·低估值+高护城河\n")
    md_lines.append("| 标的 | 行业 | PE | PB | 护城河 | 水位 |")
    md_lines.append("|------|------|----|----|--------|------|")
    for r in recommend[:15]:
        md_lines.append(f"| {r['name']} ({r['symbol']}) | {r['sector']} | {r['pe_ttm']} | {r['pb']} | {r['moat_overall']:.1f} ({r['moat_level'][:6]}) | {r['water_combined']} |")
    md_lines.append("")

    md_lines.append(f"## ⚠️ 谨慎池（{len(cautious)} 只）·窄护城河 或 高估值\n")
    md_lines.append("| 标的 | 行业 | PE | PB | 护城河 | 水位 |")
    md_lines.append("|------|------|----|----|--------|------|")
    for r in cautious[:10]:
        md_lines.append(f"| {r['name']} ({r['symbol']}) | {r['sector']} | {r['pe_ttm']} | {r['pb']} | {r['moat_overall']:.1f} ({r['moat_level'][:6]}) | {r['water_combined']} |")
    md_lines.append("")

    md_lines.append(f"## 🚫 规避池（{len(avoid)} 只）·窄护城河 + 高估值\n")
    md_lines.append("| 标的 | 行业 | PE | PB | 护城河 | 水位 |")
    md_lines.append("|------|------|----|----|--------|------|")
    for r in avoid[:10]:
        md_lines.append(f"| {r['name']} ({r['symbol']}) | {r['sector']} | {r['pe_ttm']} | {r['pb']} | {r['moat_overall']:.1f} ({r['moat_level'][:6]}) | {r['water_combined']} |")
    md_lines.append("")

    md_lines.append("## 📊 全样本画像（按护城河排序）\n")
    md_lines.append("| 排名 | 标的 | 行业 | PE | PB | 护城河 | 估值水位 |")
    md_lines.append("|------|------|------|----|----|--------|---------|")
    for i, r in enumerate(rows, 1):
        md_lines.append(f"| {i} | {r['name']} ({r['symbol']}) | {r['sector']} | {r['pe_ttm']} | {r['pb']} | {r['moat_overall']:.1f} ({r['moat_level'][:6]}) | {r['water_combined']} |")
    md_lines.append("")

    # 行业汇总
    from collections import defaultdict
    sec_pe = defaultdict(list)
    sec_pb = defaultdict(list)
    sec_moat = defaultdict(list)
    for r in rows:
        if r["pe_ttm"] and r["pe_ttm"] > 0 and r["pe_ttm"] < 1000:
            sec_pe[r["sector"]].append(r["pe_ttm"])
        if r["pb"] and r["pb"] > 0:
            sec_pb[r["sector"]].append(r["pb"])
        sec_moat[r["sector"]].append(r["moat_overall"])

    import statistics
    md_lines.append("## 📈 行业 PE/PB 中位数 + 平均护城河\n")
    md_lines.append("| 行业 | 样本 | PE 中位 | PB 中位 | 平均护城河 |")
    md_lines.append("|------|------|---------|---------|-----------|")
    for sec in sorted(sec_pe):
        pe_med = statistics.median(sec_pe[sec]) if sec_pe[sec] else 0
        pb_med = statistics.median(sec_pb[sec]) if sec_pb[sec] else 0
        moat_avg = sum(sec_moat[sec]) / len(sec_moat[sec]) if sec_moat[sec] else 0
        md_lines.append(f"| {sec} | {len(sec_pe[sec])} | {pe_med:.2f} | {pb_med:.2f} | {moat_avg:.1f} |")
    md_lines.append("")

    md = "\n".join(md_lines)

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"\n✅ 报告已写入: {output_path}")
        print(f"   样本数: {len(rows)}, 推荐: {len(recommend)}, 谨慎: {len(cautious)}, 规避: {len(avoid)}")

    return {
        "rows": rows,
        "recommend": recommend,
        "cautious": cautious,
        "avoid": avoid,
        "markdown": md,
    }


def main():
    parser = argparse.ArgumentParser(description="估值×护城河综合画像报告")
    parser.add_argument("--output", default="data/hermes/valuation_moat_report.md",
                        help="报告输出路径（默认 data/hermes/valuation_moat_report.md）")
    args = parser.parse_args()

    out_path = args.output
    # 默认 output 路径以 SKILL_DIR 为基准；用户给绝对路径时按绝对路径
    if not os.path.isabs(out_path):
        out_path = os.path.join(SKILL_DIR, out_path)
    generate_report(out_path)


if __name__ == "__main__":
    main()