#!/usr/bin/env python3
"""
DCF估值器 - 实时数据版
从DB拉最新收盘价 + 调用dcf_valuator.py的估值逻辑

👤 作者: 小马
📅 创建日期: 2026-06-30
🎯 目的: 解决第20轮cron发现的"demo数据不合理"问题
   - dcf_valuator.py --demo 用的是"假定市价"，5只全"强烈卖出"（不合理）
   - 本脚本从 market_klines 拉真实最新价（86个标的覆盖到 2026-06-29）
   - FCF 暂时用 EPS × 60% 模拟（待 fetch_financial_data.py 上线后换真值）

使用:
  python3 dcf_valuator_live.py [--sector 消费] [--top 10]
  python3 dcf_valuator_live.py --symbol 贵州茅台
"""
import os
import sys
import sqlite3
import argparse
from datetime import datetime

# 让脚本能 import dcf_valuator.py 的逻辑
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import dcf_valuator

DB_PATH = os.path.abspath(os.path.join(
    SCRIPT_DIR, "..", "..", "xy-inv-market-data", "data", "hermes", "investment_brain.db"
))


def fetch_latest_price(symbol: str) -> float | None:
    """从 market_klines 取最近一日收盘价"""
    try:
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute(
            "SELECT close FROM market_klines WHERE symbol=? ORDER BY date DESC LIMIT 1",
            (symbol,)
        ).fetchone()
        conn.close()
        return row[0] if row else None
    except Exception as e:
        print(f"[WARN] fetch_latest_price({symbol}) 失败: {e}")
        return None


def estimate_fcf(symbol: str, sector: str) -> float | None:
    """
    估算 FCF（亿元）。
    临时方案：FCF = EPS × 估算股本 × 0.6（A股平均FCF/EPS比率）
    待 fetch_financial_data.py 上线后替换为真实数据。
    """
    # 没有 financial_indicators 表 → 用保守默认值
    # 行业基准 FCF (亿元) - 来自 SPECIAL_TASK_2_RESEARCH 调研材料
    sector_default = {
        "消费": 200.0, "医药": 100.0, "制造": 150.0,
        "金融": 500.0, "公用事业": 80.0, "科技": 120.0, "周期": 100.0,
    }
    return sector_default.get(sector, 100.0)


def detect_sector(symbol: str) -> str:
    """根据 symbol 名称粗略识别行业（启发式）"""
    if any(k in symbol for k in ["茅台", "五粮液", "伊利", "消费", "食品"]):
        return "消费"
    if any(k in symbol for k in ["药", "医疗", "恒瑞", "迈瑞"]):
        return "医药"
    if any(k in symbol for k in ["银行", "证券", "保险", "平安"]):
        return "金融"
    if any(k in symbol for k in ["电力", "公用", "长江电力", "能源"]):
        return "公用事业"
    if any(k in symbol for k in ["科技", "半导体", "芯片", "腾讯", "宁德"]):
        return "科技"
    if any(k in symbol for k in ["钢铁", "煤炭", "化工", "有色"]):
        return "周期"
    return "制造"  # 默认


def live_valuation(symbol: str, sector: str | None = None) -> dict:
    """对单只标的做DCF估值"""
    if sector is None:
        sector = detect_sector(symbol)

    # 1. 真实市价
    price = fetch_latest_price(symbol)
    if price is None:
        return {"symbol": symbol, "status": "❌ 无市价数据"}

    # 2. 估算 FCF（待真实数据）
    fcf = estimate_fcf(symbol, sector)
    assert fcf is not None

    # 3. 调用 dcf_valuator 估值
    #    增长率用行业基准
    growth_map = {
        "消费": [0.08, 0.06, 0.04], "医药": [0.12, 0.09, 0.06],
        "金融": [0.05, 0.04, 0.03], "公用事业": [0.04, 0.03, 0.02],
        "科技": [0.15, 0.10, 0.07], "周期": [0.06, 0.05, 0.04],
        "制造": [0.08, 0.06, 0.04],
    }
    growth = growth_map.get(sector, [0.06, 0.05, 0.04])

    val = dcf_valuator.DCFValuator(sector=sector)
    result = val.calculate_dcf_valuation(
        initial_fcf=fcf,
        growth_rates=growth,
        debt_ratio=0.3,
        shares_outstanding=10.0,  # 假设 10 亿股（待 financial_indicators 上线后用真值）
        current_price=price,
    )

    return {
        "symbol": symbol,
        "sector": sector,
        "price": price,
        "fcf": fcf,
        "per_share_value": result["per_share_value"],
        "margin_of_safety_pct": result["margin_of_safety"],
        "signal": result["investment_signal"],
        "status": "✅",
    }


def main():
    parser = argparse.ArgumentParser(description="DCF 实时估值（基于真实市价）")
    parser.add_argument("--symbol", help="单只标的（如：贵州茅台）")
    parser.add_argument("--top", type=int, default=10, help="批量模式：取前N只标的")
    parser.add_argument("--sector", help="筛选行业")
    args = parser.parse_args()

    print("=" * 70)
    print(f"📊 DCF 实时估值 · {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📂 数据源: {DB_PATH}")
    print("=" * 70)

    if args.symbol:
        # 单只模式
        r = live_valuation(args.symbol)
        print(f"\n🎯 {r['symbol']} ({r.get('sector', '?')})")
        for k, v in r.items():
            if k not in ["symbol"]:
                print(f"   {k}: {v}")
    else:
        # 批量模式：取最新价存在的标的
        try:
            conn = sqlite3.connect(DB_PATH)
            sym_list = [r[0] for r in conn.execute(
                "SELECT symbol, MAX(date) as d FROM market_klines "
                "WHERE date >= '20260620' GROUP BY symbol "
                "ORDER BY d DESC LIMIT ?",
                (args.top,)
            ).fetchall()]
            conn.close()
        except Exception as e:
            print(f"[ERROR] DB查询失败: {e}")
            return

        print(f"\n📋 批量估值（最新日期前 {args.top} 只）：\n")
        print(f"{'#':<4}{'标的':<20}{'行业':<10}{'市价':>10}{'DCF价值':>10}{'安全边际':>10}  信号")
        print("-" * 70)
        results = []
        for i, sym in enumerate(sym_list, 1):
            r = live_valuation(sym)
            if r.get("status") == "✅":
                results.append(r)
                print(f"{i:<4}{r['symbol']:<20}{r['sector']:<10}"
                      f"{r['price']:>10.2f}{r['per_share_value']:>10.2f}"
                      f"{r['margin_of_safety_pct']:>9.1f}%  {r['signal']}")
            else:
                print(f"{i:<4}{sym:<20}⚠️  {r['status']}")

        # 汇总
        sig_count = {
            "强烈买入": 0, "买入": 0, "持有": 0, "卖出": 0, "强烈卖出": 0, "N/A": 0,
        }
        for r in results:
            sig = r.get("signal", "N/A")
            matched = False
            for k in sig_count:
                if k in sig:
                    sig_count[k] += 1
                    matched = True
                    break
            if not matched:
                sig_count["N/A"] += 1

        print("\n" + "=" * 70)
        print("📈 信号分布:")
        for sig, cnt in sig_count.items():
            if cnt > 0:
                print(f"   {sig}: {cnt} 只")
        print(f"\n✅ 已估值: {len(results)}/{len(sym_list)} 只")
        print("⚠️  FCF 暂用行业基准（待 ISSUE-088 fetch_financial_data.py 上线后替换）")


if __name__ == "__main__":
    main()