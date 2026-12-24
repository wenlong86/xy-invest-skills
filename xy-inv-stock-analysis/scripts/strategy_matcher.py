#!/usr/bin/env python3
"""
策略适配引擎
新增日期：2026-06-18
负责人：🦞 小龙

职责（单一职责原则）：
1. 读取 stock-analysis/data/hermes/analysis.db 的画像
2. 根据画像特征匹配最适策略
3. 计算适配评分（0-100）
4. 推荐仓位区间
5. 写入 strategy_matches 表

不负责：策略执行（xy-inv-strategy 负责）
不负责：标的拉取（xy-inv-market-data 负责）

📋 适配规则矩阵：

| 质量 | 估值 | 弹性 | 推荐策略 | 理由 |
|-----|------|------|---------|------|
| 高质量 | 低估 | 高弹性 | 动量冲浪 | 弹性大+估值低=戴维斯双击 |
| 高质量 | 低估 | 中弹性 | 价值抄底 | 质量好+便宜=长期持有 |
| 高质量 | 合理估值 | 低弹性 | 价值抄底 | 银行类稳定，适合分红 |
| 高质量 | 合理估值 | 中弹性 | 趋势跟踪 | 跟随趋势 |
| 高质量 | 高估 | 高弹性 | 动量冲浪 | 成长股追涨 |
| 高质量 | 高估 | 中低弹性 | 趋势跟踪 | 估值贵不追高 |
| 中质量 | 低估 | 高弹性 | 趋势跟踪 | 周期反转 |
| 中质量 | 合理估值 | - | 趋势跟踪 | 跟随趋势 |
| 中质量 | 高估 | - | 观望 | 不建议 |
| 低质量 | 低估 | 高弹性 | 趋势跟踪 | 反转博弈 |
| 低质量 | 合理估值 | - | 均值回归 | 等待回归 |
| 低质量 | 高估 | - | 观望 | 风险大 |
| 任何 | - | 负增长 | 观望 | 等待反转信号 |

# 修改时间：2026-06-18
# 修改人：[xl]小龙
"""

import os
import sys
import sqlite3
from datetime import date
from typing import Dict, Optional, Tuple

# 路径配置（对齐 stock_profile.py）
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ANALYSIS_DB = os.path.join(SKILL_DIR, "data", "hermes", "analysis.db")


def get_analysis_db():
    """获取分析库连接（自动建 strategy_matches 表）"""
    os.makedirs(os.path.dirname(ANALYSIS_DB), exist_ok=True)
    conn = sqlite3.connect(ANALYSIS_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS strategy_matches (
            symbol TEXT NOT NULL,
            strategy TEXT NOT NULL,
            score INTEGER,
            recommended_weight REAL,
            tags TEXT,
            match_date TEXT,
            reason TEXT,
            PRIMARY KEY (symbol, match_date)
        )
    """)
    conn.commit()
    return conn


def match_strategy(profile: Dict) -> Dict:
    """
    根据画像匹配最适策略
    输入：画像 dict（含 tags / pe_ttm / pb / roe / debt_ratio / profit_growth）
    输出：{strategy, score, recommended_weight, reason}
    """
    tags = profile.get("tags", "")
    tag_list = tags.split("+") if tags else []
    quality = tag_list[0] if len(tag_list) > 0 else "未知"
    valuation = tag_list[1] if len(tag_list) > 1 else "未知"
    elasticity = tag_list[2] if len(tag_list) > 2 else "未知"

    profit_growth = profile.get("profit_growth")
    # 净利同比单位自适应
    if profit_growth is not None:
        if abs(profit_growth) < 1.0:
            growth_pct = profit_growth * 100
        else:
            growth_pct = profit_growth
    else:
        growth_pct = None

    # === 匹配逻辑 ===
    strategy = "观望"
    score = 50
    reason = "未匹配到明确策略"

    # 1. 负增长直接观望
    if elasticity == "负增长" or (growth_pct is not None and growth_pct < 0):
        strategy = "观望"
        score = 30
        reason = f"净利同比{growth_pct:.1f}%，等待反转信号"

    # 2. 高质量类
    elif quality == "高质量":
        if valuation == "低估" and elasticity == "高弹性":
            strategy = "动量冲浪"
            score = 90
            reason = "戴维斯双击：高质量+低估+高弹性"
        elif valuation == "低估" and elasticity == "中弹性":
            strategy = "价值抄底"
            score = 85
            reason = "质量好+便宜，适合长期持有"
        elif valuation == "低估" and elasticity == "低弹性":
            strategy = "价值抄底"
            score = 80
            reason = "稳定+便宜，适合分红持有"
        elif valuation == "合理估值" and elasticity == "低弹性":
            strategy = "价值抄底"
            score = 75
            reason = "稳定型高质量，吃分红"
        elif valuation == "合理估值" and elasticity == "中弹性":
            strategy = "趋势跟踪"
            score = 70
            reason = "质量好+趋势跟随"
        elif valuation == "合理估值" and elasticity == "高弹性":
            strategy = "动量冲浪"
            score = 75
            reason = "高质量+高弹性，可追涨"
        elif valuation == "高估" and elasticity == "高弹性":
            strategy = "动量冲浪"
            score = 65
            reason = "成长股追涨（估值贵但弹性大）"
        else:  # 高质量+高估+中低弹性
            strategy = "趋势跟踪"
            score = 60
            reason = "估值贵，不建议重仓"

    # 3. 中质量类
    elif quality == "中质量":
        if valuation == "低估" and elasticity == "高弹性":
            strategy = "趋势跟踪"
            score = 75
            reason = "周期反转机会"
        elif valuation in ("合理估值", "低估"):
            strategy = "趋势跟踪"
            score = 60
            reason = "跟随趋势"
        else:  # 中质量+高估
            strategy = "观望"
            score = 35
            reason = "质量一般+估值贵，不建议"

    # 4. 低质量类
    elif quality == "低质量":
        if valuation == "低估" and elasticity == "高弹性":
            strategy = "趋势跟踪"
            score = 65
            reason = "低质高弹，反转博弈（小仓位）"
        elif valuation == "合理估值":
            strategy = "均值回归"
            score = 50
            reason = "等待回归合理区间"
        elif valuation == "低估":
            strategy = "均值回归"
            score = 55
            reason = "深度低估值回归机会"
        else:
            strategy = "观望"
            score = 25
            reason = "低质高估，风险大"

    # 5. 待评估
    else:
        strategy = "观望"
        score = 40
        reason = "数据不足，暂不推荐"

    # === 推荐仓位（基于评分）===
    if score >= 85:
        weight_max = 0.20  # 最高20%（单标的上限）
    elif score >= 70:
        weight_max = 0.15
    elif score >= 55:
        weight_max = 0.10
    else:
        weight_max = 0.05  # 试探仓

    return {
        "strategy": strategy,
        "score": score,
        "recommended_weight": weight_max,
        "reason": reason,
        "tags": tags,
    }


def match_all() -> list:
    """对画像库中所有标的跑策略适配"""
    conn = get_analysis_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM stock_profiles")
    profiles = [dict(r) for r in cur.fetchall()]
    conn.close()

    if not profiles:
        print("⚠️  画像库为空，请先跑 stock_profile.py")
        return []

    results = []
    match_date = date.today().isoformat()
    for p in profiles:
        match = match_strategy(p)
        match["symbol"] = p["symbol"]
        match["match_date"] = match_date
        results.append(match)
        print(f"\n🎯 {p['symbol']} → {match['strategy']}（评分 {match['score']}）")
        print(f"   推荐仓位: ≤{match['recommended_weight']*100:.0f}%")
        print(f"   理由: {match['reason']}")

    # 写入 DB
    conn = get_analysis_db()
    for m in results:
        conn.execute("""
            INSERT OR REPLACE INTO strategy_matches
            (symbol, strategy, score, recommended_weight, tags, match_date, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (m["symbol"], m["strategy"], m["score"],
              m["recommended_weight"], m["tags"], m["match_date"], m["reason"]))
    conn.commit()
    conn.close()
    print(f"\n✅ 已写入 {len(results)} 条策略匹配记录")
    return results


if __name__ == "__main__":
    match_all()
