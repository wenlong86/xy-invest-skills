#!/usr/bin/env python3
"""
向阳投资大脑 — L2 仓位配置引擎

输入：L1大势评分 + 各标的技术指标/估值
输出：仓位级别 + 各标的权重

用法:
  python allocation.py                    # 输出仓位建议
  python allocation.py --detail           # 详细配置分解
  python allocation.py --score 65         # 指定L1评分
"""

import json
import os
import sys
import math
from datetime import datetime
from typing import List, Dict, Optional, Tuple

BASE_DIR = os.path.expanduser("~/market-data")
DAILY_DIR = os.path.join(BASE_DIR, "daily")

# ── 从统一配置读取标的分类 ──
sys.path.insert(0, os.path.expanduser("~/market-data"))
from config_loader import get_symbols_by_tier

TIERS = get_symbols_by_tier()
CORE_SYMBOLS = TIERS.get("core", [])
SATELLITE_SYMBOLS = TIERS.get("satellite", [])
SWING_SYMBOLS = TIERS.get("swing", [])


# ============================================================
# ① 仓位级别计算（基于L1评分）
# ============================================================
# 8级仓位体系:
# 0空仓→1极轻(0-12.5%)→2轻仓(12.5-25%)→3偏轻→4半仓→5偏重→6重仓→7很重→8满仓
# 评分映射:
# 0-19 → 0级 (空仓)
# 20-29 → 1级 (极轻仓)
# 30-39 → 2级 (轻仓)
# 40-49 → 3级 (偏轻)
# 50-59 → 4级 (半仓)
# 60-69 → 5级 (偏重)
# 70-79 → 6级 (重仓)
# 80-89 → 7级 (很重)
# 90-100 → 8级 (满仓)

LEVEL_MAP = [
    (0, 19.99, 0, "空仓", 0),
    (20, 29.99, 1, "极轻仓", 6.25),
    (30, 39.99, 2, "轻仓", 18.75),
    (40, 49.99, 3, "偏轻", 31.25),
    (50, 59.99, 4, "半仓", 43.75),
    (60, 69.99, 5, "偏重", 56.25),
    (70, 79.99, 6, "重仓", 68.75),
    (80, 89.99, 7, "很重", 81.25),
    (90, 100, 8, "满仓", 93.75),
]

POSITION_HEURISTIC = {
    # L1评分范围 → (基础仓位级别, 核心:卫星:波段比例)
    (0, 19.99): (0, (0, 0, 0)),
    (20, 29.99): (1, (70, 30, 0)),
    (30, 39.99): (2, (70, 30, 0)),
    (40, 49.99): (3, (65, 30, 5)),
    (50, 59.99): (4, (65, 30, 5)),
    (60, 69.99): (5, (60, 30, 10)),
    (70, 79.99): (6, (55, 30, 15)),
    (80, 89.99): (7, (50, 30, 20)),
    (90, 100): (8, (45, 30, 25)),
}


def score_to_position(l1_score: float) -> Dict:
    """L1评分转仓位"""
    for lo, hi, level, name, pct in LEVEL_MAP:
        if lo <= l1_score <= hi:
            return {"level": level, "name": name, "total_pct": pct}
    return {"level": 0, "name": "空仓", "total_pct": 0}


def get_allocation_ratio(l1_score: float) -> Tuple[float, float, float]:
    """获取核心:卫星:波段分配比例"""
    for (lo, hi), (_, ratios) in POSITION_HEURISTIC.items():
        if lo <= l1_score <= hi:
            return ratios
    return (0, 0, 0)


# ============================================================
# ② 标的评分（基于技术指标+估值）
# ============================================================
def load_indicators(name: str) -> Optional[Dict]:
    """尝试加载indicators或快速评分"""
    # 从日线数据快速计算评分
    path = os.path.join(DAILY_DIR, f"{name}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    klines = data.get("data", [])
    if len(klines) < 60:
        return None
    
    closes = [k["close"] for k in klines]
    current = closes[-1]
    
    # 综合评分（简化版）
    score = 50
    
    # MA趋势 (+/-15)
    ma20 = sum(closes[-20:]) / 20
    ma60 = sum(closes[-60:]) / 60
    if ma20 > ma60:
        score += 15
    else:
        score -= 15
    
    # RSI (+/-10)
    gains = [max(closes[i] - closes[i-1], 0) for i in range(-14, 0)]
    losses = [max(closes[i-1] - closes[i], 0) for i in range(-14, 0)]
    avg_g = sum(gains) / 14 if gains else 0
    avg_l = sum(losses) / 14 if losses else 0
    if avg_l > 0:
        rsi = 100 - 100 / (1 + avg_g / avg_l)
        if rsi < 30:
            score += 8
        elif rsi > 70:
            score -= 8
        elif rsi < 40:
            score += 4
        elif rsi > 60:
            score -= 4
    
    # 价格位置 (+/-5)
    period_high = max(closes[-120:])
    period_low = min(closes[-120:])
    if period_high > period_low:
        pct = (current - period_low) / (period_high - period_low) * 100
        if pct < 15:
            score += 5
        elif pct > 85:
            score -= 5
    
    return {"score": max(0, min(100, score)), "price": current, "ma20": round(ma20, 2), "ma60": round(ma60, 2)}


# ============================================================
# ③ 权重分配
# ============================================================
def calc_weights(symbols: List[str], total_weight: float, 
                 existing: Dict[str, Dict] = None) -> List[Dict]:
    """按评分加权分配权重"""
    scored = []
    for name in symbols:
        info = load_indicators(name)
        if info:
            scored.append((name, info["score"]))
    
    if not scored:
        return []
    
    # 按评分权重分配
    total_score = sum(s[1] for s in scored)
    if total_score == 0:
        weight_per = total_weight / len(scored)
        return [{"name": s[0], "weight_pct": round(weight_per, 1), "score": s[1]} for s in scored]
    
    results = []
    for name, sc in scored:
        raw_weight = (sc / total_score) * total_weight
        results.append({
            "name": name,
            "weight_pct": round(raw_weight, 2),
            "score": sc,
        })
    
    return results


# ============================================================
# ④ 综合仓位建议
# ============================================================
def calc_allocation(l1_score: float = None, detail: bool = False) -> Dict:
    """L2 仓位配置主入口"""
    if l1_score is None:
        # 自动运行L1获取评分
        try:
            sys.path.insert(0, os.path.expanduser("~/xy-investment-brain/modules/macro"))
            from macro_judge import calc_macro_score
            l1_result = calc_macro_score(detail=False)
            l1_score = l1_result["total_score"]
        except Exception as e:
            l1_score = 50  # 默认中性
            print(f"  [WARN] L1运行失败，使用默认50分: {e}")
    
    # 仓位级别
    position = score_to_position(l1_score)
    total_pct = position["total_pct"]
    
    # 分配比例
    core_pct, sat_pct, swing_pct = get_allocation_ratio(l1_score)
    
    # 实际金额比例
    core_weight = total_pct * core_pct / 100
    sat_weight = total_pct * sat_pct / 100
    swing_weight = total_pct * swing_pct / 100
    
    # 标的权重
    core_allocation = calc_weights(CORE_SYMBOLS, core_weight)
    sat_allocation = calc_weights(SATELLITE_SYMBOLS, sat_weight)
    swing_allocation = calc_weights(SWING_SYMBOLS, swing_weight) if SWING_SYMBOLS else []
    
    # 汇总
    all_items = core_allocation + sat_allocation + swing_allocation
    total_allocated = sum(i["weight_pct"] for i in all_items)
    
    # 剩余现金
    cash_pct = round(100 - total_pct, 1)
    
    result = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "l1_score": l1_score,
        "total_position": position,
        "cash_pct": cash_pct,
        "allocation": {
            "core": {"pct": round(core_weight, 1), "ratio": f"{core_pct}%", "items": core_allocation},
            "satellite": {"pct": round(sat_weight, 1), "ratio": f"{sat_pct}%", "items": sat_allocation},
            "swing": {"pct": round(swing_weight, 1), "ratio": f"{swing_pct}%", "items": swing_allocation},
        },
    }
    
    # 策略建议
    result["suggestion"] = _generate_suggestion(position, l1_score, cash_pct)
    
    return result


def _generate_suggestion(pos: Dict, score: float, cash: float) -> str:
    """生成可读的策略建议"""
    parts = [f"当前L1大势评分{score:.0f}分"]
    parts.append(f"建议{pos['name']}（{pos['total_pct']:.0f}%仓位）")
    parts.append(f"现金保留{cash:.0f}%")
    
    if score >= 60:
        parts.append("市场偏暖，可适当加仓")
    elif score >= 40:
        parts.append("市场中性，维持当前仓位")
    else:
        parts.append("市场偏弱，控制风险")
    
    return " | ".join(parts)


# ============================================================
# 主入口
# ============================================================
def main():
    import argparse
    parser = argparse.ArgumentParser(description="向阳投资大脑 — L2 仓位配置")
    parser.add_argument("--detail", action="store_true", help="详细输出")
    parser.add_argument("--score", type=float, default=None, help="指定L1评分（替代自动获取）")
    args = parser.parse_args()
    
    print(f"\n🌻 向阳投资大脑 — L2 仓位配置引擎")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    result = calc_allocation(l1_score=args.score, detail=args.detail)
    
    pos = result["total_position"]
    print(f"\n  📊 L1大势评分: {result['l1_score']:.0f}/100")
    print(f"  ─────────────────────────────")
    print(f"  仓位级别: {pos['name']} (Lv.{pos['level']})")
    print(f"  总仓位:   {pos['total_pct']:.0f}%")
    print(f"  现金:     {result['cash_pct']:.0f}%")
    
    print(f"\n  📋 三层分配:")
    alloc = result["allocation"]
    print(f"    📌 核心仓位 ({alloc['core']['ratio']})  {alloc['core']['pct']:.1f}%")
    if args.detail:
        for item in alloc["core"]["items"]:
            bar = "█" * max(1, round(item["weight_pct"]))
            print(f"      {item['name']:<12} {bar} {item['weight_pct']:.1f}% (评分{item['score']})")
    
    print(f"    📌 卫星仓位 ({alloc['satellite']['ratio']})  {alloc['satellite']['pct']:.1f}%")
    if args.detail:
        for item in alloc["satellite"]["items"][:8]:
            bar = "█" * max(1, round(item["weight_pct"]))
            print(f"      {item['name']:<12} {bar} {item['weight_pct']:.1f}% (评分{item['score']})")
        if len(alloc["satellite"]["items"]) > 8:
            print(f"      ... 还有{len(alloc['satellite']['items'])-8}只")
    
    if alloc["swing"]["items"]:
        print(f"    📌 波段仓位 ({alloc['swing']['ratio']})  {alloc['swing']['pct']:.1f}%")
    
    print(f"\n  💡 {result['suggestion']}")
    
    print(f"\n{'=' * 60}")
    print("✅ 仓位配置完成")


if __name__ == "__main__":
    main()
