# ⚠️ 已废弃 - 2026-06-25
# 废弃原因：与 xy-inv-tools/modules/scripts/scan_technical_indicators.py 功能完全重复
# 职责归一：扫描MA金叉/死叉、突破、异动volume等信号
# 引用规范：其他技能需要时引用 xy-inv-tools/modules/scripts/scan_technical_indicators.py
# 修改人：[xl]小龙
# ========================================
# ORIGINAL_FILENAME: technical_scanner.py
# MIGRATED_AT: 2026-06-07
# ========================================

# -*- coding: utf-8 -*-
"""
技术面机会扫描脚本
功能：扫描MA金叉/死叉、突破、异动volume等信号
依赖：market_klines表（已有数据）

创建时间：2026-06-05
创建人：[xm]小马
"""

import sqlite3
from datetime import datetime, timedelta

DB_PATH = "skills/xy-inv-market-data/data/hermes/investment_brain.db"

def compute_ma(conn, symbol, days):
    """计算MA均值"""
    rows = conn.execute('''
        SELECT close FROM market_klines
        WHERE symbol = ?
        ORDER BY date DESC
        LIMIT ?
    ''', (symbol, days)).fetchall()
    if len(rows) < days:
        return None
    return sum(r[0] for r in rows) / days

def get_recent_klines(conn, symbol, n=60):
    """获取近n日K线"""
    return conn.execute('''
        SELECT date, open, high, low, close, volume
        FROM market_klines
        WHERE symbol = ?
        ORDER BY date DESC
        LIMIT ?
    ''', (symbol, n)).fetchall()

def analyze_stock(conn, symbol):
    """分析单只股票的技术信号"""
    klines = get_recent_klines(conn, symbol, 65)
    if len(klines) < 65:
        return None

    # K线数据（日期升序）
    klines = list(reversed(klines))
    closes = [k[4] for k in klines]
    volumes = [k[5] for k in klines]

    # MA计算
    ma20_today = sum(closes[-20:]) / 20
    ma20_yest  = sum(closes[-21:-1]) / 20
    ma60_today = sum(closes[-60:]) / 60
    ma60_yest  = sum(closes[-61:-1]) / 60

    latest = closes[-1]
    prev20 = closes[-2]
    prev_close = closes[-2]  # 昨天收盘

    # ==== 信号检测 ====

    signals = []

    # 1. 黄金交叉：MA20上穿MA60
    if ma20_yest <= ma60_yest and ma20_today > ma60_today:
        signals.append(("golden_cross", f"MA20({ma20_today:.3f})上穿MA60({ma60_today:.3f})", "看多"))

    # 2. 死亡交叉：MA20下穿MA60
    if ma20_yest >= ma60_yest and ma20_today < ma60_today:
        signals.append(("death_cross", f"MA20({ma20_today:.3f})下穿MA60({ma60_today:.3f})", "看空"))

    # 3. 均线多头排列：MA20>MA60，且两者都在上行
    ma20_3d = sum(closes[-23:-20]) / 20
    ma60_3d = sum(closes[-63:-60]) / 60
    if ma20_today > ma60_today and ma20_today > ma20_3d and ma60_today > ma60_3d:
        signals.append(("bullish_alignment", f"多头排列，MA20>{ma60_today:.3f}持续上行", "看多"))

    # 4. 价格突破MA20（3日内曾跌破，今日重新站上）
    ma20_3days_ago = sum(closes[-23:-3]) / 20
    if latest > ma20_today and ma20_3days_ago < ma20_today:
        signals.append(("break_above_ma20", f"突破MA20({ma20_today:.3f})", "看多"))

    # 5. 异动成交量：今日成交量超过近20日均量2倍
    vol_avg20 = sum(volumes[-21:-1]) / 20
    vol_today = volumes[-1]
    if vol_today > vol_avg20 * 2 and vol_avg20 > 0:
        signals.append(("volume_surge", f"量能异动，今日{vol_today/1e4:.0f}万 vs 均量{vol_avg20/1e4:.0f}万(2倍+)",
                        "需确认方向"))

    # 6. 连续上涨：最近5日累计涨幅>10%
    gain_5d = (closes[-1] - closes[-6]) / closes[-6] * 100 if len(closes) >= 6 else 0
    if gain_5d > 10:
        signals.append(("strong_momentum", f"5日累计涨幅{gain_5d:.1f}%，强势动量", "注意回调"))

    # 7. 接近近期高点（3%以内）
    high_60d = max(closes[-60:])
    if latest >= high_60d * 0.97:
        signals.append(("near_high", f"接近60日高点{high_60d:.3f}，现价{latest:.3f}", "关注突破"))

    # 8. 连续下跌后反弹：MA20仍在下行但价格反弹
    if ma20_today < ma20_yest and latest > ma20_today and ma20_3days_ago < ma20_today:
        signals.append(("rebound_from_ma20", f"价格反弹至MA20({ma20_today:.3f})，均线仍在下行", "谨慎"))

    return {
        "symbol": symbol,
        "close": latest,
        "ma20": ma20_today,
        "ma60": ma60_today,
        "ma20_trend": "up" if ma20_today > ma20_yest else "down",
        "ma60_trend": "up" if ma60_today > ma60_yest else "down",
        "signals": signals,
        "date": klines[-1][0],
    }

def scan_all(conn):
    """扫描所有活跃标的"""
    stocks = conn.execute('''
        SELECT symbol, COUNT(*) as cnt
        FROM market_klines
        GROUP BY symbol
        HAVING cnt >= 65 AND MAX(date) = '20260604'
        ORDER BY cnt DESC
    ''').fetchall()

    results = []
    for sym, cnt in stocks:
        r = analyze_stock(conn, sym)
        if r and r["signals"]:
            results.append(r)

    # 按信号强度排序（优先金叉/死叉）
    def signal_priority(s):
        for sig in s["signals"]:
            if sig[0] in ("golden_cross", "death_cross"):
                return 0
        return 1

    results.sort(key=signal_priority)
    return results

def main():
    conn = sqlite3.connect(DB_PATH)
    results = scan_all(conn)

    print(f"\n{'='*60}")
    print(f"📊 技术面机会扫描 · {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*60}")
    print(f"扫描范围：27只活跃标的（含ETF/港股）")
    print(f"发现信号：{len(results)}只\n")

    for r in results:
        print(f"【{r['symbol']}】现价{r['close']:.3f} | MA20={r['ma20']:.3f} MA60={r['ma60']:.3f}")
        for sig in r["signals"]:
            emoji = "🔴" if sig[2] == "看空" else ("🟢" if sig[2] == "看多" else "🟡")
            print(f"  {emoji} {sig[2]}: {sig[1]}")
        print()

    return results

if __name__ == "__main__":
    main()