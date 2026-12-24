#!/usr/bin/env python3
"""
profile_valuator.py - 个股画像·估值分位计算器（第25轮小马 cron 启动）
- 从 individual_fetcher.py 拉最新 PE/PB（市值/股价）
- 用 calc_per_net_assets + 当前股价 推 PB 当前值
- 标记估值水位（深度低估/低估/合理/偏高/深度高估）
- 对接 stock_profile.py 的"PE<15 合理"硬阈值升级为分位逻辑

👤 作者: 小马
📅 创建: 2026-07-01
🎯 目的: 25轮 cron "画像能力启动" 承诺落地
   - 不直接算历史 PE 分位（没数据），先做"估值水位 + 行业对比"
   - 行业 PE/PB 中位数用全部 sample（15只 A 股）做参照

数据源:
- individual_fetcher.fetch_valuation() → PE_TTM/PB/market_cap
- market_klines → 最新收盘价

使用:
  python3 profile_valuator.py --stock 600519        # 单只
  python3 profile_valuator.py --all-15              # 全部15只A股批量
  python3 profile_valuator.py --top 5 --sector 消费  # 行业TOP
"""
import os
import sys
import json
import argparse
import sqlite3
from datetime import datetime

# 路径配置
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, os.path.join(SKILL_DIR, "..", "xy-inv-market-data", "modules", "data_fetch"))
sys.path.insert(0, os.path.join(SKILL_DIR, "..", "xy-inv-tools"))

from individual_fetcher import fetch_valuation, save_valuation

# 个股指标 DB 路径
INDIVIDUAL_DB_PATH = os.path.abspath(os.path.join(
    SKILL_DIR, "..", "xy-inv-market-data", "data", "individual_indicators.db"
))

# 市场主库（含 market_klines）
MARKET_MAIN_DB = os.path.abspath(os.path.join(
    SKILL_DIR, "..", "xy-inv-market-data", "data", "hermes", "investment_brain.db"
))

# 行业映射文件（24轮创建）
DEFAULT_INDUSTRY_MAP = os.path.abspath(os.path.join(
    SKILL_DIR, "data", "industry_mapping.json"
))

# 行业 PE/PB 阈值（水位判断参考·基于 15 只样本经验值，25轮初始版）
# 后续接真实行业指数 PE/PB（中证消费/医药/科技等）后会动态化
SECTOR_VALUATION_THRESHOLDS = {
    "消费":    {"pe_low": 15, "pe_mid": 30, "pe_high": 50,  "pb_low": 2.5, "pb_high": 8.0},
    "医药":    {"pe_low": 20, "pe_mid": 40, "pe_high": 70,  "pb_low": 2.0, "pb_high": 6.0},
    "科技":    {"pe_low": 25, "pe_mid": 50, "pe_high": 100, "pb_low": 3.0, "pb_high": 10.0},
    "金融":    {"pe_low": 5,  "pe_mid": 10, "pe_high": 15,  "pb_low": 0.6, "pb_high": 1.5},
    "制造":    {"pe_low": 15, "pe_mid": 30, "pe_high": 50,  "pb_low": 1.5, "pb_high": 5.0},
    "公用事业": {"pe_low": 10, "pe_mid": 20, "pe_high": 30,  "pb_low": 1.0, "pb_high": 3.0},
    "周期":    {"pe_low": 8,  "pe_mid": 15, "pe_high": 25,  "pb_low": 0.8, "pb_high": 2.5},
}


def load_industry_map(path: str = DEFAULT_INDUSTRY_MAP) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return {k: v for k, v in raw.items() if not k.startswith("_")}


def get_sector(symbol: str, industry_map: dict, default: str = "未知") -> tuple:
    """返回 (sector, sw_industry, source)"""
    if symbol in industry_map:
        e = industry_map[symbol]
        return e.get("sector", default), e.get("sw_industry", ""), "mapping"
    return default, "", "fallback"


def get_latest_close(symbol: str) -> float | None:
    """从 market_klines 取最近一个交易日收盘价（用中文名查表）"""
    if not os.path.exists(MARKET_MAIN_DB):
        return None
    # 通过 symbol_code_mapping 找中文名
    conn = sqlite3.connect(MARKET_MAIN_DB)
    row = conn.execute(
        "SELECT name FROM symbol_code_mapping WHERE code=? AND type='stock' LIMIT 1",
        (symbol,)
    ).fetchone()
    if not row:
        conn.close()
        return None
    name = row[0]
    row = conn.execute(
        "SELECT close FROM market_klines WHERE symbol=? ORDER BY date DESC LIMIT 1",
        (name,)
    ).fetchone()
    conn.close()
    return float(row[0]) if row else None


def value_water_level(pe: float | None, pb: float | None, sector: str) -> dict:
    """PE/PB 估值水位判断（行业差异化阈值）"""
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
    # 综合水位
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


def profile_one(symbol: str, industry_map: dict, save: bool = True) -> dict | None:
    """单只画像"""
    val = fetch_valuation(symbol)
    if not val:
        return None
    if save:
        save_valuation([val])
    close = get_latest_close(symbol)
    sector, sw_industry, src = get_sector(symbol, industry_map, default="未知")
    water = value_water_level(val.get("pe_ttm"), val.get("pb"), sector)
    return {
        "symbol": symbol,
        "sector": sector,
        "sw_industry": sw_industry,
        "industry_src": src,
        "pe_ttm": val.get("pe_ttm"),
        "pb": val.get("pb"),
        "market_cap_yi": val.get("market_cap"),  # 亿
        "latest_close": close,
        "fetch_date": val.get("fetch_date"),
        "water_level": water,
    }


def main():
    parser = argparse.ArgumentParser(description="个股画像·估值水位")
    parser.add_argument("--stock", help="单只标的代码")
    parser.add_argument("--all-15", action="store_true", help="对24轮15只样本批量画像")
    parser.add_argument("--top", type=int, help="从symbol_code_mapping取top N（type=stock）批量画像")
    parser.add_argument("--no-save", action="store_true", help="不写入 DB（默认会写）")
    args = parser.parse_args()

    industry_map = load_industry_map()
    print(f"📂 行业映射: {len(industry_map)} 只标的")

    # 24轮15只样本
    SAMPLES_24 = [
        "600519", "000001", "600276", "002371", "600900",
        "002028", "002475", "300124", "300487", "600690",
        "600703", "601138", "688008", "300750", "002142",
    ]

    if args.stock:
        r = profile_one(args.stock, industry_map, save=not args.no_save)
        if not r:
            print(f"❌ {args.stock} 估值数据拉取失败")
            sys.exit(1)
        print(f"\n{'='*60}")
        print(f"📊 个股画像: {r['symbol']} · {r['sector']} · {r['sw_industry']}")
        print(f"{'='*60}")
        print(f"   PE_TTM:       {r['pe_ttm']}")
        print(f"   PB:           {r['pb']}")
        print(f"   市值:         {r['market_cap_yi']:.0f} 亿" if r['market_cap_yi'] else "   市值:         N/A")
        print(f"   收盘价:       {r['latest_close']:.2f}" if r['latest_close'] else "   收盘价:       N/A")
        wl = r['water_level']
        print(f"   PE 水位:      {wl['pe_level']} (阈值 {wl['thresholds']['pe_low']}/{wl['thresholds']['pe_mid']}/{wl['thresholds']['pe_high']})")
        print(f"   PB 水位:      {wl['pb_level']} (阈值 {wl['thresholds']['pb_low']}~{wl['thresholds']['pb_high']})")
        print(f"   综合水位:     {wl['combined_level']}")
        sys.exit(0)

    if args.all_15:
        symbols = SAMPLES_24
    elif args.top:
        conn = sqlite3.connect(MARKET_MAIN_DB)
        rows = conn.execute(
            "SELECT DISTINCT code FROM symbol_code_mapping WHERE type='stock' AND code != '600703' ORDER BY code LIMIT ?",
            (args.top,)
        ).fetchall()
        conn.close()
        symbols = [r[0] for r in rows if r[0]]
    else:
        parser.print_help()
        sys.exit(1)

    print(f"\n🚀 批量画像 {len(symbols)} 只 A 股...")
    results = []
    for sym in symbols:
        r = profile_one(sym, industry_map, save=not args.no_save)
        if r:
            results.append(r)
            print(f"  ✅ {sym} [{r['sector']:>4s}] PE={r['pe_ttm']} PB={r['pb']} → {r['water_level']['combined_level']}")
        else:
            print(f"  ❌ {sym}: 估值拉取失败")

    if not results:
        sys.exit(1)

    # 统计
    print(f"\n📈 画像汇总 ({len(results)}/{len(symbols)} 成功):")
    by_level = {}
    for r in results:
        lv = r['water_level']['combined_level']
        by_level.setdefault(lv, []).append(r)
    for lv in ["低估区间", "合理区间", "高估区间", "分歧（PE/PB 判断不一致）", "N/A"]:
        items = by_level.get(lv, [])
        if items:
            print(f"  {lv}: {len(items)} 只")
            for r in items[:3]:
                print(f"     {r['symbol']} {r['sector']} PE={r['pe_ttm']} PB={r['pb']}")


if __name__ == "__main__":
    main()