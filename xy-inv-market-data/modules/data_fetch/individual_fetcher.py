#!/usr/bin/env python3
"""
个股基本面数据抓取器
新增日期：2026-06-18
负责人：🦞 小龙

职责（单一职责原则）：
1. 抓取个股估值数据（PE_TTM / PB / 总市值）—— 来自百度股市通
2. 抓取个股财务摘要（ROE / 资产负债率 / EPS / 净利同比）—— 来自同花顺
3. 写入 individual_indicators.db（Git 管理）
4. 不做任何分析或画像，画像在 stock-analysis 子技能做

数据源（已验证 2026-06-18）：
- stock_zh_valuation_baidu(symbol, indicator) → PE/PB/总市值
- stock_financial_abstract_new_ths(symbol) → ROE/资产负债率/EPS 等

📋 配套说明：docs/data_sources/individual_indicators.md
"""

import os
import sys
import sqlite3
import time
from datetime import datetime, date
from typing import Dict, List, Optional

# 路径配置
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

import akshare as ak

# 单独建 DB（不污染主库）
DATA_DIR = os.path.join(SKILL_DIR, "data")
INDIVIDUAL_DB = os.path.join(DATA_DIR, "individual_indicators.db")


def get_individual_db():
    """获取个股基本面数据库连接（自动建表）"""
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(INDIVIDUAL_DB)
    conn.row_factory = sqlite3.Row

    # 个股估值表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS individual_indicators (
            symbol TEXT NOT NULL,
            date TEXT NOT NULL,
            pe_ttm REAL,
            pb REAL,
            market_cap REAL,
            price REAL,
            nav REAL,
            nav_change_30d REAL,
            nav_change_60d REAL,
            nav_change_90d REAL,
            price_change_30d REAL,
            price_change_60d REAL,
            fetch_date TEXT,
            PRIMARY KEY (symbol, date)
        )
    """)

    # 财务摘要表
    conn.execute("""
        CREATE TABLE IF NOT EXISTS financial_indicators (
            symbol TEXT NOT NULL,
            report_date TEXT NOT NULL,
            metric_name TEXT NOT NULL,
            value REAL,
            single REAL,
            yoy REAL,
            mom REAL,
            fetch_date TEXT,
            PRIMARY KEY (symbol, report_date, metric_name)
        )
    """)

    conn.commit()
    return conn


def fetch_valuation(symbol: str) -> Optional[Dict]:
    """
    拉取单只标的的估值数据（PE/PB/总市值）
    A股数据源：百度股市通 stock_zh_valuation_baidu
    港股数据源：东方财富 stock_hk_financial_indicator_em（返回单条快照）
    ETF数据源：AKShare fund_etf_fund_info_em（返回净值日期序列）
    美股数据源：AKShare stock_us_daily（无 PE/PB，只有价格）
    """
    result = {"symbol": symbol, "fetch_date": date.today().isoformat()}

    # 判断类型
    is_hk = symbol.endswith(".HK") or (len(symbol) == 5 and symbol.startswith("0"))
    is_us = symbol.endswith(".US") or symbol.isupper() and len(symbol) <= 5
    # A股 ETF 代码以以下开头：1（深市）、5（沪市）、15/16/18 开头也可能是 ETF
    # 准确判断需要从接口查。A股个股代码有明确范围：6沪市/0/3深市
    # 实用判断：如果是 6 位数字且不是 .SH/.SZ 后缀，先试个股接口，失败再 ETF
    is_etf = False  # 初始为 false，靠试错判断

    if is_us:
        return _fetch_us_valuation(symbol)

    if is_hk:
        code = symbol.split('.')[0]
        # 港股先试 stock_hk_financial_indicator_em（个股）
        try:
            df = ak.stock_hk_financial_indicator_em(symbol=code)
            if df is not None and not df.empty:
                row = df.iloc[0]
                pe_val = row.get("市盈率")
                if pe_val is not None and pe_val != "":
                    result["pe_ttm"] = float(pe_val)
                pb_val = row.get("市净率")
                if pb_val is not None and pb_val != "":
                    result["pb"] = float(pb_val)
                mcap = row.get("总市值(港元)")
                if mcap is not None and mcap != "":
                    result["market_cap"] = round(float(mcap) * 0.93 / 1e8, 2)
                return result if any(v for k, v in result.items() if k not in ("symbol", "fetch_date")) else None
        except Exception as e:
            print(f"⚠️  {symbol} 港股估值接口1失败: {type(e).__name__}: {str(e)[:60]}")
        # fallback: 港股 ETF 走 stock_hk_daily（日线）
        # 注意：akshare stock_hk_daily 内部会在列名解析时失败（KeyError: 'date'），
        # 故用 try-except 包裹最外层，防止 akshare 内部 bug 炸掉整个函数
        try:
            df = ak.stock_hk_daily(symbol=code)
            if df is not None and not df.empty:
                latest = df.iloc[-1]
                close_col = "close" if "close" in df.columns else df.columns[-1]
                close = float(latest[close_col])
                result["price"] = close
                if len(df) >= 30:
                    p30_col = "close" if "close" in df.columns else df.columns[-1]
                    p30 = float(df.iloc[-30][p30_col])
                    result["price_change_30d"] = (close - p30) / p30 * 100
                if len(df) >= 60:
                    p60_col = "close" if "close" in df.columns else df.columns[-1]
                    p60 = float(df.iloc[-60][p60_col])
                    result["price_change_60d"] = (close - p60) / p60 * 100
        except Exception as e:
            print(f"⚠️  {symbol} 港股日线接口失败（跳过）: {type(e).__name__}: {str(e)[:80]}")
        return result if any(v for k, v in result.items() if k not in ("symbol", "fetch_date")) else None

    # A股走百度
    metrics = {
        "pe_ttm": "市盈率(TTM)",
        "pb": "市净率",
        "market_cap": "总市值",
    }

    for key, indicator in metrics.items():
        try:
            df = ak.stock_zh_valuation_baidu(symbol=symbol, indicator=indicator)
            if df is not None and not df.empty:
                latest = df.iloc[-1]
                result[key] = float(latest["value"])
        except Exception as e:
            print(f"⚠️  {symbol} {indicator} 拉取失败: {type(e).__name__}: {str(e)[:80]}")
            result[key] = None
        time.sleep(0.5)  # 限流保护

    # 如果百度的三个指标都是 None，可能是 ETF，试一下 ETF 接口
    if all(result.get(k) is None for k in ("pe_ttm", "pb", "market_cap")) and symbol.isdigit() and len(symbol) == 6:
        print(f"🔄 {symbol} 个股接口返回空，尝试 ETF 接口...")
        etf_result = _fetch_etf_valuation(symbol)
        if etf_result is not None:
            return etf_result

    return result if any(v for k, v in result.items() if k != "symbol" and k != "fetch_date") else None


def save_valuation(records: List[Dict]):
    """保存估值数据到 DB"""
    if not records:
        return
    conn = get_individual_db()
    for r in records:
        if not r:
            continue
        # 取最新值
        latest_date = date.today().isoformat()
        conn.execute("""
            INSERT OR REPLACE INTO individual_indicators 
            (symbol, date, pe_ttm, pb, market_cap, price, nav,
             nav_change_30d, nav_change_60d, nav_change_90d,
             price_change_30d, price_change_60d, fetch_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r["symbol"], latest_date,
            r.get("pe_ttm"), r.get("pb"), r.get("market_cap"),
            r.get("price"), r.get("nav"),
            r.get("nav_change_30d"), r.get("nav_change_60d"), r.get("nav_change_90d"),
            r.get("price_change_30d"), r.get("price_change_60d"),
            r["fetch_date"]
        ))
    conn.commit()
    conn.close()
    print(f"✅ 已保存 {len(records)} 条估值数据")


def _fetch_etf_valuation(symbol: str) -> Optional[Dict]:
    """
    ETF 估值拉取（无 PE/PB，返回最新单位净值）
    """
    try:
        df = ak.fund_etf_fund_info_em(fund=symbol)
        if df is None or df.empty:
            return None
        latest = df.iloc[-1]
        latest_nav = float(latest["单位净值"])
        # 30/60/90 天前净值
        result = {
            "symbol": symbol,
            "fetch_date": date.today().isoformat(),
            "pe_ttm": None,
            "pb": None,
            "market_cap": None,
            "nav": latest_nav,  # 最新净值
        }
        if len(df) >= 30:
            nav_30 = float(df.iloc[-30]["单位净值"])
            result["nav_change_30d"] = (latest_nav - nav_30) / nav_30 * 100  # 百分数
        if len(df) >= 60:
            nav_60 = float(df.iloc[-60]["单位净值"])
            result["nav_change_60d"] = (latest_nav - nav_60) / nav_60 * 100
        if len(df) >= 90:
            nav_90 = float(df.iloc[-90]["单位净值"])
            result["nav_change_90d"] = (latest_nav - nav_90) / nav_90 * 100
        return result
    except Exception as e:
        print(f"⚠️  ETF {symbol} 拉取失败: {type(e).__name__}: {str(e)[:80]}")
        return None


def _fetch_us_valuation(symbol: str) -> Optional[Dict]:
    """
    美股估值拉取（无 PE/PB，返回最新收盘价）
    """
    code = symbol.split(".")[0]
    try:
        df = ak.stock_us_daily(symbol=code)
        if df is None or df.empty:
            return None
        latest = df.iloc[-1]
        close = float(latest["close"])
        result = {
            "symbol": symbol,
            "fetch_date": date.today().isoformat(),
            "pe_ttm": None,
            "pb": None,
            "market_cap": None,
            "price": close,
        }
        if len(df) >= 30:
            close_30 = float(df.iloc[-30]["close"])
            result["price_change_30d"] = (close - close_30) / close_30 * 100
        if len(df) >= 60:
            close_60 = float(df.iloc[-60]["close"])
            result["price_change_60d"] = (close - close_60) / close_60 * 100
        return result
    except Exception as e:
        print(f"⚠️  美股 {symbol} 拉取失败: {type(e).__name__}: {str(e)[:80]}")
        return None


def fetch_financial(symbol: str) -> List[Dict]:
    """
    拉取单只标的的财务摘要指标
    A股数据源：同花顺 stock_financial_abstract_new_ths（多年多季）
    港股数据源：东方财富 stock_hk_financial_indicator_em（单条快照，需报造为单期记录）
    返回：[{symbol, report_date, metric_name, value, single, yoy, mom, fetch_date}]
    """
    # 判断是否港股
    is_hk = symbol.endswith(".HK") or (len(symbol) == 5 and symbol.startswith("0"))

    if is_hk:
        return _fetch_hk_financial(symbol)

    try:
        df = ak.stock_financial_abstract_new_ths(symbol=symbol)
        if df is None or df.empty:
            return []
        records = []
        fetch_date = date.today().isoformat()
        for _, row in df.iterrows():
            try:
                value = float(row["value"]) if row["value"] not in (None, "") else None
            except (ValueError, TypeError):
                value = None
            records.append({
                "symbol": symbol,
                "report_date": row["report_date"],
                "metric_name": row["metric_name"],
                "value": value,
                "single": row.get("single"),
                "yoy": row.get("yoy"),
                "mom": row.get("mom"),
                "fetch_date": fetch_date,
            })
        return records
    except Exception as e:
        print(f"⚠️  {symbol} 财务指标拉取失败: {type(e).__name__}: {str(e)[:80]}")
        return []


def _fetch_hk_financial(symbol: str) -> List[Dict]:
    """
    港股财务指标拉取（单条快照）
    返回格式与 A股一致（但只有一个报告期：今天）
    """
    try:
        code = symbol.split('.')[0]
        df = ak.stock_hk_financial_indicator_em(symbol=code)
        if df is None or df.empty:
            return []
        row = df.iloc[0]
        today = date.today().isoformat()

        # 映射：港股字段 → 同花顺风格的指标名
        # 这样 stock_profile 的财务读取逻辑不用改
        hk_to_ths_mapping = {
            "股东权益回报率(%)": "index_weighted_avg_roe",   # ROE
            "净利润": "parent_holder_net_profit",            # 归母净利润
            "销售净利率(%)": "sale_net_interest_ratio",       # 净利率
        }

        records = []
        for hk_field, ths_metric in hk_to_ths_mapping.items():
            v = row.get(hk_field)
            if v is not None and v != "":
                try:
                    value = float(v)
                    # ROE 港股返回已是百分数（如 5.09），与 A股一致
                    records.append({
                        "symbol": symbol,
                        "report_date": today,
                        "metric_name": ths_metric,
                        "value": value,
                        "single": None,
                        "yoy": None,
                        "mom": None,
                        "fetch_date": today,
                    })
                except (ValueError, TypeError):
                    pass

        # 股息率单独存（用于后续画像表）
        dv = row.get("股息率TTM(%)")
        if dv is not None and dv != "":
            try:
                records.append({
                    "symbol": symbol,
                    "report_date": today,
                    "metric_name": "dividend_yield",
                    "value": float(dv),
                    "single": None,
                    "yoy": None,
                    "mom": None,
                    "fetch_date": today,
                })
            except (ValueError, TypeError):
                pass

        return records
    except Exception as e:
        print(f"⚠️  {symbol} 港股财务拉取失败: {type(e).__name__}: {str(e)[:80]}")
        return []


def save_financial(records: List[Dict]):
    """保存财务指标到 DB"""
    if not records:
        return
    conn = get_individual_db()
    for r in records:
        conn.execute("""
            INSERT OR REPLACE INTO financial_indicators
            (symbol, report_date, metric_name, value, single, yoy, mom, fetch_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (r["symbol"], r["report_date"], r["metric_name"],
              r["value"], r["single"], r["yoy"], r["mom"], r["fetch_date"]))
    conn.commit()
    conn.close()
    print(f"✅ 已保存 {len(records)} 条财务指标")


def fetch_all(symbol: str) -> Dict:
    """拉取单只标的的全部基本面数据"""
    print(f"\n📊 拉取 {symbol} 基本面数据...")

    # 1. 估值
    valuation = fetch_valuation(symbol)
    if valuation:
        save_valuation([valuation])
        print(f"   估值: PE={valuation.get('pe_ttm')} PB={valuation.get('pb')} 市值={valuation.get('market_cap')}")

    # 2. 财务指标
    financial = fetch_financial(symbol)
    if financial:
        save_financial(financial)
        # 提取关键指标
        latest_date = max(r["report_date"] for r in financial)
        key_metrics = ["index_full_diluted_roe", "index_weighted_avg_roe",
                       "assets_debt_ratio", "basic_eps"]
        for m in key_metrics:
            for r in financial:
                if r["metric_name"] == m and r["report_date"] == latest_date:
                    print(f"   {m} ({latest_date}): {r['value']}")

    return {"valuation": valuation, "financial_count": len(financial)}


if __name__ == "__main__":
    # 测试：用招商银行 600036
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "600036"
    result = fetch_all(target)
    print(f"\n🎯 完成: {result}")
