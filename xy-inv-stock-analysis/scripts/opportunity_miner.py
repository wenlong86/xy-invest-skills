#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
热点与机会挖掘定时任务脚本
支持小龙（OpenClaw）和小马（Hermes）各自独立挖掘
核心原则：热点 ≠ 机会

数据来源（参考专项二调研检查）：
1. 本地数据库：market_klines（行情K线）、market_sentiment（情绪）、macro_indicators（宏观）
2. 腾讯财经API (web.ifzq.gtimg.cn)：实时行情、板块涨跌
3. 东方财富：热门板块、资金流向（通过 data/ 下的抓取脚本）
4. 阿里云通义千问API：舆情分析、热点提取

设计原则：
- 只使用真实数据，无任何假数据
- 数据不足时用占位符 "[数据待补全]" 标记
- 没有真实分析时，输出简洁的空报告，不做假
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys

# khquant-skill 借鉴：命令回显原则（小龙小马高频脚本都要加）
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from modules.core.khquant_like_utils import echo_script_start, A股配色, 指标说明
echo_script_start()
import json
import argparse
import urllib.request
import urllib.parse
import re
from datetime import datetime, timedelta

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.opportunities.hotspot_engine import (
    Hotspot, Opportunity, DailyData, WeeklyReport,
    OpportunityEngine, OpportunityStorage, OpportunityReporter,
    HermesDailyReporter, HermesWeeklyReporter,
    generate_hotspot_id, generate_opportunity_id,
    get_current_date, get_current_week
)
from modules.core.platform_detector import get_identity, get_nickname
from modules.core.path_config import (
    PROJECT_ROOT, DATA_PATH, detect_platform
)
from modules.watchlist.watchlist_manager import WatchlistManager
# 导入成长性追踪器
from scripts.learning.growth_tracker import GrowthTracker


# ═══════════════════════════════════════════════════
# 数据源层 — 只从真实数据源获取
# ═══════════════════════════════════════════════════

def get_db_path(platform: str) -> str:
    """获取平台对应的数据库路径"""
    db_path = os.path.join(PROJECT_ROOT, "data", platform, "investment_brain.db")
    if os.path.exists(db_path):
        return db_path
    # 回退到 shared
    shared_path = os.path.join(PROJECT_ROOT, "data", "shared", "investment_brain.db")
    if os.path.exists(shared_path):
        return shared_path
    return db_path  # 返回路径但可能不存在


def query_market_klines(db_path: str, days: int = 20):
    """从DB查询真实行情K线数据"""
    if not os.path.exists(db_path):
        return None, f"数据库不存在: {db_path}"

    import sqlite3
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row

        # 获取最新日期
        latest_date = conn.execute(
            "SELECT MAX(date) FROM market_klines"
        ).fetchone()[0]
        if not latest_date:
            conn.close()
            return None, "行情表中无数据"

        # 获取所有股票的最新行情
        rows = conn.execute(f"""
            SELECT a.symbol, a.date, a.open, a.close, a.high, a.low, a.volume
            FROM market_klines a
            INNER JOIN (
                SELECT symbol, MAX(date) as max_date
                FROM market_klines
                GROUP BY symbol
            ) b ON a.symbol = b.symbol AND a.date = b.max_date
            ORDER BY a.volume DESC
        """).fetchall()

        # 计算N天前的日期（DB中格式为YYYYMMDD，无分隔符）
        from datetime import datetime, timedelta
        dt = datetime.strptime(str(latest_date), "%Y%m%d")
        cutoff = (dt - timedelta(days=days)).strftime("%Y%m%d")

        # 获取近期K线做技术分析
        recent = {}
        for r in conn.execute(f"""
            SELECT symbol, date, close, volume
            FROM market_klines
            WHERE date >= '{cutoff}'
            ORDER BY symbol, date
        """).fetchall():
            sym = r[0]
            if sym not in recent:
                recent[sym] = []
            recent[sym].append({
                "date": r[1], "close": r[2], "volume": r[3]
            })

        conn.close()

        stocks = []
        for r in rows:
            sym = r[0]
            stock = {
                "symbol": sym,
                "date": r[1],
                "open": r[2],
                "close": r[3],
                "high": r[4],
                "low": r[5],
                "volume": r[6],
            }
            # 附上近期K线
            stock["klines"] = recent.get(sym, [])
            stocks.append(stock)

        return stocks, f"查到 {len(stocks)} 只股票的最新行情"
    except Exception as e:
        return None, f"查询行情失败: {e}"


def query_market_sentiment(db_path: str):
    """查询真实市场情绪数据"""
    if not os.path.exists(db_path):
        return None, "数据库不存在"
    import sqlite3
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM market_sentiment ORDER BY date DESC LIMIT 2"
        ).fetchall()
        conn.close()
        if rows:
            return [dict(r) for r in rows], f"查到 {len(rows)} 条情绪数据"
        return None, "情绪表为空（需先运行 fetch_sentiment_full.py）"
    except Exception as e:
        return None, f"查询情绪数据失败: {e}"


def query_macro_data(db_path: str):
    """查询真实宏观数据"""
    if not os.path.exists(db_path):
        return None, "数据库不存在"
    import sqlite3
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM macro_indicators ORDER BY date DESC LIMIT 10"
        ).fetchall()
        conn.close()
        if rows:
            return [dict(r) for r in rows], f"查到 {len(rows)} 条宏观数据"
        return None, "宏观表为空（需先运行 fetch_macro_data.py）"
    except Exception as e:
        return None, f"查询宏观数据失败: {e}"


def fetch_realtime_market_data():
    """
    使用腾讯实时行情API获取实时行情（qt.gtimg.cn）
    此API比AKShare更稳定，用于补充数据库数据
    """
    # 指数代码（腾讯格式）
    indices = {
        "上证指数": "sh000001",
        "深证成指": "sz399001",
        "创业板指": "sz399006",
        "恒生指数": "hkHSI",
    }
    results = []
    for name, code in indices.items():
        try:
            # 腾讯实时行情API — qt.gtimg.cn 比 web.ifzq.gtimg.cn 更稳定
            url = f"http://qt.gtimg.cn/q={code}"
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "*/*",
                "Referer": "http://finance.qq.com/"
            })
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read().decode("gbk")
                # 格式: v_sh000001="1~上证指数~...~当前价~..."
                if "=" not in raw:
                    continue
                content = raw.split("=", 1)[1].strip().strip('"').strip("'")
                if not content:
                    continue
                parts = content.split("~")
                if len(parts) < 38:
                    continue
                results.append({
                    "name": name,
                    "code": code,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "open": float(parts[5]) if parts[5] else 0,
                    "close": float(parts[3]) if parts[3] else 0,
                    "high": float(parts[33]) if parts[33] else 0,
                    "low": float(parts[34]) if parts[34] else 0,
                    "volume": float(parts[6]) if parts[6] else 0,
                    "change_pct": float(parts[32]) if parts[32] else 0,
                })
        except Exception as e:
            pass  # 静默失败，不影响主流程

    return results


# ═══════════════════════════════════════════════════
# 分析层 — 基于真实数据做技术分析
# ═══════════════════════════════════════════════════

def analyze_technical_signals(stocks_data: list) -> list:
    """
    从真实行情数据中分析技术信号
    返回分析结果列表
    """
    signals = []
    for stock in stocks_data:
        klines = stock.get("klines", [])
        if len(klines) < 5:
            continue

        closes = [k["close"] for k in klines if k.get("close")]
        volumes = [k["volume"] for k in klines if k.get("volume")]

        if len(closes) < 5:
            continue

        # 1. 均线趋势判断（5日 vs 20日）
        ma5 = sum(closes[-5:]) / min(5, len(closes[-5:]))
        recent_close = closes[-1]
        old_close = closes[0]

        # 2. 成交量异动判断
        avg_vol = sum(volumes[:-1]) / max(1, len(volumes[:-1])) if len(volumes) > 1 else 0
        latest_vol = volumes[-1] if volumes else 0
        vol_ratio = latest_vol / max(avg_vol, 1) if avg_vol > 0 else 0

        change_pct = (recent_close - old_close) / max(old_close, 0.001) * 100

        signal = {
            "symbol": stock["symbol"],
            "close": recent_close,
            "volume_ratio": round(vol_ratio, 2),
            "change_pct": round(change_pct, 2),
        }

        # 上涨趋势 + 放量 → 看好信号
        if change_pct > 3 and vol_ratio > 1.5:
            signal["signal"] = "breakout"
            signal["strength"] = "strong"
        # 上涨但缩量 → 谨慎
        elif change_pct > 5 and vol_ratio < 0.8:
            signal["signal"] = "divergence"
            signal["strength"] = "weak"
        # 下跌放量 → 风险
        elif change_pct < -3 and vol_ratio > 1.5:
            signal["signal"] = "selloff"
            signal["strength"] = "risky"
        else:
            signal["signal"] = "neutral"
            signal["strength"] = "normal"

        signals.append(signal)

    return signals


# ═══════════════════════════════════════════════════
# 报告生成层
# ═══════════════════════════════════════════════════

def generate_real_hotspots(platform: str, signals: list, sentiment_data, macro_data, market_indices: list) -> list:
    """
    基于真实数据生成热点对象
    无真实数据时不构造假数据，用占位符标记
    """
    hotspots = []

    # ---- 1. 市场指数综述 ----
    if market_indices:
        index_names = [i["name"] for i in market_indices]
        index_prices = {i["name"]: i["close"] for i in market_indices}
        index_info = "、".join(index_names)
        hotspots.append(Hotspot(
            id=generate_hotspot_id(),
            name="市场指数概况",
            type="sector",
            discovery_time=datetime.now().isoformat(),
            source="腾讯财经API",
            confidence=0.85,
            impact_level="high",
            stocks=index_names,
            reason=f"基于腾讯财经实时API获取{index_info}最新行情",
            risk_note="指数数据仅供参考，不构成投资建议",
            tags=["市场概况", "指数"],
            is_opportunity=False,
            opportunity_note=""
        ))

    # ---- 2. 基于行情数据的热点 ----
    if signals:
        # 找出最强的突破信号
        strong_signals = [s for s in signals if s["signal"] == "breakout"]
        if strong_signals:
            top_stocks = [s["symbol"] for s in strong_signals[:3]]
            hotspots.append(Hotspot(
                id=generate_hotspot_id(),
                name="放量突破个股",
                type="stock",
                discovery_time=datetime.now().isoformat(),
                source="本地行情数据库分析",
                confidence=0.75,
                impact_level="medium",
                stocks=top_stocks,
                reason=f"基于本地market_klines数据技术分析：{', '.join(top_stocks)}近期出现放量上涨，成交额较均值放大",
                risk_note="放量突破后需关注持续性，谨防假突破",
                tags=["技术分析", "放量突破"],
                is_opportunity=True,
                opportunity_note="关注回调确认后的入场机会"
            ))

        # 找出风险信号
        risky = [s for s in signals if s["signal"] == "selloff"]
        if risky:
            top_risky = [s["symbol"] for s in risky[:3]]
            hotspots.append(Hotspot(
                id=generate_hotspot_id(),
                name="放量下跌注意",
                type="stock",
                discovery_time=datetime.now().isoformat(),
                source="本地行情数据库分析",
                confidence=0.70,
                impact_level="medium",
                stocks=top_risky,
                reason=f"技术分析显示{', '.join(top_risky)}近期放量下跌，需警惕",
                risk_note="放量下跌可能是下跌中继，暂不建议抄底",
                tags=["风险提示", "技术分析"],
                is_opportunity=False,
                opportunity_note=""
            ))

    # ---- 3. 市场情绪 ----
    if sentiment_data:
        latest = sentiment_data[0]
        sentiment_score = latest.get("sentiment_score", None)
        sentiment_label = latest.get("sentiment_label", "暂无数据")
        up_ratio = latest.get("up_ratio", 0)
        if sentiment_score is not None:
            hotspots.append(Hotspot(
                id=generate_hotspot_id(),
                name=f"市场情绪：{sentiment_label}",
                type="theme",
                discovery_time=datetime.now().isoformat(),
                source="本地情绪数据库",
                confidence=round(sentiment_score / 100, 2) if sentiment_score > 0 else 0.5,
                impact_level="high",
                stocks=[],
                reason=f"情绪评分{sentiment_score}分，上涨占比{up_ratio:.1%}。基于market_sentiment表数据",
                risk_note="情绪数据为市场整体参考，个股需独立分析",
                tags=["市场情绪", sentiment_label],
                is_opportunity=False,
                opportunity_note=""
            ))

    # ---- 4. 宏观指标（中文名映射）----
    MACRO_CN = {
        "M2": "货币供应量M2", "CPI": "消费者物价指数", "PMI": "制造业PMI",
        "DXY": "美元指数", "VIX": "恐慌指数", "USDCNY": "人民币汇率",
        "SHIBOR": "银行间利率", "GDP": "国内生产总值", "PPI": "工业生产者出厂价格",
        "RMB": "人民币汇率指数", "FX_RESERVE": "外汇储备",
    }
    if macro_data:
        cn_names = []
        cn_values = []
        for m in macro_data:
            en = m.get("indicator_name", "")
            cn = MACRO_CN.get(en, en)
            val = m.get("value", "")
            cn_names.append(cn)
            cn_values.append(f"{cn}={val}")
        if cn_names:
            info = "、".join(cn_values[:5])
            display_names = "、".join(cn_names[:3])
            hotspots.append(Hotspot(
                id=generate_hotspot_id(),
                name=f"宏观指标：{display_names}",
                type="theme",
                discovery_time=datetime.now().isoformat(),
                source="本地宏观数据库",
                confidence=0.80,
                impact_level="medium",
                stocks=[],
                reason=f"宏观数据：{info}",
                risk_note="宏观数据具有滞后性，需结合最新政策判断",
                tags=["宏观", "经济指标"],
                is_opportunity=False,
                opportunity_note=""
            ))

    return hotspots


def generate_real_opportunities(platform: str) -> list:
    """
    基于真实数据生成机会对象。
    当前阶段：如果有真实数据就分析，没有就输出占位模板不做假。
    """
    opportunities = []

    db_path = get_db_path(platform)
    stocks_data, msg = query_market_klines(db_path)
    sentiment_data, _ = query_market_sentiment(db_path)
    macro_data, _ = query_macro_data(db_path)
    market_indices = fetch_realtime_market_data()

    if not stocks_data and not sentiment_data and not macro_data and not market_indices:
        # 所有数据源都为空：输出占位符，不做假数据
        print(f"[{datetime.now()}] ⚠️ 所有数据源均为空，输出占位符报告")
        return opportunities, "暂无数据"

    # 技术分析
    signals = analyze_technical_signals(stocks_data) if stocks_data else []
    print(f"[{datetime.now()}] 技术信号分析完成: {len(signals)} 个信号")

    # 从技术信号中提取机会
    strong_signals = [s for s in signals if s["signal"] == "breakout"]

    if strong_signals:
        for i, sig in enumerate(strong_signals[:3]):
            time_frame = "short" if sig["volume_ratio"] > 2.0 else "medium"
            opp = Opportunity(
                id=generate_opportunity_id(),
                name=f"技术突破机会",
                type="breakout",
                time_frame=time_frame,
                stocks=[sig["symbol"]],
                reason=f"基于DB行情数据分析：{sig['symbol']}近期涨幅{sig['change_pct']:.1f}%，成交量放大{sig['volume_ratio']:.1f}倍，呈现技术突破形态",
                confidence=0.70,
                expected_return="[待结合基本面进一步分析]",
                time_horizon="短期关注" if time_frame == "short" else "中期跟踪",
                risk_level="medium",
                entry_suggestion=f"[待补充具体入场价，当前收盘价{sig['close']}]",
                tags=["技术突破", "放量"]
            )
            opportunities.append(opp)

    return opportunities, f"基于{len(stocks_data or [])}只股票行情、{len(sentiment_data or [])}条情绪、{len(macro_data or [])}条宏观数据生成"


# ═══════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════

def run_daily_mining(platform: str):
    """执行每日机会挖掘"""
    print(f"[{datetime.now()}] 开始 {platform} 每日机会挖掘...")
    
    # 初始化成长性追踪器
    tracker = GrowthTracker("opportunity_miner")
    
    # 获取上次行动建议
    last_actions = tracker.get_next_actions()
    if last_actions:
        print(f"\n📋 上次挖掘建议：")
        for action in last_actions[:3]:
            print(f"  - {action}")

    identity = get_identity(platform)
    nickname = get_nickname(platform)

    engine = OpportunityEngine(platform)

    # 获取真实数据和信号
    db_path = get_db_path(platform)
    stocks_data, stocks_msg = query_market_klines(db_path)
    sentiment_data, sentiment_msg = query_market_sentiment(db_path)
    macro_data, macro_msg = query_macro_data(db_path)
    market_indices = fetch_realtime_market_data()

    print(f"[{datetime.now()}] 行情: {stocks_msg}")
    print(f"[{datetime.now()}] 情绪: {sentiment_msg}")
    print(f"[{datetime.now()}] 宏观: {macro_msg}")
    print(f"[{datetime.now()}] 腾讯API指数: {len(market_indices)} 条")

    # 生成热点（从真实数据）
    signals = analyze_technical_signals(stocks_data) if stocks_data else []
    hotspots = generate_real_hotspots(platform, signals, sentiment_data, macro_data, market_indices)

    for h in hotspots:
        engine.add_hotspot(h)

    # 生成机会（从真实数据）
    opportunities, data_source = generate_real_opportunities(platform)
    for o in opportunities:
        engine.add_opportunity(o)

    # 生成摘要
    summary = engine.generate_summary()
    print(f"[{datetime.now()}] 摘要: {summary}")

    # 保存数据
    storage = OpportunityStorage(platform)
    daily_data = DailyData(
        date=get_current_date(),
        platform=platform,
        role=nickname,
        hotspots=engine.hotspots,
        opportunities=engine.opportunities,
        summary=summary
    )
    storage.save_daily(daily_data)

    # 如果有真实机会，添加到自选股
    if opportunities:
        add_to_watchlist(engine.opportunities)

    # 生成报告
    # 根据平台选择日报模板：小马用HermesDailyReporter，小龙用OpportunityReporter
    if platform == "hermes":
        reporter = HermesDailyReporter()
        report = reporter.generate_daily_report(daily_data)
    else:
        reporter = OpportunityReporter()
        report = reporter.generate_daily_report(daily_data)

    # 输出报告
    print("\n" + "=" * 50)
    print(report)
    print("=" * 50)

    print(f"[{datetime.now()}] {platform} 每日挖掘完成（数据来源: {data_source}）")
    
    # 记录成长追踪
    discoveries = []
    if hotspots:
        discoveries.append(f"发现{len(hotspots)}个热点")
    if opportunities:
        discoveries.append(f"发现{len(opportunities)}个投资机会")
    
    tracker.record_execution(
        status="success" if opportunities else "partial",
        summary=f"{platform}每日挖掘完成，发现{len(hotspots)}个热点、{len(opportunities)}个机会",
        discoveries=discoveries,
        improvements=[f"数据来源: {data_source}"],
        metrics={
            "hotspots_count": len(hotspots),
            "opportunities_count": len(opportunities),
            "data_sources": len([s for s in [stocks_msg, sentiment_msg, macro_msg] if "成功" in s])
        },
        next_actions=["继续优化热点识别逻辑", "关注数据源稳定性"] if not opportunities else ["跟踪已发现的机会", "验证机会有效性"]
    )
    
    return report


def run_weekly_report(platform: str):
    """生成每周深度报告"""
    print(f"[{datetime.now()}] 开始 {platform} 周报生成...")

    identity = get_identity(platform)
    nickname = get_nickname(platform)

    storage = OpportunityStorage(platform)
    week_data = []

    today = datetime.now()
    start_of_week = today - timedelta(days=today.weekday())

    for i in range(7):
        date = (start_of_week + timedelta(days=i)).strftime("%Y-%m-%d")
        daily = storage.load_daily(date)
        if daily:
            week_data.append(daily)

    # 汇总热点和机会
    all_hotspots = []
    all_opportunities = []
    for daily in week_data:
        all_hotspots.extend(daily.hotspots)
        all_opportunities.extend(daily.opportunities)

    # ═══════════════════════════════════════════════════
    # 小马专属：生成历史复盘数据
    # ═══════════════════════════════════════════════════
    # 目的：支撑小马周报的第六节（历史热点复盘）和第七节（信号复盘追踪）
    # 数据范围：上周热点 + 本月热点 + 历史信号
    # 仅在小马平台(hermes)生成，小龙平台忽略
    historical_review = {}
    signal_performance = []
    if platform == "hermes":
        # ─── 获取上周热点（上上周的数据，用于复盘验证）───
        # 例如：本周是W20，则加载W18的数据（两周前的整周）
        two_weeks_ago_start = start_of_week - timedelta(days=14)
        last_week_hotspots = []
        for i in range(7):
            date = (two_weeks_ago_start + timedelta(days=i)).strftime("%Y-%m-%d")
            daily = storage.load_daily(date)
            if daily:
                # 取每个交易日的前3个热点
                for h in daily.hotspots[:3]:
                    last_week_hotspots.append({
                        "name": h.name,
                        "confidence": h.confidence,
                        "verified": False,  # 待后续验证是否成真
                        "signal_given": None,  # 如当时有信号则记录
                        "result": "待跟踪"  # 复盘结果
                    })
        historical_review['last_week'] = last_week_hotspots[:5]

        # ─── 获取本月热点（用于月度复盘）───
        # 遍历本月1日到今天的每日数据
        this_month_start = today.replace(day=1).strftime("%Y-%m-%d")
        this_month_hotspots = []
        current = datetime.now().replace(day=1)
        for i in range(31):
            date = (current + timedelta(days=i)).strftime("%Y-%m-%d")
            if date > today.strftime("%Y-%m-%d"):
                break
            daily = storage.load_daily(date)
            if daily:
                # 取每个交易日的Top2热点
                for h in daily.hotspots[:2]:
                    this_month_hotspots.append({
                        "name": h.name,
                        "confidence": h.confidence,
                        "verified": False,
                        "signal_given": None,
                        "result": "待跟踪"
                    })
        historical_review['last_month'] = this_month_hotspots[:5]

        # ─── 从历史机会中提取有信号的数据用于复盘追踪 ───
        # 筛选标签中包含 'signal' 的机会，作为交易信号记录
        for daily in week_data:
            for opp in daily.opportunities:
                if opp.tags and 'signal' in opp.tags:
                    signal_performance.append({
                        "stock": opp.stocks[0] if opp.stocks else "未知",
                        "signal": opp.type,  # 信号类型如 breakout/undervalued 等
                        "buy_price": opp.entry_suggestion or "N/A",
                        "current_price": "[待获取]",  # 实际运行需对接实时行情
                        "profit": 0.0  # 实际运行需计算盈亏
                    })

    short_opps = [o for o in all_opportunities if o.time_frame == "short"]
    medium_opps = [o for o in all_opportunities if o.time_frame == "medium"]
    long_opps = [o for o in all_opportunities if o.time_frame == "long"]

    opportunity_analysis = []
    for opp in short_opps[:3]:
        opportunity_analysis.append({
            "sector": opp.name,
            "type": opp.type,
            "analysis": opp.reason,
            "expected_return": opp.expected_return or "[待分析]",
            "time_horizon": opp.time_horizon,
            "time_frame": "short"
        })
    for opp in medium_opps[:3]:
        opportunity_analysis.append({
            "sector": opp.name,
            "type": opp.type,
            "analysis": opp.reason,
            "expected_return": opp.expected_return or "[待分析]",
            "time_horizon": opp.time_horizon,
            "time_frame": "medium"
        })
    for opp in long_opps[:3]:
        opportunity_analysis.append({
            "sector": opp.name,
            "type": opp.type,
            "analysis": opp.reason,
            "expected_return": opp.expected_return or "[待分析]",
            "time_horizon": opp.time_horizon,
            "time_frame": "long"
        })

    weekly_report_obj = WeeklyReport(
        week=get_current_week(),
        platform=platform,
        role=nickname,
        overview="本周机会数据基于每日挖掘汇总",
        top_hotspots=all_hotspots[:5],
        opportunity_analysis=opportunity_analysis,
        risk_warnings=[
            "[待结合最新宏观数据补充风险提示]",
            "[待结合市场情绪数据补充具体风险]"
        ],
        next_week_outlook="[待结合下周经济数据和事件补充展望]",
        trading_signals=[],  # 本周信号，后续补充
        signal_performance=signal_performance,  # 小马专属：历史信号复盘
        historical_review=historical_review  # 小马专属：历史热点回顾
    )

    storage.save_weekly(weekly_report_obj)

    # 根据平台选择周报模板：小马用HermesWeeklyReporter，小龙用OpportunityReporter
    if platform == "hermes":
        reporter = HermesWeeklyReporter()
        report = reporter.generate_weekly_report(weekly_report_obj)
    else:
        reporter = OpportunityReporter()
        report = reporter.generate_weekly_report(weekly_report_obj)

    print("\n" + "=" * 60)
    print(report)
    print("=" * 60)

    print(f"[{datetime.now()}] {platform} 周报生成完成")
    return report


def add_to_watchlist(opportunities):
    """将机会标的添加到自选股"""
    print(f"[{datetime.now()}] 开始将机会标的添加到自选股...")
    symbols_to_add = []
    for opp in opportunities:
        for stock in opp.stocks:
            if not WatchlistManager.is_in_watchlist(stock):
                symbols_to_add.append({
                    "name": stock,
                    "type": "stock",
                    "code": ""
                })
    if symbols_to_add:
        added_count, messages = WatchlistManager.add_symbols(symbols_to_add)
        print(f"[{datetime.now()}] 自选股更新完成：新增 {added_count} 只标的")
        for msg in messages:
            print(f"  - {msg}")
    else:
        print(f"[{datetime.now()}] 没有新标的需要添加到自选股")


# ═══════════════════════════════════════════════════
# CLI入口
# ═══════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="热点与机会挖掘")
    parser.add_argument("--daily", action="store_true", help="执行每日挖掘")
    parser.add_argument("--weekly", action="store_true", help="执行周报生成")
    parser.add_argument("--platform", type=str, default="hermes",
                        choices=["hermes", "openclaw"],
                        help="平台（hermes=小马, openclaw=小龙）")

    args = parser.parse_args()

    if args.daily:
        run_daily_mining(args.platform)
    elif args.weekly:
        run_weekly_report(args.platform)
    else:
        # 默认执行每日挖掘
        run_daily_mining(args.platform)
