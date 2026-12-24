#!/usr/bin/env python3
"""
composite_scorer.py - 护城河 × 估值 综合评分器（第31轮 小马 hermes cron 落地）

目的：解决 growth report 第六节"画像能力综合评分落地"任务
- 跑通"护城河(0.6) × 估值水位(0.4)"二维加权
- 输出"推荐池/谨慎池/规避池"三档（按综合得分）
- 不动 schema，只读 individual_indicators + 现算 moat
- 写报告到 data/composite_report_YYYYMMDD.md

👤 作者: 小马 🐴
📅 创建: 2026-07-02 (第31轮 hermes cron 主动推进)
🎯 任务来源: skills/xy-inv-growth/data/hermes/20260702_growth_report.md 第六节
   - 截止 2026-07-03
   - 解决"跑脚本≠画像能力"问题（连续17天零综合判断）

使用:
  python3 composite_scorer.py --top 31         # 默认 31 只 A 股
  python3 composite_scorer.py --stock 600519    # 单只
  python3 composite_scorer.py --report          # 同时生成 markdown 报告

综合评分公式:
  composite = 0.6 × moat_normalized + 0.4 × valuation_score

  moat_normalized    = moat_overall (0~100)
  valuation_score    = 100 - valuation_penalty (0~100)
  valuation_penalty:
    - 深度低估 / 低估     → 0
    - 合理                → 10
    - 分歧（PE/PB 不一致） → 25
    - 偏高                → 50
    - 深度高估            → 80

三档分类:
  推荐池   composite >= 75  且 moat >= 80  且 valuation_score >= 60
  谨慎池   composite >= 55  且 不属于推荐
  规避池   composite <  55  或 moat <  60  或 深度高估

数据源:
- individual_indicators (xy-inv-market-data/data/) → PE/PB/市值
- financial_indicators (EAV) → 现算 moat（调 MoatCalculator）
- industry_mapping.json → 行业映射（避免 moat 硬编码）
"""
import os
import sys
import json
import argparse
import sqlite3
from datetime import datetime, date

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, SKILL_DIR)
sys.path.insert(0, SCRIPT_DIR)

# 让 moat_scorer 可被直接 import
_xy_inv_tools_path = os.path.join(SKILL_DIR, "..", "xy-inv-tools")
sys.path.insert(0, _xy_inv_tools_path)

# 个股 DB（含估值表 individual_indicators + 财务 EAV 表 financial_indicators）
INDIVIDUAL_DB_PATH = os.path.abspath(os.path.join(
    SKILL_DIR, "..", "xy-inv-market-data", "data", "individual_indicators.db"
))

# 主库（含 symbol_code_mapping 表）
MAIN_DB_PATH = os.path.abspath(os.path.join(
    SKILL_DIR, "..", "xy-inv-market-data", "data", "hermes", "investment_brain.db"
))

# 行业映射（24轮小马建立）
DEFAULT_INDUSTRY_MAP = os.path.abspath(os.path.join(
    SKILL_DIR, "data", "industry_mapping.json"
))

# 报告输出
DEFAULT_REPORT_DIR = os.path.join(SKILL_DIR, "data")

# 行业 PE/PB 阈值（与 profile_valuator 保持一致）
SECTOR_VALUATION_THRESHOLDS = {
    "消费":    {"pe_low": 15, "pe_mid": 30, "pe_high": 50,  "pb_low": 2.5, "pb_high": 8.0},
    "医药":    {"pe_low": 20, "pe_mid": 40, "pe_high": 70,  "pb_low": 2.0, "pb_high": 6.0},
    "科技":    {"pe_low": 25, "pe_mid": 50, "pe_high": 100, "pb_low": 3.0, "pb_high": 10.0},
    "金融":    {"pe_low": 5,  "pe_mid": 10, "pe_high": 15,  "pb_low": 0.6, "pb_high": 1.5},
    "制造":    {"pe_low": 15, "pe_mid": 30, "pe_high": 50,  "pb_low": 1.5, "pb_high": 5.0},
    "公用事业": {"pe_low": 10, "pe_mid": 20, "pe_high": 30,  "pb_low": 1.0, "pb_high": 3.0},
    "周期":    {"pe_low": 8,  "pe_mid": 15, "pe_high": 25,  "pb_low": 0.8, "pb_high": 2.5},
}

# 估值水位 → 罚分（值越小越低估，越好）
VALUATION_PENALTY = {
    "深度低估":         0,
    "低估":             5,
    "低估区间":         5,
    "合理":            10,
    "合理区间":        10,
    "分歧（PE/PB 判断不一致）": 25,
    "偏高":            50,
    "深度高估":        80,
    "高估区间":        70,
    "N/A":             40,
}


def load_industry_map(path: str = DEFAULT_INDUSTRY_MAP) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return {k: v for k, v in raw.items() if not k.startswith("_")}


def get_sector(symbol: str, industry_map: dict, default: str = "未知") -> str:
    if symbol in industry_map:
        return industry_map[symbol].get("sector", default)
    return default


def get_latest_valuation(symbol: str) -> dict | None:
    """从 individual_indicators 表读某 symbol 最新估值"""
    if not os.path.exists(INDIVIDUAL_DB_PATH):
        return None
    conn = sqlite3.connect(INDIVIDUAL_DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM individual_indicators WHERE symbol=? ORDER BY date DESC LIMIT 1",
        (symbol,),
    ).fetchone()
    conn.close()
    if not row:
        return None
    return dict(row)


def value_water_level(pe, pb, sector: str) -> dict:
    """与 profile_valuator 一致"""
    th = SECTOR_VALUATION_THRESHOLDS.get(sector, SECTOR_VALUATION_THRESHOLDS["制造"])
    result = {
        "sector": sector,
        "pe_level": "N/A",
        "pb_level": "N/A",
        "combined_level": "N/A",
        "thresholds": th,
    }
    if pe is not None and pe > 0:
        if pe < th["pe_low"]:
            result["pe_level"] = "深度低估"
        elif pe < th["pe_mid"]:
            result["pe_level"] = "低估"
        elif pe < th["pe_high"]:
            result["pe_level"] = "合理"
        elif pe < th["pe_high"] * 1.5:
            result["pe_level"] = "偏高"
        else:
            result["pe_level"] = "深度高估"
    if pb is not None and pb > 0:
        if pb < th["pb_low"]:
            result["pb_level"] = "深度低估"
        elif pb < th["pb_high"]:
            result["pb_level"] = "合理"
        elif pb < th["pb_high"] * 1.5:
            result["pb_level"] = "偏高"
        else:
            result["pb_level"] = "深度高估"
    levels = [v for v in [result["pe_level"], result["pb_level"]] if v != "N/A"]
    if not levels:
        result["combined_level"] = "N/A"
    elif all(l in ("深度低估", "低估") for l in levels):
        result["combined_level"] = "低估区间"
    elif all(l in ("合理",) for l in levels):
        result["combined_level"] = "合理区间"
    elif all(l in ("偏高", "深度高估") for l in levels):
        result["combined_level"] = "高估区间"
    else:
        result["combined_level"] = "分歧（PE/PB 判断不一致）"
    return result


def compute_moat(symbol: str, sector: str) -> dict | None:
    """
    调用 moat_scorer_live.score_one(symbol, sector)
    返回 {"overall": float, "level": str, "scores": dict}
    """
    try:
        import moat_scorer_live
        r = moat_scorer_live.score_one(symbol, sector=sector)
        if not r:
            return None
        return {
            "overall": r["scores"]["overall"],
            "level": r["level"],
            "sub_scores": {k: v for k, v in r["scores"].items() if k != "overall"},
            "report_date": r.get("report_date"),
        }
    except Exception as e:
        print(f"  ⚠️  moat 计算失败 {symbol}: {e}")
        return None


def composite_score(moat_overall: float | None, valuation_level: str) -> dict:
    """
    综合评分公式:
      composite = 0.6 × moat + 0.4 × (100 - valuation_penalty)

    返回 dict: {composite, moat_score, valuation_score, valuation_level, bucket}
    """
    if moat_overall is None:
        moat_overall = 50.0  # 没数据时给中性分
    penalty = VALUATION_PENALTY.get(valuation_level, 40)
    valuation_score = max(0.0, 100.0 - penalty)
    composite = 0.6 * moat_overall + 0.4 * valuation_score

    # 三档分类
    if moat_overall >= 80 and valuation_score >= 60 and composite >= 75:
        bucket = "推荐池"
    elif valuation_level == "深度高估" or moat_overall < 60 or composite < 55:
        bucket = "规避池"
    else:
        bucket = "谨慎池"

    return {
        "composite": round(composite, 1),
        "moat_score": round(moat_overall, 1),
        "valuation_score": round(valuation_score, 1),
        "valuation_level": valuation_level,
        "bucket": bucket,
    }


def get_display_name(code: str) -> str:
    """从 symbol_code_mapping 查中文名"""
    if not os.path.exists(MAIN_DB_PATH):
        return code
    try:
        conn = sqlite3.connect(MAIN_DB_PATH)
        row = conn.execute(
            "SELECT name FROM symbol_code_mapping WHERE code=? AND type='stock' LIMIT 1",
            (code,),
        ).fetchone()
        conn.close()
        return row[0] if row else code
    except Exception:
        return code


def list_stock_symbols(top: int) -> list[str]:
    """从 symbol_code_mapping 取 top N 个 stock 类型标的"""
    if not os.path.exists(MAIN_DB_PATH):
        return []
    conn = sqlite3.connect(MAIN_DB_PATH)
    rows = conn.execute(
        """SELECT DISTINCT code FROM symbol_code_mapping
           WHERE type='stock' AND code GLOB '[0-9]*' AND code != ''
           ORDER BY code LIMIT ?""",
        (top,),
    ).fetchall()
    conn.close()
    return [r[0] for r in rows if r[0]]


def composite_one(code: str, industry_map: dict) -> dict | None:
    """单只综合画像"""
    val = get_latest_valuation(code)
    if not val:
        return None
    sector = get_sector(code, industry_map, default="未知")
    pe = val.get("pe_ttm")
    pb = val.get("pb")
    water = value_water_level(pe, pb, sector)
    moat = compute_moat(code, sector)
    moat_overall = moat["overall"] if moat else None
    comp = composite_score(moat_overall, water["combined_level"])
    return {
        "code": code,
        "name": get_display_name(code),
        "sector": sector,
        "pe_ttm": pe,
        "pb": pb,
        "market_cap": val.get("market_cap"),
        "water_level": water["combined_level"],
        "moat_overall": moat_overall,
        "moat_level": moat["level"] if moat else "N/A",
        "composite": comp["composite"],
        "moat_score": comp["moat_score"],
        "valuation_score": comp["valuation_score"],
        "bucket": comp["bucket"],
    }


def generate_report(results: list[dict]) -> str:
    """生成 markdown 报告"""
    today = date.today().isoformat()
    lines = []
    lines.append(f"# 综合画像报告 · 护城河 × 估值")
    lines.append("")
    lines.append(f"> 生成时间: {today} (小马第31轮 hermes cron)")
    lines.append(f"> 数据源: individual_indicators.db (PE/PB) + moat_scorer_live (现算护城河)")
    lines.append(f"> 样本: {len(results)} 只 A 股")
    lines.append("")

    # 三档分类
    by_bucket = {"推荐池": [], "谨慎池": [], "规避池": []}
    for r in results:
        by_bucket[r["bucket"]].append(r)

    lines.append(f"## 🏆 推荐池（{len(by_bucket['推荐池'])} 只）· 高护城河 + 合理/低估估值")
    lines.append("")
    if by_bucket["推荐池"]:
        lines.append("| 标的 | 行业 | PE | PB | 护城河 | 估值水位 | 综合分 |")
        lines.append("|------|------|----|----|--------|---------|--------|")
        for r in sorted(by_bucket["推荐池"], key=lambda x: -x["composite"]):
            lines.append(f"| {r['name']} ({r['code']}) | {r['sector']} | {r['pe_ttm']} | {r['pb']} | {r['moat_score']} | {r['water_level']} | **{r['composite']}** |")
    else:
        lines.append("（无）")
    lines.append("")

    lines.append(f"## ⚠️ 谨慎池（{len(by_bucket['谨慎池'])} 只）· 窄护城河 或 高估值 或 分歧")
    lines.append("")
    if by_bucket["谨慎池"]:
        lines.append("| 标的 | 行业 | PE | PB | 护城河 | 估值水位 | 综合分 |")
        lines.append("|------|------|----|----|--------|---------|--------|")
        for r in sorted(by_bucket["谨慎池"], key=lambda x: -x["composite"]):
            lines.append(f"| {r['name']} ({r['code']}) | {r['sector']} | {r['pe_ttm']} | {r['pb']} | {r['moat_score']} | {r['water_level']} | {r['composite']} |")
    else:
        lines.append("（无）")
    lines.append("")

    lines.append(f"## 🚫 规避池（{len(by_bucket['规避池'])} 只）· 窄护城河 + 高估值")
    lines.append("")
    if by_bucket["规避池"]:
        lines.append("| 标的 | 行业 | PE | PB | 护城河 | 估值水位 | 综合分 |")
        lines.append("|------|------|----|----|--------|---------|--------|")
        for r in sorted(by_bucket["规避池"], key=lambda x: x["composite"]):
            lines.append(f"| {r['name']} ({r['code']}) | {r['sector']} | {r['pe_ttm']} | {r['pb']} | {r['moat_score']} | {r['water_level']} | {r['composite']} |")
    else:
        lines.append("（无）")
    lines.append("")

    # 全样本按综合分排序
    lines.append(f"## 📊 全样本按综合分排序")
    lines.append("")
    lines.append("| 排名 | 标的 | 行业 | 护城河 | 估值水位 | 综合分 | 分档 |")
    lines.append("|------|------|------|--------|---------|--------|------|")
    for i, r in enumerate(sorted(results, key=lambda x: -x["composite"]), 1):
        lines.append(f"| {i} | {r['name']} ({r['code']}) | {r['sector']} | {r['moat_score']} | {r['water_level']} | **{r['composite']}** | {r['bucket']} |")
    lines.append("")

    # 行业平均
    by_sector = {}
    for r in results:
        by_sector.setdefault(r["sector"], []).append(r)
    lines.append(f"## 📈 行业平均综合分")
    lines.append("")
    lines.append("| 行业 | 样本 | 平均综合分 | 平均护城河 | 平均估值分 |")
    lines.append("|------|------|----------|----------|----------|")
    for sec, items in sorted(by_sector.items(), key=lambda x: -sum(r["composite"] for r in x[1]) / len(x[1])):
        n = len(items)
        avg_comp = sum(r["composite"] for r in items) / n
        avg_moat = sum(r["moat_score"] for r in items) / n
        avg_val = sum(r["valuation_score"] for r in items) / n
        lines.append(f"| {sec} | {n} | {avg_comp:.1f} | {avg_moat:.1f} | {avg_val:.1f} |")
    lines.append("")
    lines.append(f"*报告由 composite_scorer.py (小马第31轮 hermes cron) 生成*")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="综合评分器·护城河×估值二维加权")
    parser.add_argument("--stock", help="单只标的代码")
    parser.add_argument("--top", type=int, default=31, help="从symbol_code_mapping取top N（默认31）")
    parser.add_argument("--report", action="store_true", help="生成 markdown 报告到 data/composite_report_YYYYMMDD.md")
    parser.add_argument("--no-save", action="store_true", help="不写报告（默认会写）")
    args = parser.parse_args()

    industry_map = load_industry_map()
    print(f"📂 行业映射: {len(industry_map)} 只标的")
    print(f"📊 DB路径: {INDIVIDUAL_DB_PATH}")

    if args.stock:
        r = composite_one(args.stock, industry_map)
        if not r:
            print(f"❌ {args.stock} 估值/护城河数据缺失")
            sys.exit(1)
        print(f"\n{'='*60}")
        print(f"📊 综合画像: {r['name']} ({r['code']}) · {r['sector']}")
        print(f"{'='*60}")
        print(f"   护城河:       {r['moat_score']} ({r['moat_level']})")
        print(f"   估值水位:     {r['water_level']} (估值分={r['valuation_score']})")
        print(f"   综合分:       {r['composite']}")
        print(f"   分档:         {r['bucket']}")
        sys.exit(0)

    symbols = list_stock_symbols(args.top)
    print(f"\n🚀 批量综合评分 {len(symbols)} 只 A 股...")

    results = []
    for sym in symbols:
        r = composite_one(sym, industry_map)
        if r:
            results.append(r)
            icon = {"推荐池": "🏆", "谨慎池": "⚠️", "规避池": "🚫"}.get(r["bucket"], "?")
            print(f"  {icon} {r['name']:8s} ({sym}) [{r['sector']:>4s}] moat={r['moat_score']:5.1f} val={r['valuation_score']:5.1f} → 综合={r['composite']:5.1f} ({r['bucket']})")
        else:
            print(f"  ❌ {sym}: 估值/护城河缺失")

    print(f"\n📋 汇总: {len(results)}/{len(symbols)} 评分成功")
    by_bucket = {"推荐池": 0, "谨慎池": 0, "规避池": 0}
    for r in results:
        by_bucket[r["bucket"]] += 1
    print(f"   推荐池 {by_bucket['推荐池']} / 谨慎池 {by_bucket['谨慎池']} / 规避池 {by_bucket['规避池']}")

    if args.report and not args.no_save:
        os.makedirs(DEFAULT_REPORT_DIR, exist_ok=True)
        report_path = os.path.join(DEFAULT_REPORT_DIR, f"composite_report_{date.today().isoformat()}.md")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(generate_report(results))
        print(f"\n📝 报告已写入: {report_path}")


if __name__ == "__main__":
    main()
