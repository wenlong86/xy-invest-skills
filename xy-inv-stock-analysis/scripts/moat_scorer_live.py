#!/usr/bin/env python3
"""
moat_scorer_live.py - 护城河评分器 · 真实数据版
- 从 individual_indicators.db.financial_indicators (EAV) 拉数据
- 转扁平宽表喂给 MoatCalculator.calculate_moat_score()
- 直接调底层评分计算，不走 get_latest_financial()

👤 作者: 小马
📅 创建日期: 2026-06-30
🎯 目的: 解决 ISSUE-088 (moat_scorer真实数据链路阻塞)
   - fetch_financial_data.py 已写好（写入EAV表）
   - 本脚本做 EAV → wide 转换，调 MoatCalculator 直接评分

使用:
  python3 moat_scorer_live.py --stock 600519        # 单只A股
  python3 moat_scorer_live.py --top 10              # 标的列表前10只批量评分
"""
import os
import sys
import json
import argparse
import sqlite3

# 让脚本能 import moat_scorer.py 的逻辑
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# 脚本在 scripts/moat_scorer_live.py，所以 SCRIPT_DIR = .../scripts/
# SKILL_DIR = .../xy-inv-stock-analysis/
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, SKILL_DIR)
sys.path.insert(0, SCRIPT_DIR)

# hyphen-aware：避免 `from modules.core.db_helper`
_xy_inv_tools_path = os.path.join(SKILL_DIR, "..", "xy-inv-tools")
sys.path.insert(0, _xy_inv_tools_path)

import moat_scorer

INDIVIDUAL_DB_PATH = os.path.abspath(os.path.join(
    SKILL_DIR, "..", "xy-inv-market-data", "data", "individual_indicators.db"
))

# ISSUE-090 替代方案：JSON 文件做 code→sector 映射，避免动 schema
# 默认映射文件路径，可在命令行用 --industry-map 覆盖
DEFAULT_INDUSTRY_MAP = os.path.abspath(os.path.join(
    SKILL_DIR, "data", "industry_mapping.json"
))

# EAV metric_name → moat_scorer 期望的扁平宽表字段
# 来源：akshare stock_financial_abstract_new_ths 返回字段
# 验证：600519 (茅台) 2026-06-30 拉取到1200条记录
EAV_TO_WIDE = {
    "sale_gross_margin": "gross_margin",           # 毛利率
    "sale_net_interest_ratio": "net_margin",        # 净利率
    "index_weighted_avg_roe": "roe",                # ROE
    "assets_debt_ratio": "debt_ratio",              # 资产负债率
    "equity_ratio": "equity_ratio",                 # 股东权益比率
    "operating_income_total": "revenue",            # 营业总收入（元）
    "parent_holder_net_profit": "parent_net_profit",# 归母净利润（元）
    "basic_eps": "eps",                             # 每股收益
}


def load_wide_for_symbol(symbol: str) -> dict | None:
    """
    从 financial_indicators (EAV) 加载某标的的最新一期数据，转扁平宽表
    返回 moat_scorer 期望的字段格式
    """
    if not os.path.exists(INDIVIDUAL_DB_PATH):
        print(f"❌ DB不存在: {INDIVIDUAL_DB_PATH}")
        print(f"   请先跑: python3 scripts/data/fetch_financial_data.py --stock {symbol}")
        return None

    conn = sqlite3.connect(INDIVIDUAL_DB_PATH)
    conn.row_factory = sqlite3.Row

    # 年报优先（12-31）
    annual = conn.execute("""
        SELECT DISTINCT report_date FROM financial_indicators
        WHERE symbol=? AND report_date LIKE '%-12-31'
        ORDER BY report_date DESC LIMIT 1
    """, (symbol,)).fetchone()

    if annual:
        latest_date = annual["report_date"]
    else:
        any_date = conn.execute("""
            SELECT DISTINCT report_date FROM financial_indicators
            WHERE symbol=? ORDER BY report_date DESC LIMIT 1
        """, (symbol,)).fetchone()
        if not any_date:
            conn.close()
            return None
        latest_date = any_date["report_date"]

    rows = conn.execute("""
        SELECT metric_name, value FROM financial_indicators
        WHERE symbol=? AND report_date=?
    """, (symbol, latest_date)).fetchall()
    conn.close()

    if not rows:
        return None

    # EAV → wide
    wide = {
        "symbol": symbol,
        "report_date": latest_date,
        "stock_name": symbol,
        "source": "db_live",
        "gross_margin": 0.0,
        "net_margin": 0.0,
        "roe": 0.0,
        "roa": 0.0,
        "debt_ratio": 0.0,
        "revenue": 0.0,
        "parent_net_profit": 0.0,
    }
    for row in rows:
        wide_field = EAV_TO_WIDE.get(row["metric_name"])
        if wide_field and row["value"] is not None:
            wide[wide_field] = float(row["value"])

    return wide


def score_one(symbol: str, sector: str) -> dict | None:
    """单只标的评分"""
    wide = load_wide_for_symbol(symbol)
    if wide is None:
        return None

    try:
        calculator = moat_scorer.MoatCalculator(sector=sector)
        scores = calculator.calculate_moat_score(wide, industry=sector)
        level = calculator.get_moat_level(scores["overall"])
        return {
            "symbol": symbol,
            "report_date": wide["report_date"],
            "sector": sector,
            "wide_data": wide,
            "scores": scores,
            "level": level,
        }
    except Exception as e:
        print(f"  ❌ {symbol} 评分异常: {type(e).__name__}: {str(e)[:120]}")
        return None


def main():
    parser = argparse.ArgumentParser(description="护城河评分 · 真实数据版")
    parser.add_argument("--stock", help="单只标的代码")
    parser.add_argument("--top", type=int, help="从 symbol_code_mapping 拉 top N 标的批量评分（按 type 过滤）")
    parser.add_argument("--type", default="stock", help="标的类型过滤（stock=A股个股 / etf / hk_stock / us，默认 stock）")
    parser.add_argument("--sector", default="消费", help="全局行业（消费/医药/科技/金融/周期/公用事业/制造）—— --industry-map 开启时此参数被忽略")
    parser.add_argument("--industry-map", default=DEFAULT_INDUSTRY_MAP,
                        help="ISSUE-090 替代方案：JSON 映射文件路径，每只标的 per-stock 取行业。文件不存在则回退到 --sector 全局值")
    parser.add_argument("--no-industry-map", action="store_true",
                        help="关闭 industry_map 加载（强制使用全局 --sector 参数）")
    args = parser.parse_args()

    # 加载行业映射表（ISSUE-090 替代方案）
    industry_map = {}
    if not args.no_industry_map and args.industry_map and os.path.exists(args.industry_map):
        try:
            with open(args.industry_map, "r", encoding="utf-8") as f:
                industry_map = json.load(f)
            # 过滤掉 _note/_author 等元数据
            industry_map = {k: v for k, v in industry_map.items() if not k.startswith("_")}
            print(f"📂 已加载行业映射: {len(industry_map)} 只标的 (来源: {args.industry_map})")
        except Exception as e:
            print(f"⚠️  行业映射文件读取失败: {e}，回退到 --sector 全局值")
            industry_map = {}

    def get_sector_for(symbol: str) -> tuple:
        """per-stock 取行业，返回 (sector, sw_industry, source)
        source: 'mapping' | 'fallback'
        """
        if symbol in industry_map:
            entry = industry_map[symbol]
            return entry.get("sector", args.sector), entry.get("sw_industry", ""), "mapping"
        return args.sector, "", "fallback"

    if args.stock:
        r = score_one(args.stock, sector=args.sector)
        if not r:
            print(f"❌ {args.stock} 评分失败")
            sys.exit(1)
        print(f"\n{'='*60}")
        print(f"🏰 护城河评分（真实数据）: {r['symbol']} · {r['sector']} · {r['report_date']}")
        print(f"{'='*60}")
        d = r["wide_data"]
        print(f"📊 输入数据：")
        print(f"   毛利率:        {d['gross_margin']:.2f}%")
        print(f"   净利率:        {d['net_margin']:.2f}%")
        print(f"   ROE:           {d['roe']:.2f}%")
        print(f"   资产负债率:    {d['debt_ratio']:.2f}%")
        print(f"   营业总收入:    {d['revenue']/1e8:.2f}亿")
        print(f"   归母净利润:    {d['parent_net_profit']/1e8:.2f}亿")
        print(f"\n🏅 评分结果：")
        s = r["scores"]
        print(f"   综合:          {s['overall']:.1f} / 100  ({r['level']})")
        print(f"   品牌护城河:    {s['brand_moat']:.1f} (权重20%)")
        print(f"   转换成本:      {s['switch_cost']:.1f} (权重25%)")
        print(f"   成本优势:      {s['cost_advantage']:.1f} (权重20%)")
        print(f"   网络效应:      {s['network_effect']:.1f} (权重20%)")
        print(f"   监管壁垒:      {s['regulatory_barrier']:.1f} (权重15%)")

    elif args.top:
        # ISSUE-089 修复：用 symbol_code_mapping 表做中文名↔数字代码桥接
        DB_PATH = os.path.abspath(os.path.join(
            SKILL_DIR, "..", "xy-inv-market-data", "data", "hermes", "investment_brain.db"
        ))
        if not os.path.exists(DB_PATH):
            print(f"❌ 找不到 DB: {DB_PATH}")
            sys.exit(2)
        conn = sqlite3.connect(DB_PATH)
        # 优先按 type=stock 过滤（A股个股），避免 ETF/港股/美股错配财务数据 schema
        target_type = args.type if args.type else "stock"
        rows = conn.execute("""
            SELECT DISTINCT m.name, m.code, m.type
            FROM symbol_code_mapping m
            WHERE m.type = ? AND m.code GLOB '[0-9]*'
            ORDER BY m.code LIMIT ?
        """, (target_type, args.top)).fetchall()
        conn.close()
        # 数字代码作为财务数据查询 key；中文名仅作展示
        symbols = [(r[0], r[1]) for r in rows]
        print(f"\n🚀 批量评分 {len(symbols)} 只标的（类型={target_type}）...")
        results = []
        for name, code in symbols:
            # ISSUE-090 修复：per-stock 行业映射（如有）
            sector_per_stock, sw_industry, src = get_sector_for(code)
            r = score_one(code, sector=sector_per_stock)
            if r:
                # 把显示名换回中文名便于阅读
                r["display_name"] = name
                r["industry_src"] = src  # mapping / fallback
                r["sw_industry"] = sw_industry
                results.append(r)
                tag = "📍" if src == "mapping" else "⚠️"
                print(f"  ✅ {tag} {name}({code}) [{sector_per_stock}]: {r['scores']['overall']:.1f} 分 ({r['level'][:30]})")
            else:
                print(f"  ⚠️  {name}({code}): 跳过（无财务数据，请先跑 fetch_financial_data.py --stock {code}）")
        if results:
            results.sort(key=lambda x: x["scores"]["overall"], reverse=True)
            print(f"\n📋 汇总: {len(results)}/{len(symbols)} 评分成功")
            # 行业映射覆盖率统计
            mapping_count = sum(1 for r in results if r["industry_src"] == "mapping")
            print(f"📂 行业映射覆盖率: {mapping_count}/{len(results)} ({mapping_count*100//max(len(results),1)}%)")
            print(f"\n🏆 TOP5:")
            for r in results[:5]:
                disp = r.get("display_name", r["symbol"])
                print(f"   {disp:12s} ({r['symbol']}) [{r['sector']:>4s}] {r['scores']['overall']:5.1f} 分 - {r['level']}")
        sys.exit(0 if results else 1)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()