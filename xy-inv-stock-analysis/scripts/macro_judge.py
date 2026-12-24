#!/usr/bin/env python3
"""
向阳投资大脑 — L1 大势研判（宏观评分卡）

评估维度（共3层评分）：
  ① 市场情绪面  (40分) — 持仓综合评分、涨跌比、波动率 + A股市场情绪
  ② 技术面趋势  (30分) — 沪深300趋势、均线系统、成交量
  ③ 宏观基本面  (30分) — PMI/SHIBOR/中美利差/汇率（可获取时）

用法:
  python macro.py                    # 输出大势评分
  python macro.py --detail           # 详细评分分解
"""

import json
import os
import sys
import math
from datetime import datetime
from typing import List, Dict, Optional, Tuple

import requests

BASE_DIR = os.path.expanduser("~/market-data")
DAILY_DIR = os.path.join(BASE_DIR, "daily")
MACRO_DB = os.path.expanduser("~/xy-investment-brain/data/macro_db.sqlite")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

# ── 接入A股情绪监控模块（新增） ──
sys.path.insert(0, os.path.expanduser("~/xy-investment-brain/modules/macro"))
from sentiment_monitor import (
    fetch_index_data,
    fetch_north_bound_capital,
    fetch_market_breadth,
    calc_sentiment_score as calc_external_sentiment,
)


# ============================================================
# ① 市场情绪面（40分）
# ============================================================
def calc_market_sentiment() -> Dict:
    """
    基于22只持仓的综合情绪评分
    - 平均综合分 → 持仓健康度 (20分)
    - 涨跌比 → 市场广度 (10分)
    - 波动率 → 市场恐慌程度 (10分)
    """
    scores = []
    changes = []
    volatilities = []
    total_symbols = 0
    
    daily_dir = DAILY_DIR
    if not os.path.exists(daily_dir):
        return {"score": 0, "weight": 0, "details": "无数据"}
    
    for fname in sorted(os.listdir(daily_dir)):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(daily_dir, fname)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        klines = data.get("data", [])
        if len(klines) < 2:
            continue
        
        closes = [k["close"] for k in klines]
        total_symbols += 1
        
        # 涨跌幅
        change_pct = (closes[-1] / closes[-2] - 1) * 100
        changes.append(change_pct)
        
        # 计算该标的综合评分（简易版）
        score = _quick_score(klines)
        scores.append(score)
        
        # 20日波动率
        if len(closes) >= 21:
            returns = [(closes[i] / closes[i-1] - 1) for i in range(-20, 0)]
            vol = math.sqrt(sum(r*r for r in returns) / len(returns)) * math.sqrt(252) * 100
            volatilities.append(vol)
    
    if total_symbols == 0:
        return {"score": 0, "weight": 0, "details": "无数据"}
    
    # ① 平均综合分 (满分20分)
    avg_score = sum(scores) / len(scores) if scores else 50
    score_part_a = max(0, min(20, (avg_score - 30) / 3.5))
    
    # ② 涨跌比 (满分10分)
    up_count = sum(1 for c in changes if c > 0)
    down_count = sum(1 for c in changes if c < 0)
    total = up_count + down_count
    if total > 0:
        ratio = up_count / total
        score_part_b = ratio * 10
    else:
        ratio = 0.5
        score_part_b = 5
    
    # ③ 波动率 (满分10分) — 越低越稳定
    avg_vol = sum(volatilities) / len(volatilities) if volatilities else 30
    if avg_vol < 20:
        score_part_c = 10  # 低波动，稳定
    elif avg_vol < 30:
        score_part_c = 8
    elif avg_vol < 40:
        score_part_c = 6
    elif avg_vol < 50:
        score_part_c = 4
    else:
        score_part_c = 2  # 高波动，恐慌
    
    total_sentiment = round(score_part_a + score_part_b + score_part_c, 1)

    # ── 新增：接入A股外部情绪监控，调整最终评分 ──
    try:
        ext_index = fetch_index_data()
        ext_north = fetch_north_bound_capital()
        ext_breadth = fetch_market_breadth()
        ext = calc_external_sentiment(ext_index, ext_north, ext_breadth)
        ext_score = ext["score"]  # 外部情绪，满分40

        # 内外融合：内部持仓情绪占60%，外部市场情绪占40%
        blended = total_sentiment * 0.6 + ext_score * 0.4
        blended = round(blended, 1)

        components = {
            "持仓综合分": {"value": round(avg_score, 1), "score": round(score_part_a, 1), "max": 20},
            "涨跌比": {"value": f"{up_count}/{total}", "score": round(score_part_b, 1), "max": 10},
            "波动率": {"value": f"{avg_vol:.1f}%", "score": round(score_part_c, 1), "max": 10},
            "A股市场情绪": {"value": f"{ext_score:.1f}/{ext['max_score']}", "score": round(ext_score * 0.4, 1), "max": 16},
        }
        details = (
            f"持仓均分{avg_score:.1f}，{up_count}涨{down_count}跌，"
            f"波动率{avg_vol:.1f}% | A股外部情绪{ext_score:.1f}/{ext['max_score']}"
        )

        return {
            "score": blended,
            "max_score": 40,
            "weight": 40,
            "components": components,
            "details": details,
        }
    except Exception as e:
        # 外部情绪失败时，回退到纯内部评分
        pass

    return {
        "score": total_sentiment,
        "max_score": 40,
        "weight": 40,
        "components": {
            "持仓综合分": {"value": round(avg_score, 1), "score": round(score_part_a, 1), "max": 20},
            "涨跌比": {"value": f"{up_count}/{total}", "score": round(score_part_b, 1), "max": 10},
            "波动率": {"value": f"{avg_vol:.1f}%", "score": round(score_part_c, 1), "max": 10},
        },
        "details": f"22只持仓均分{avg_score:.1f}，{up_count}涨{down_count}跌，波动率{avg_vol:.1f}%",
    }


def _quick_score(klines: List[Dict]) -> float:
    """简易综合评分"""
    closes = [k["close"] for k in klines]
    if len(closes) < 60:
        return 50
    
    current = closes[-1]
    score = 50
    
    # MA20 vs MA60
    ma20 = sum(closes[-20:]) / 20
    ma60 = sum(closes[-60:]) / 60
    if ma20 > ma60:
        score += 15
    else:
        score -= 15
    
    # RSI简单版
    gains = [max(closes[i] - closes[i-1], 0) for i in range(-14, 0)]
    losses = [max(closes[i-1] - closes[i], 0) for i in range(-14, 0)]
    avg_gain = sum(gains) / 14 if gains else 0
    avg_loss = sum(losses) / 14 if losses else 0
    if avg_loss > 0:
        rsi = 100 - 100 / (1 + avg_gain / avg_loss)
        if rsi < 30:
            score += 10
        elif rsi > 70:
            score -= 10
    
    return max(0, min(100, score))


# ============================================================
# ② 技术面趋势（30分）
# ============================================================
def calc_market_trend() -> Dict:
    """
    基于沪深300/大盘指数判断趋势
    - 如果拿到沪深300数据就用，否则用A500 + 科创50综合
    """
    # 尝试加载沪深300数据（如果有）
    # 否则用持仓中A股宽基指数的综合
    index_scores = []
    
    for idx_name in ["A500", "科创50"]:
        path = os.path.join(DAILY_DIR, f"{idx_name}.json")
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        klines = data.get("data", [])
        if len(klines) < 60:
            continue
        
        closes = [k["close"] for k in klines]
        current = closes[-1]
        
        # ① 均线趋势 (15分)
        ma20 = sum(closes[-20:]) / 20
        ma60 = sum(closes[-60:]) / 60
        ma120 = sum(closes[-120:]) / 120 if len(closes) >= 120 else ma60
        
        trend_score = 0
        if current > ma20 > ma60:
            trend_score = 15  # 多头排列
        elif current > ma20 and ma20 > ma60:
            trend_score = 12
        elif current > ma20:
            trend_score = 8
        elif current < ma20 and ma20 < ma60:
            trend_score = 3  # 空头排列
        elif current < ma20:
            trend_score = 5
        else:
            trend_score = 7
        
        # ② 价格位置 (10分)
        period_high = max(closes[-120:])
        period_low = min(closes[-120:])
        if period_high > period_low:
            percentile = (current - period_low) / (period_high - period_low) * 100
            if percentile < 20:
                pos_score = 8  # 低位
            elif percentile < 40:
                pos_score = 10  # 偏低，机会区
            elif percentile < 60:
                pos_score = 7  # 中位
            elif percentile < 80:
                pos_score = 5  # 偏高
            else:
                pos_score = 3  # 高位
        else:
            pos_score = 5
        
        index_scores.append({
            "name": idx_name,
            "trend": trend_score,
            "position": pos_score,
            "total": trend_score + pos_score,
            "price": current,
            "ma20": round(ma20, 3),
            "ma60": round(ma60, 3),
        })
    
    if not index_scores:
        return {"score": 0, "max_score": 30, "weight": 0, "details": "无指数数据"}
    
    # 综合
    avg_trend = sum(s["trend"] for s in index_scores) / len(index_scores)
    avg_pos = sum(s["position"] for s in index_scores) / len(index_scores)
    total = avg_trend + avg_pos
    
    return {
        "score": round(total, 1),
        "max_score": 30,
        "weight": 30,
        "indices": index_scores,
        "details": f"均线趋势{avg_trend:.0f}/15，价格位置{avg_pos:.0f}/10",
    }


# ============================================================
# ③ 宏观基本面（30分）
# ============================================================
def calc_macro_fundamentals() -> Dict:
    """
    宏观基本面评分
    通过东方财富等公开渠道获取最新宏观数据
    当前可获取维度较少，会逐步完善
    """
    score = 0
    items = []
    
    # 尝试获取SHIBOR（反映市场流动性）
    shibor_data = _fetch_shibor()
    if shibor_data:
        items.append(shibor_data)
        score += shibor_data["score"]
    
    # 尝试获取人民币汇率（反映资本流动）
    fx_data = _fetch_usdcny()
    if fx_data:
        items.append(fx_data)
        score += fx_data["score"]
    
    # 如果没有任何宏观数据，使用中性评分
    if not items:
        score = 15  # 中性
        items.append({"name": "宏观数据", "value": "暂缺", "score": 15, "max": 30, 
                      "note": "使用中性评分，后续接入PMI/M2/CPI"})
    
    return {
        "score": round(score, 1),
        "max_score": 30,
        "weight": 30,
        "components": items,
        "details": f"{len(items)}个指标已纳入评分",
    }


def _fetch_shibor() -> Optional[Dict]:
    """获取SHIBOR隔夜利率"""
    try:
        url = "https://hq.sinajs.cn/list=shibor"
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn"}
        r = requests.get(url, headers=headers, timeout=8)
        text = r.text
        
        # 解析shibor数据
        if '"' in text:
            data = text.split('"')[1] if '"' in text else ""
            if data and data != "":
                parts = data.split(",")
                if len(parts) > 1:
                    on_rate = float(parts[1]) if parts[1] else None
                    if on_rate:
                        # SHIBOR在1.5-2.0%之间为正常
                        if on_rate < 1.0:
                            score = 5  # 流动性过剩
                            note = f"SHIBOR={on_rate}%，流动性宽松"
                        elif on_rate < 1.8:
                            score = 8
                            note = f"SHIBOR={on_rate}%，流动性合理"
                        elif on_rate < 2.5:
                            score = 6
                            note = f"SHIBOR={on_rate}%，中性偏紧"
                        else:
                            score = 3  # 流动性紧张
                            note = f"SHIBOR={on_rate}%，流动性偏紧"
                        return {"name": "SHIBOR隔夜", "value": f"{on_rate}%", "score": score, "max": 10, "note": note}
    except Exception:
        pass
    return None


def _fetch_usdcny() -> Optional[Dict]:
    """获取美元/人民币汇率"""
    try:
        url = "https://hq.sinajs.cn/list=USDCNY"
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn"}
        r = requests.get(url, headers=headers, timeout=8)
        text = r.text
        if '"' in text:
            data = text.split('"')[1]
            if data and data != "":
                parts = data.split(",")
                if len(parts) > 1:
                    rate = float(parts[1])
                    # 6.8-7.2为正常区间
                    if rate < 6.8:
                        score = 8  # 人民币升值
                        note = f"USD/CNY={rate}，人民币偏强"
                    elif rate < 7.0:
                        score = 10  # 理想区间
                        note = f"USD/CNY={rate}，汇率稳定"
                    elif rate < 7.3:
                        score = 7
                        note = f"USD/CNY={rate}，人民币温和贬值"
                    else:
                        score = 4  # 贬值压力大
                        note = f"USD/CNY={rate}，贬值压力较大"
                    return {"name": "美元/人民币", "value": f"{rate}", "score": score, "max": 10, "note": note}
    except Exception:
        pass
    return None


# ============================================================
# 综合大势评分
# ============================================================
def calc_macro_score(detail: bool = False) -> Dict:
    """三层综合，输出0-100分大势评分"""
    
    # ① 市场情绪 (40分)
    sentiment = calc_market_sentiment()
    
    # ② 技术趋势 (30分)
    trend = calc_market_trend()
    
    # ③ 宏观基本面 (30分)
    macro = calc_macro_fundamentals()
    
    # 总分
    total = sentiment["score"] + trend["score"] + macro["score"]
    total = round(max(0, min(100, total)), 1)
    
    # 评级
    if total >= 75:
        verdict = "强烈看多 🟢🟢"
        suggestion = "积极配置，可加仓至6-8层"
    elif total >= 60:
        verdict = "看多 🟢"
        suggestion = "偏多配置，维持5-7层仓位"
    elif total >= 45:
        verdict = "中性偏多 🟡"
        suggestion = "中性偏多，4-6层仓位"
    elif total >= 35:
        verdict = "中性偏空 ⚪"
        suggestion = "谨慎为主，3-5层仓位"
    elif total >= 20:
        verdict = "看空 🔴"
        suggestion = "防御为主，2-4层仓位"
    else:
        verdict = "强烈看空 🔴🔴"
        suggestion = "轻仓或空仓观望"
    
    result = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total_score": total,
        "verdict": verdict,
        "suggestion": suggestion,
        "layers": {
            "① 市场情绪": {"score": sentiment["score"], "max": sentiment["max_score"], 
                        "pct": round(sentiment["score"]/sentiment["max_score"]*100, 1) if sentiment["max_score"] else 0,
                        "detail": sentiment.get("details", "")},
            "② 技术趋势": {"score": trend["score"], "max": trend["max_score"],
                        "pct": round(trend["score"]/trend["max_score"]*100, 1) if trend["max_score"] else 0,
                        "detail": trend.get("details", "")},
            "③ 宏观基本面": {"score": macro["score"], "max": macro["max_score"],
                          "pct": round(macro["score"]/macro["max_score"]*100, 1) if macro["max_score"] else 0,
                          "detail": macro.get("details", "")},
        },
    }
    
    if detail:
        result["sentiment_detail"] = sentiment
        result["trend_detail"] = trend
        result["macro_detail"] = macro
    
    return result


# ============================================================
# 主入口
# ============================================================
def main():
    import argparse
    parser = argparse.ArgumentParser(description="向阳投资大脑 — L1 大势研判")
    parser.add_argument("--detail", action="store_true", help="详细评分分解")
    args = parser.parse_args()
    
    print(f"\n🌻 向阳投资大脑 — L1 大势研判")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    result = calc_macro_score(detail=args.detail)
    
    # 总分
    print(f"\n  📊 综合大势评分:")
    print(f"  {'=' * 40}")
    print(f"  {result['verdict']}  {result['total_score']:.1f}/100")
    print(f"  💡 策略建议: {result['suggestion']}")
    
    # 三层分解
    print(f"\n  📋 三层评分:")
    for name, layer in result["layers"].items():
        bar = _bar(layer["pct"], 15)
        print(f"    {name:<10} {bar} {layer['score']:.1f}/{layer['max']} ({layer['pct']:.0f}%)")
        print(f"             {layer['detail']}")
    
    if args.detail:
        # 情绪详细
        sent = result.get("sentiment_detail", {})
        if sent.get("components"):
            print(f"\n  情绪分解:")
            for cname, cdata in sent["components"].items():
                print(f"    {cname:<10} {cdata['value']:<12} → {cdata['score']:.1f}/{cdata['max']}")
        
        # 趋势详细
        trend = result.get("trend_detail", {})
        if trend.get("indices"):
            print(f"\n  技术趋势分解:")
            for idx in trend["indices"]:
                print(f"    {idx['name']:<8} ¥{idx['price']:<8} MA20={idx['ma20']} MA60={idx['ma60']} → {idx['total']}/25")
        
        # 宏观详细
        macro = result.get("macro_detail", {})
        if macro.get("components"):
            print(f"\n  宏观基本面分解:")
            for comp in macro["components"]:
                print(f"    {comp['name']:<12} {comp.get('value',''):<12} → {comp['score']:.0f}/{comp['max']}  {comp.get('note','')}")
    
    print(f"\n{'=' * 60}")
    print("✅ 大势研判完成")


def _bar(pct: float, width: int = 15) -> str:
    filled = round(pct / 100 * width)
    return "█" * filled + "░" * (width - filled)


if __name__ == "__main__":
    main()
