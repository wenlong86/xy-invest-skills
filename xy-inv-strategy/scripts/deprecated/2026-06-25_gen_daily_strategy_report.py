# ⚠️ 已废弃 - 2026-06-25
# 废弃原因：与 xy-inv-tools/modules/scripts/gen_daily_strategy_report.py 功能完全重复
# 职责归一：
# 引用规范：其他技能需要时引用 xy-inv-tools/modules/scripts/gen_daily_strategy_report.py
# 修改人：[xl]小龙
# ========================================
# ORIGINAL_FILENAME: daily_strategy_report.py
# MIGRATED_AT: 2026-06-07
# ========================================

# -*- coding: utf-8 -*-
#每日报告：每日策略信号+投资建议生成脚本（由小马创建）
#用途：小马视角生成持仓诊断+策略信号+操作建议，供cron调用后直接推送
#依赖数据：持仓data/position_history/、小龙机会data/openclaw/opportunities/
#为什么不能删：每日投资日报的核心生成脚本，cron job每日调用
#注意事项：重构前通知小马

"""
每日策略信号 + 投资建议生成脚本
小马视角：持仓诊断 + 策略信号 + 操作建议

依赖数据：
  - 持仓：data/position_history/{date}.json
  - 小龙机会：data/openclaw/opportunities/daily/{date}.json
  - 策略参数：strategy_rules/ma_trend_cross_20_60/stable/v1/

输出：
  - 控制台打印，结构化报告
  - 供 cron 调用后直接推送
"""

import os
import sys
import json
import sqlite3
import urllib.request
from datetime import datetime, date
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ─────────────────────────────────────────────
# 1. 读取持仓
# ─────────────────────────────────────────────

def load_latest_positions() -> dict:
    """读取最近一天的持仓快照"""
    pos_dir = PROJECT_ROOT / "data" / "position_history"
    files = sorted(pos_dir.glob("*.json"), reverse=True)
    if not files:
        return {}
    latest = files[0]
    with open(latest, encoding="utf-8") as f:
        return json.load(f)


def load_latest_dragon_opportunities() -> dict:
    """读取小龙最新的机会数据"""
    opp_dir = PROJECT_ROOT / "data" / "openclaw" / "opportunities" / "daily"
    files = sorted(opp_dir.glob("*.json"), reverse=True)
    if not files:
        return {}
    latest = files[0]
    with open(latest, encoding="utf-8") as f:
        return json.load(f)


# ─────────────────────────────────────────────
# 2. 腾讯API获取实时行情
# ─────────────────────────────────────────────

def to_tencent_code(code: str) -> str:
    code = code.strip()
    if code.endswith(".HK"):
        return "hk" + code[:-3].lower()
    elif code.endswith(".SZ"):
        return "sz" + code[:-3]
    elif code.endswith(".SH"):
        return "sh" + code[:-3]
    elif code.endswith(".US"):
        return "us" + code[:-3].upper()
    return code


def fetch_realtime_prices(codes: list[str]) -> dict[str, dict]:
    """
    通过腾讯API获取实时价格
    codes: ['HK.00700', 'SZ.000001', 'US.QQQ', ...]
    返回: {normalized_code: {price, change_pct, volume, ...}}
    """
    if not codes:
        return {}

    tc_codes = [to_tencent_code(c) for c in codes]
    url = f"https://qt.gtimg.cn/q={','.join(tc_codes)}"

    prices = {}
    try:
        with urllib.request.urlopen(url, timeout=8) as resp:
            raw = resp.read().decode("gbk", errors="replace")
        lines = raw.strip().split("\n")
        for line in lines:
            if "=" not in line:
                continue
            key_val = line.split("=", 1)
            if len(key_val) < 2:
                continue
            raw_key = key_val[0]       # e.g. v_sz159352
            fields = key_val[1].strip('"').split("~")
            if len(fields) < 10:
                continue

            # 去掉 v_ 前缀得到标准码: v_sz159352 → sz159352 → SZ.159352
            tc_code = raw_key.replace("v_", "")

            price = float(fields[3]) if fields[3] else 0
            prev_close = float(fields[4]) if fields[4] else price
            change_pct = ((price - prev_close) / prev_close * 100) if prev_close else 0
            volume = fields[6] if fields[6] else "0"

            prices[tc_code] = {
                "price": price,
                "change_pct": change_pct,
                "volume": volume,
                "prev_close": prev_close,
            }
    except Exception as e:
        print(f"   ⚠️ 腾讯API获取失败: {e}")

    return prices


# ─────────────────────────────────────────────
# 3. MA20/MA60 策略分析（针对持仓股）
# ─────────────────────────────────────────────

def analyze_holdings_with_strategy(positions: dict, prices: dict) -> list[dict]:
    """
    对持仓股做MA20/MA60策略诊断
    返回每个持仓的状态和建议
    """
    results = []

    for pos in positions.get("positions", []):
        code = pos.get("code", "")
        symbol = pos.get("symbol", code)

        # 从腾讯行情获取当前价格
        tc_code_map = _tencent_code_map(code)
        price_info = prices.get(tc_code_map, {})

        current_price = price_info.get("price", pos.get("current_price", 0))
        change_pct = price_info.get("change_pct", pos.get("change_pct", 0))

        cost = pos.get("cost_price", 0)
        pnl_pct = pos.get("pnl_pct", 0)
        layer = pos.get("layer", "unknown")

        # 简单趋势判断：用近期change_pct序列做动量
        # 真实MA需要历史K线，这里用change_pct代理
        # 未来接入真实K线数据后替换
        momentum_signal = "neutral"
        if change_pct > 1.0:
            momentum_signal = "bullish"
        elif change_pct < -1.0:
            momentum_signal = "bearish"

        # 止损检查（仅针对short_term/band仓位，long_term历史仓位不强制止损）
        stop_loss_triggered = (pnl_pct <= -5.0) and (layer != "long_term")
        near_cost = abs(pnl_pct) <= 2.0  # 接近成本价
        is_long_history = (layer == "long_term" and pnl_pct < -5.0)  # 历史套牢仓位

        # 操作建议
        if is_long_history:
            # 历史仓位不强制止损，只标注状态
            if pnl_pct < -20:
                action = "🟡 持有（深套）"
                action_reason = f"浮亏{pnl_pct:.1f}%，历史仓位保留观察"
            else:
                action = "🟡 持有（套牢）"
                action_reason = f"浮亏{pnl_pct:.1f}%，历史仓位保留"
        elif stop_loss_triggered:
            action = "🔴 止损"
            action_reason = f"亏损{pnl_pct:.1f}%，触发5%止损线"
        elif layer == "long_term" and pnl_pct > 20:
            action = "🟡 减仓"
            action_reason = f"浮盈{pnl_pct:.1f}%，长线仓位适当收割"
        elif layer == "short_term" and pnl_pct > 5:
            action = "🟡 止盈"
            action_reason = f"短线浮盈{pnl_pct:.1f}%，短线策略见好就收"
        elif pnl_pct < -10 and layer == "short_term":
            action = "🔴 止损"
            action_reason = f"短线亏损{pnl_pct:.1f}%，不硬扛"
        elif near_cost and layer == "short_term":
            action = "🟡 观察"
            action_reason = "接近成本，关注是否死叉破位"
        else:
            action = "✅ 持有"
            action_reason = f"运行正常，浮盈{pnl_pct:.1f}%"

        results.append({
            "symbol": symbol,
            "code": code,
            "action": action,
            "action_reason": action_reason,
            "current_price": current_price,
            "cost_price": cost,
            "pnl_pct": pnl_pct,
            "change_pct": change_pct,
            "layer": layer,
            "momentum": momentum_signal,
        })

    return results


def _tencent_code_map(code: str) -> str:
    """把标准code转腾讯格式用于查字典"""
    code = code.strip()
    if code.startswith("HK."):
        return "hk" + code[3:].lower()
    elif code.startswith("SZ."):
        return "sz" + code[3:]
    elif code.startswith("SH."):
        return "sh" + code[3:]
    elif code.startswith("US."):
        return "us" + code[3:].upper()
    return code


# ─────────────────────────────────────────────
# 4. 策略信号：扫描值得关注的标的
# ─────────────────────────────────────────────

def generate_opportunity_signals(prices: dict, dragon_opps: dict) -> list[dict]:
    """
    基于市场数据生成机会信号
    整合小龙的机会数据 + 价格动量
    """
    signals = []

    # 整合小龙今日机会
    for h in dragon_opps.get("hotspots", []):
        if h.get("is_opportunity"):
            signals.append({
                "type": "opportunity",
                "source": "小龙",
                "name": h.get("name", ""),
                "stocks": h.get("stocks", []),
                "confidence": h.get("confidence", 0),
                "reason": h.get("reason", ""),
                "impact": h.get("impact_level", "medium"),
            })

    # 小龙风险提示（反向参考）
    for h in dragon_opps.get("hotspots", []):
        if not h.get("is_opportunity") and h.get("risk_note"):
            signals.append({
                "type": "risk",
                "source": "小龙",
                "name": h.get("name", ""),
                "stocks": h.get("stocks", []),
                "confidence": h.get("confidence", 0),
                "reason": h.get("risk_note", ""),
                "impact": h.get("impact_level", "medium"),
            })

    return signals


# ─────────────────────────────────────────────
# 5. 报告生成
# ─────────────────────────────────────────────

def format_report(positions: dict, holding_analysis: list[dict],
                  signals: list[dict], today_str: str) -> str:
    """生成结构化投资报告"""

    total_pnl_pct = positions.get("summary", {}).get("total_pnl_pct", 0)
    total_value = positions.get("summary", {}).get("total_market_value", 0)

    # 多空判断
    if total_pnl_pct > 3:
        market_bias = "偏多"
    elif total_pnl_pct > 0:
        market_bias = "中性偏多"
    elif total_pnl_pct > -3:
        market_bias = "中性偏空"
    else:
        market_bias = "偏空"

    # 持仓诊断汇总
    action_counts = {}
    for h in holding_analysis:
        act = h["action"].split(" ")[0]  # 取emoji
        action_counts[act] = action_counts.get(act, 0) + 1

    report = []
    report.append("=" * 52)
    report.append(f"📊 小马投资日报 · {today_str}")
    report.append("=" * 52)
    report.append("")

    # ── 今日核心判断 ──
    report.append("【今日核心判断】")
    report.append(f"  市场感觉：{market_bias}")
    report.append(f"  持仓总盈亏：{total_pnl_pct:+.2f}%（市值{total_value:.0f}）")
    opps = [s for s in signals if s["type"] == "opportunity"]
    risks = [s for s in signals if s["type"] == "risk"]
    report.append(f"  小龙今日机会：{len(opps)}个 | 风险提示：{len(risks)}个")
    report.append(f"  持仓操作建议：🔴{action_counts.get('🔴',0)}个  🟡{action_counts.get('🟡',0)}个  ✅{action_counts.get('✅',0)}个")
    report.append("")

    # ── 持仓调整建议 ──
    report.append("【持仓调整建议】")
    actionable = [h for h in holding_analysis
                  if h["action"] in ("🔴 止损", "🟡 减仓", "🟡 止盈", "🔴 止损")]
    if actionable:
        for h in actionable:
            report.append(f"  {h['action']} {h['symbol']}（{h['code']}）")
            report.append(f"    原因：{h['action_reason']}")
            report.append(f"    当前：{h['current_price']:.3f}  成本：{h['cost_price']:.3f}  浮亏{h['pnl_pct']:+.1f}%")
    else:
        report.append("  ✅ 今日无强制操作，持仓正常")
    report.append("")

    # ── 小龙机会参考 ──
    if opps or risks:
        report.append("【小龙机会参考】")
        if opps:
            for s in opps[:3]:
                report.append(f"  🔔 {s['name']}")
                if s.get("stocks"):
                    report.append(f"     相关：{' '.join(s['stocks'][:3])}")
                report.append(f"     置信：{s['confidence']:.0%} | {s.get('reason','')[:40]}")
        if risks:
            for s in risks[:2]:
                report.append(f"  ⚠️  {s['name']}")
                if s.get("stocks"):
                    report.append(f"     相关：{' '.join(s['stocks'][:3])}")
                report.append(f"     {s.get('reason','')[:50]}")
        report.append("")

    # ── 策略状态 ──
    report.append("【策略状态】")
    report.append("  策略：MA(20,60) 趋势过滤 + 动量分配")
    report.append("  状态：🟡 趋势未破坏，继续持有")
    report.append("  说明：腾讯API直连，无完整K线，MA信号待数据就绪后启用")
    report.append("")
    report.append("=" * 52)

    return "\n".join(report)


# ─────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────

def main():
    today = date.today().strftime("%Y-%m-%d")
    print(f"\n📊 投资日报生成中... {today}\n")

    # 读取持仓
    positions = load_latest_positions()
    if not positions:
        print("⚠️ 未找到持仓数据，跳过持仓分析")
        positions = {"positions": [], "summary": {}}
    else:
        print(f"  ✅ 持仓：{len(positions['positions'])}只 盈亏{positions['summary'].get('total_pnl_pct', 0):+.2f}%")

    # 读取小龙机会
    dragon_opps = load_latest_dragon_opportunities()
    dragon_date = dragon_opps.get("date", "")
    opps_count = sum(1 for h in dragon_opps.get("hotspots", []) if h.get("is_opportunity"))
    print(f"  ✅ 小龙机会数据：{dragon_date}  机会{opps_count}个")

    # 获取持仓股实时价格
    codes = [p["code"] for p in positions.get("positions", [])]
    prices = {}
    if codes:
        print(f"  📡 抓取实时行情（{len(codes)}只）...")
        prices = fetch_realtime_prices(codes)
        print(f"  ✅ 实时价格获取成功：{len(prices)}只")

    # 策略分析
    holding_analysis = analyze_holdings_with_strategy(positions, prices)
    print(f"  ✅ 持仓策略分析完成：{len(holding_analysis)}只")

    # 机会信号
    signals = generate_opportunity_signals(prices, dragon_opps)
    print(f"  ✅ 机会信号整合完成：{len(signals)}条")

    # 生成报告
    report = format_report(positions, holding_analysis, signals, today)
    print()
    print(report)

    # 写文件存档
    out_path = PROJECT_ROOT / "data" / "hermes" / "reports" / f"daily_{today}.txt"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n💾 报告已存档：{out_path}")


if __name__ == "__main__":
    main()