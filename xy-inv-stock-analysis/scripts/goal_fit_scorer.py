#!/usr/bin/env python3
"""
目标适配度评分器
新增日期：2026-06-18
负责人：🦞 小龙

职责（单一职责原则）：
1. 读取 strategy_matches 表
2. 根据向阳的"年化20%/回撤≤12%"目标评估每个标的贡献度
3. 评分维度：弹性贡献+行业分散+流动性+估值安全垫
4. 计算组合整体适配度
5. 写入 goal_fit_scores 表

# 修改时间：2026-06-18
# 修改人：[xl]小龙
"""

import os
import sys
import sqlite3
from datetime import date
from typing import Dict, List, Optional

# 路径配置（对齐 strategy_matcher.py）
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ANALYSIS_DB = os.path.join(SKILL_DIR, "data", "hermes", "analysis.db")


def get_analysis_db():
    """获取分析库连接（自动建表）"""
    conn = sqlite3.connect(ANALYSIS_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS goal_fit_scores (
            symbol TEXT NOT NULL,
            fit_score INTEGER,
            elasticity_contrib INTEGER,
            industry_diversify INTEGER,
            liquidity INTEGER,
            valuation_safety INTEGER,
            contribution_estimate REAL,
            fit_date TEXT,
            recommendation TEXT,
            PRIMARY KEY (symbol, fit_date)
        )
    """)
    conn.commit()
    return conn


# 目标常量（向阳定的年化20%/回撤≤12%）
GOAL_ANNUAL_RETURN = 0.20  # 20%
GOAL_MAX_DRAWDOWN = 0.12   # 12%


def score_elasticity_contrib(profile: Dict, match: Dict) -> int:
    """
    弹性贡献评分（0-100）
    逻辑：高质量高弹性的标的=能贡献20%年化
    """
    tags = profile.get("tags", "").split("+")
    elasticity = tags[2] if len(tags) > 2 else "未知"
    quality = tags[0] if len(tags) > 0 else "未知"

    base = {
        ("高质量", "高弹性"): 90,
        ("高质量", "中弹性"): 70,
        ("高质量", "低弹性"): 50,  # 银行类
        ("中质量", "高弹性"): 65,
        ("中质量", "中弹性"): 45,
        ("中质量", "低弹性"): 30,
        ("低质量", "高弹性"): 40,  # 反转博弈
        ("低质量", "中弹性"): 25,
        ("低质量", "低弹性"): 15,
    }.get((quality, elasticity), 30)

    # 负增长扣分
    if elasticity == "负增长":
        base = max(10, base - 40)
    return base


def score_industry_diversify(profile: Dict, all_industries: set) -> int:
    """
    行业分散评分（0-100）
    逻辑：组合内行业越多，单一行业风险越低
    """
    tags = profile.get("tags", "").split("+")
    industry = tags[3] if len(tags) > 3 else "unknown"
    if industry == "unknown":
        return 50
    # 行业类别数越多越好（理想≥3个）
    if len(all_industries) >= 3:
        return 90
    elif len(all_industries) == 2:
        return 70
    else:
        return 50


def score_liquidity(profile: Dict) -> int:
    """
    流动性评分（0-100）
    逻辑：市值>100亿=大市值=好流动性
    """
    market_cap = profile.get("market_cap") or 0
    if market_cap >= 5000:  # 5000亿以上
        return 95
    elif market_cap >= 1000:  # 1000亿
        return 85
    elif market_cap >= 500:
        return 70
    elif market_cap >= 100:
        return 50
    else:
        return 30


def score_valuation_safety(profile: Dict) -> int:
    """
    估值安全垫评分（0-100）
    逻辑：估值越便宜，安全垫越厚
    """
    pe = profile.get("pe_ttm") or 0
    pb = profile.get("pb") or 0

    # 金融业主要看 PB
    tags = profile.get("tags", "").split("+")
    industry = tags[3] if len(tags) > 3 else "unknown"
    if industry == "金融":
        if pb < 0.7:
            return 90
        elif pb < 1.0:
            return 75
        elif pb < 1.5:
            return 60
        else:
            return 40

    # 其他行业看 PE
    if pe < 0 or pe > 200:
        return 30  # 数据异常
    if pe < 10:
        return 90
    elif pe < 15:
        return 80
    elif pe < 25:
        return 65
    elif pe < 40:
        return 45
    else:
        return 25


def calc_overall_fit(scores: Dict[str, int]) -> int:
    """
    综合适配度评分（0-100）
    权重：弹性40% + 行业20% + 流动性20% + 估值20%
    """
    weights = {
        "elasticity": 0.40,
        "industry": 0.20,
        "liquidity": 0.20,
        "valuation": 0.20,
    }
    overall = sum(scores[k] * weights[k] for k in weights)
    return round(overall)


def estimate_contribution(fit_score: int, match: Dict) -> float:
    """
    估算对年化20%目标的贡献度
    假设：组合里所有标的都按推荐权重配置
    """
    # 简化模型：评分越高，预期年化贡献越大
    if fit_score >= 80:
        contrib = 0.10  # 高适配标的贡献 10% 年化
    elif fit_score >= 65:
        contrib = 0.06
    elif fit_score >= 50:
        contrib = 0.03
    elif fit_score >= 35:
        contrib = 0.01
    else:
        contrib = -0.02  # 低适配可能拖累

    # 乘以推荐仓位
    weight = match.get("recommended_weight", 0.05)
    return round(contrib * weight, 4)


def generate_recommendation(fit_score: int, profile: Dict, match: Dict) -> str:
    """生成操作建议"""
    strategy = match.get("strategy", "观望")
    if fit_score >= 80:
        return f"✅ 强烈推荐：{strategy} 策略，匹配年化20%目标"
    elif fit_score >= 65:
        return f"👍 推荐：{strategy} 策略，可配置"
    elif fit_score >= 50:
        return f"⚠️  中性：{strategy} 策略，谨慎参与"
    elif fit_score >= 35:
        return f"⚠️  谨慎：建议小仓位试探"
    else:
        return f"❌ 不推荐：当前数据不匹配目标，建议观望"


def score_all() -> List[Dict]:
    """对所有标的跑目标适配度评分"""
    conn = get_analysis_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM stock_profiles")
    profiles = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT * FROM strategy_matches ORDER BY match_date DESC")
    # 取每个标的最新一条策略匹配
    matches_map = {}
    for r in cur.fetchall():
        m = dict(r)
        if m["symbol"] not in matches_map:
            matches_map[m["symbol"]] = m
    conn.close()

    if not profiles:
        print("⚠️  画像库为空，请先跑 stock_profile.py")
        return []

    all_industries = set()
    for p in profiles:
        tags = p.get("tags", "").split("+")
        if len(tags) > 3:
            all_industries.add(tags[3])

    fit_date = date.today().isoformat()
    results = []
    total_contrib = 0
    total_weight = 0

    print(f"\n🎯 目标: 年化{GOAL_ANNUAL_RETURN*100:.0f}%, 回撤≤{GOAL_MAX_DRAWDOWN*100:.0f}%\n")
    print(f"{'='*70}")

    for p in profiles:
        sym = p["symbol"]
        match = matches_map.get(sym, {"strategy": "观望", "recommended_weight": 0.05, "reason": "无策略"})

        scores = {
            "elasticity": score_elasticity_contrib(p, match),
            "industry": score_industry_diversify(p, all_industries),
            "liquidity": score_liquidity(p),
            "valuation": score_valuation_safety(p),
        }
        overall = calc_overall_fit(scores)
        contrib = estimate_contribution(overall, match)
        total_contrib += contrib
        total_weight += match.get("recommended_weight", 0)

        rec = generate_recommendation(overall, p, match)
        results.append({
            "symbol": sym,
            "fit_score": overall,
            "scores": scores,
            "contribution": contrib,
            "recommendation": rec,
            "match": match,
            "profile": p,
        })

        print(f"\n📊 {sym} {p.get('tags', '')}")
        print(f"   弹性{scores['elasticity']} + 行业{scores['industry']} + 流动{scores['liquidity']} + 估值{scores['valuation']} = {overall}")
        print(f"   推荐: {rec}")
        print(f"   预期年化贡献: {contrib*100:.2f}%")

    # 组合整体评估
    print(f"\n{'='*70}")
    if total_weight > 0:
        weighted_contrib = total_contrib / total_weight if total_weight else 0
        print(f"\n🌐 组合整体评估:")
        print(f"   总配置权重: {total_weight*100:.0f}%")
        print(f"   加权年化贡献: {weighted_contrib*100:.2f}%")
        print(f"   目标差距: {(GOAL_ANNUAL_RETURN - weighted_contrib)*100:.2f}%")
        if weighted_contrib >= GOAL_ANNUAL_RETURN:
            print(f"   ✅ 当前组合可达年化20%目标")
        elif weighted_contrib >= 0.10:
            print(f"   ⚠️  接近目标，差距{(GOAL_ANNUAL_RETURN - weighted_contrib)*100:.1f}%")
        else:
            print(f"   ❌ 距离目标较远，建议加配高分标的或提升仓位")

    # 写入 DB
    conn = get_analysis_db()
    for r in results:
        conn.execute("""
            INSERT OR REPLACE INTO goal_fit_scores
            (symbol, fit_score, elasticity_contrib, industry_diversify, liquidity,
             valuation_safety, contribution_estimate, fit_date, recommendation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (r["symbol"], r["fit_score"],
              r["scores"]["elasticity"], r["scores"]["industry"],
              r["scores"]["liquidity"], r["scores"]["valuation"],
              r["contribution"], fit_date, r["recommendation"]))
    conn.commit()
    conn.close()
    print(f"\n✅ 已写入 {len(results)} 条目标适配度评分")
    return results


if __name__ == "__main__":
    score_all()
