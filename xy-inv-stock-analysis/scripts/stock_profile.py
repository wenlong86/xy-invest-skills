#!/usr/bin/env python3
"""
标的画像生成器
新增日期：2026-06-18
负责人：🦞 小龙

职责（单一职责原则）：
1. 从 market-data 读取已抓取的基本面数据（PE/PB/ROE 等）
2. 从 market-data 读取行情（OHLCV）
3. 生成 3 个结构化标签（如"高质量+低估值+无弹性"）
4. 写入 analysis.db（Git 管理）
5. 不拉数据，不做评分，评分交给 unified_scorer

📋 配套说明：docs/skills/xy-inv-stock-analysis/stock_profile.md
🎯 触发模式：手动/事件触发（未来可升级为每日批量）
"""

import os
import sys
import sqlite3
from datetime import date, datetime
from typing import Dict, Optional, List

# 路径配置
# stock_profile.py 在 xy-investment-brain/skills/xy-inv-stock-analysis/scripts/
# 向上 1 层 = xy-inv-stock-analysis  (SKILL_DIR)
# 向上 2 层 = xy-investment-brain/skills
# 向上 3 层 = xy-investment-brain  (PROJECT_ROOT, 仓库根)
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

# analysis.db 放在 stock-analysis/data/hermes 下（PROJ-007角色目录规范）
DATA_DIR = os.path.join(SKILL_DIR, "data", "hermes")
ANALYSIS_DB = os.path.join(DATA_DIR, "analysis.db")

# market-data 的 individual_indicators.db（PROJ-007角色目录：data/根目录）
MARKET_DATA_INDIVIDUAL_DB = os.path.join(
    PROJECT_ROOT, "skills", "xy-inv-market-data", "data", "individual_indicators.db"
)
# market-data 主库（含 market_klines）——小马hermes分支用hermes/目录
MARKET_DATA_MAIN_DB = os.path.join(
    PROJECT_ROOT, "skills", "xy_inv_market_data", "data", "hermes", "investment_brain.db"
)


def get_analysis_db():
    """获取分析库连接（自动建表）"""
    os.makedirs(os.path.join(SKILL_DIR, "data"), exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(ANALYSIS_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_profiles (
            symbol TEXT PRIMARY KEY,
            tags TEXT,
            pe_ttm REAL,
            pb REAL,
            roe REAL,
            debt_ratio REAL,
            eps REAL,
            revenue_growth REAL,
            profit_growth REAL,
            market_cap REAL,
            current_price REAL,
            profile_date TEXT,
            source TEXT,
            note TEXT
        )
    """)
    conn.commit()
    return conn


def read_individual_indicator(symbol: str) -> Dict:
    """从 market-data 个股表读取最新估值"""
    if not os.path.exists(MARKET_DATA_INDIVIDUAL_DB):
        return {}
    conn = sqlite3.connect(MARKET_DATA_INDIVIDUAL_DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
        SELECT pe_ttm, pb, market_cap, date, price, nav,
               nav_change_30d, nav_change_60d, nav_change_90d,
               price_change_30d, price_change_60d
        FROM individual_indicators
        WHERE symbol = ?
        ORDER BY date DESC LIMIT 1
    """, (symbol,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else {}


def read_financial_indicators(symbol: str) -> Dict:
    """从 market-data 财务表读取最新年报优先，其次季报关键指标

    【修正原因 2026-06-18】原逻辑取最新季度 ROE=3.37% 判低质量，
    实际上银行业看年化，2025 年报加权 ROE=13.44%才是真实质量。
    """
    if not os.path.exists(MARKET_DATA_INDIVIDUAL_DB):
        return {}
    conn = sqlite3.connect(MARKET_DATA_INDIVIDUAL_DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 优先取最新年报（12-31 结尾），其次最新季报
    # 【修正原因 2026-06-18】港股数据为单条快照（report_date=今天），
    # 需要取那个快照本身，不然财务数据读不出来。
    cur.execute("""
        SELECT DISTINCT report_date FROM financial_indicators
        WHERE symbol = ? AND report_date LIKE '%-12-31'
        ORDER BY report_date DESC LIMIT 1
    """, (symbol,))
    annual = cur.fetchone()
    if annual:
        target_date = annual["report_date"]
        period_type = "annual"
    else:
        # 没有 12-31 年报，取所有报告期中指标最全的那一期
        # （港股只有今天一条；A股可能是多年季报）
        cur.execute("""
            SELECT report_date, COUNT(*) as cnt
            FROM financial_indicators
            WHERE symbol = ?
            GROUP BY report_date
            ORDER BY cnt DESC, report_date DESC
            LIMIT 1
        """, (symbol,))
        row = cur.fetchone()
        if not row or not row["report_date"]:
            conn.close()
            return {}
        target_date = row["report_date"]
        # 判断是单条快照还是季报
        cur.execute("""
            SELECT COUNT(DISTINCT report_date) as date_count
            FROM financial_indicators WHERE symbol = ?
        """, (symbol,))
        date_count = cur.fetchone()["date_count"]
        period_type = "snapshot" if date_count == 1 else "quarterly"

    # 关键指标
    # 【修正原因 2026-06-18】港股数据只存 weighted_roe，
    # 如果 A股的 full_diluted_roe 不存在，fallback 到 weighted_roe
    metrics = {
        "index_full_diluted_roe": "roe",
        "index_weighted_avg_roe": "weighted_roe",
        "assets_debt_ratio": "debt_ratio",
        "basic_eps": "eps",
        "operating_income_total": "operating_income",
        "calculate_operating_income_total_yoy_growth_ratio": "revenue_growth",
        "calculate_parent_holder_net_profit_yoy_growth_ratio": "profit_growth",
    }

    # Fallback 映射：若主指标不存在，查替补
    fallback_map = {
        "index_full_diluted_roe": ["index_weighted_avg_roe"],
        "index_weighted_avg_roe": ["index_full_diluted_roe"],
    }

    result = {"report_date": target_date, "period_type": period_type}
    for m, key in metrics.items():
        # 先查主指标，查不到查 fallback
        candidates = [m] + fallback_map.get(m, [])
        found = False
        for candidate in candidates:
            cur.execute("""
                SELECT value FROM financial_indicators
                WHERE symbol = ? AND report_date = ? AND metric_name = ?
            """, (symbol, target_date, candidate))
            r = cur.fetchone()
            if r and r["value"] is not None:
                result[key] = r["value"]
                found = True
                break
        if not found:
            result[key] = None

    # 季报时 ROE 年化（×4）
    if period_type == "quarterly" and result.get("weighted_roe") is not None:
        result["roe_annualized"] = round(result["weighted_roe"] * 4, 2)

    conn.close()
    return result


def read_current_price(symbol: str) -> Optional[float]:
    """从 market-data 主库读取最新收盘价"""
    if not os.path.exists(MARKET_DATA_MAIN_DB):
        return None
    conn = sqlite3.connect(MARKET_DATA_MAIN_DB)
    cur = conn.cursor()
    # 兼容多种代码格式
    variants = [symbol, f"sh{symbol}", f"sz{symbol}"]
    for v in variants:
        cur.execute("""
            SELECT close FROM market_klines
            WHERE symbol = ? OR symbol = ?
            ORDER BY date DESC LIMIT 1
        """, (symbol, v))
        row = cur.fetchone()
        if row:
            conn.close()
            return row[0]
    conn.close()
    return None


def detect_industry(debt_ratio: Optional[float], market_cap: Optional[float], symbol: str = "") -> str:
    """
    简单行业分类（基于特征）
    - 银行: 高负债(>80%) + 大市值
    - 科技/成长: 低负债(<50%)
    - 消费/价值: 中等负债
    - 港股: 默认归类（轻资产居多）
    """
    # 港股无负债率数据，根据代码前缀猜
    if debt_ratio is None:
        is_hk = symbol.endswith(".HK") or (len(symbol) == 5 and symbol.startswith("0"))
        if is_hk:
            return "港股/科技"  # 港股无负债率数据，默认归类
        return "unknown"
    if debt_ratio > 80:
        return "金融"
    elif debt_ratio < 40:
        return "科技/成长"
    else:
        return "消费/价值"


def generate_tags(individual: Dict, financial: Dict, price: Optional[float], symbol: str = "") -> str:
    """
    生成 3 个结构化标签（标签1+标签2+标签3）

    【修正原因 2026-06-18】原标签未区分行业，招行 Q1 ROE=2.95% 判低质量是错的。
    现在三步：行业分类 → 质量判断 → 弹性判断。

    行业分类（由 detect_industry）：
      - 金融: 高负债行业，看加权 ROE 年化
      - 科技/成长: 低负债，看扣非增速
      - 消费/价值: 中等负债

    质量判断:
      - 金融: >10% 高质量 / 6-10% 中质量 / <6% 低质量
      - 其他: ROE>15% 高质量 / 8-15% 中质量 / <8% 低质量

    估值判断（以行业为参考）：
      - 金融: PB>0.7 合理 / PB<0.7 低估 / PB>1.5 高估
      - 科技: PE<25 合理 / PE<15 低估 / PE>50 高估
      - 其他: PE<15 合理 / PE<10 低估 / PE>30 高估

    弹性判断（资金认可度）：
      - 净利同比>20% 高弹性
      - 净利同比 5-20% 中弹性
      - 净利同比<5% 低弹性
    """
    debt_ratio = financial.get("debt_ratio")
    industry = detect_industry(debt_ratio, individual.get("market_cap"), symbol)

    # === ETF/美股 分支（2026-06-18 补充） ===
    # 【原因】ETF/美股无 PE/PB/ROE，走另一套评价逻辑：30/60天变化率
    # 【修正原因 2026-06-18】原判断“6位数字=ETF”会错判A股个股（000001/600036等），
    # 准确判断：有完整 PE/PB 是个股，有 NAV 变化率是 ETF。
    is_us = symbol.endswith(".US") or (symbol.isupper() and len(symbol) <= 5 and not symbol.isdigit())
    pe = individual.get("pe_ttm")
    has_full_valuation = pe is not None and individual.get("pb") is not None
    is_etf = symbol.isdigit() and len(symbol) == 6 and not has_full_valuation
    is_hk_etf = symbol.isdigit() and len(symbol) == 5 and symbol.startswith("0") and not has_full_valuation
    if is_us or is_etf or is_hk_etf:
        # 用 30/60 天变化率当弹性
        change_30d = individual.get("nav_change_30d") or individual.get("price_change_30d")
        change_60d = individual.get("nav_change_60d") or individual.get("price_change_60d")
        if change_30d is not None and change_30d >= 5:
            elasticity = "高弹性"
        elif change_30d is not None and change_30d >= 0:
            elasticity = "中弹性"
        elif change_30d is not None and change_30d >= -5:
            elasticity = "低弹性"
        elif change_30d is not None:
            elasticity = "负增长"
        else:
            elasticity = "弹性待评估"
        # ETF 质量只能看变化（被动型=高费用低质量，主题型=质量中性）
        if is_us:
            industry_label = "美股/杠杆ETF"
        elif is_etf:
            industry_label = "A股ETF"
        else:
            industry_label = "港股ETF"
        return "质量中性+估值中性+" + elasticity + "+" + industry_label

    # === 标签1: 质量 ===
    # 金融业用年化 ROE，其他用最新年化/季度 ROE
    roe = financial.get("weighted_roe")
    if industry == "金融" and financial.get("period_type") == "quarterly":
        roe = financial.get("roe_annualized")
    if roe is not None:
        if industry == "金融":
            if roe >= 10:
                quality = "高质量"
            elif roe >= 6:
                quality = "中质量"
            else:
                quality = "低质量"
        else:
            if roe >= 15:
                quality = "高质量"
            elif roe >= 8:
                quality = "中质量"
            else:
                quality = "低质量"
    else:
        quality = "质量待评估"

    # === 标签2: 估值 ===
    pb = individual.get("pb")
    pe = individual.get("pe_ttm")
    if industry == "金融" and pb is not None:
        if pb < 0.7:
            valuation = "深度低估"
        elif pb < 1.5:
            valuation = "合理估值"
        else:
            valuation = "偏高估值"
    elif pe is not None:
        if pe < 10:
            valuation = "深度低估"
        elif pe < 20:
            valuation = "低估"
        elif pe < 30:
            valuation = "合理估值"
        else:
            valuation = "高估"
    else:
        valuation = "估值待评估"

    # === 标签3: 弹性 ===
    # 【修正原因 2026-06-18】源数据单位混清（有时 0.152 = 15.2%, 有时 1.52 = 1.52%），
    # 现在用绝对值判别：绝对值<1.0 当作小数（×100），绝对值>=1.0 当作百分数。
    profit_growth = financial.get("profit_growth")
    if profit_growth is not None:
        if abs(profit_growth) < 1.0:
            growth_pct = profit_growth * 100
        else:
            growth_pct = profit_growth
        if growth_pct >= 20:
            elasticity = "高弹性"
        elif growth_pct >= 5:
            elasticity = "中弹性"
        elif growth_pct >= 0:
            elasticity = "低弹性"
        else:
            elasticity = "负增长"
    else:
        elasticity = "弹性待评估"

    tags = [quality, valuation, elasticity, industry]
    return "+".join(tags)


def generate_profile(symbol: str) -> Optional[Dict]:
    """生成单只标的画像卡"""
    print(f"\n📊 生成 {symbol} 画像...")

    # 1. 读数据
    individual = read_individual_indicator(symbol)
    financial = read_financial_indicators(symbol)
    price = read_current_price(symbol)

    if not individual and not financial:
        print(f"⚠️  {symbol} 无任何基本面数据，请先调用 market-data 拉取")
        return None

    # 2. 生成标签
    tags = generate_tags(individual, financial, price, symbol)

    # 3. 组装画像
    profile = {
        "symbol": symbol,
        "tags": tags,
        "pe_ttm": individual.get("pe_ttm"),
        "pb": individual.get("pb"),
        "roe": financial.get("roe"),
        "debt_ratio": financial.get("debt_ratio"),
        "eps": financial.get("eps"),
        "revenue_growth": financial.get("revenue_growth"),
        "profit_growth": financial.get("profit_growth"),
        "market_cap": individual.get("market_cap"),
        "current_price": price,
        "profile_date": date.today().isoformat(),
        "source": "market-data",
        "note": f"招行示例：{tags}",
    }

    # 4. 写入 analysis.db
    conn = get_analysis_db()
    conn.execute("""
        INSERT OR REPLACE INTO stock_profiles
        (symbol, tags, pe_ttm, pb, roe, debt_ratio, eps, revenue_growth,
         profit_growth, market_cap, current_price, profile_date, source, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (profile["symbol"], profile["tags"], profile["pe_ttm"], profile["pb"],
          profile["roe"], profile["debt_ratio"], profile["eps"],
          profile["revenue_growth"], profile["profit_growth"],
          profile["market_cap"], profile["current_price"],
          profile["profile_date"], profile["source"], profile["note"]))
    conn.commit()
    conn.close()

    # 5. 打印画像卡
    print(f"\n{'='*50}")
    print(f"🏷️  标的画像: {symbol}")
    print(f"{'='*50}")
    print(f"  标签: {tags}")
    print(f"  估值: PE={profile['pe_ttm']}  PB={profile['pb']}  市值={profile['market_cap']}亿")
    print(f"  财务: ROE={profile['roe']}%  负债率={profile['debt_ratio']}%  EPS={profile['eps']}")
    print(f"  增长: 营收同比={profile['revenue_growth']}%  净利同比={profile['profit_growth']}%")
    print(f"  行情: 收盘价={profile['current_price']}")
    print(f"  报告期: {financial.get('report_date', 'N/A')}")
    print(f"{'='*50}\n")

    return profile


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "600036"
    result = generate_profile(target)
    if not result:
        print("❌ 画像生成失败")
        sys.exit(1)
