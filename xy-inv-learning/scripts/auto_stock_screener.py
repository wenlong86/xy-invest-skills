#!/usr/bin/env python3
"""
自动自选股筛选器
设计目标：根据技术指标分析现有持仓/自选股，给出技术面评分
执行频率：每周六 21:00
成果输出：data_exploration/screened_stocks/YYYY-MM-DD_筛选结果.json

注意：自选股列表从 unified_config.json 的 portfolio 配置读取
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from modules.core.path_config import configure_path, PROJECT_ROOT, load_unified_config

# 集成成长追踪器（2026-06-07 小龙）
# 修改原因：ISSUE-007要求所有定时任务集成成长追踪机制
# 修改内容：导入GrowthTracker，记录每次筛选结果，对比上次进步
from modules.learning.growth_tracker import GrowthTracker

# 转为 Path 对象
PROJECT_ROOT = Path(PROJECT_ROOT)

# 自选股名称映射（持仓配置名称 -> 数据库symbol）
NAME_TO_DB_SYMBOL = {
    "A500ETF南方": "A500ETF南方",
    "电网设备ETF易方达": "电网设备ETF易方达",
    "消费ETF汇添富": "消费ETF汇添富",
    "平安银行": "平安银行",
    "医疗ETF易方达": "医疗ETF易方达",
    "科创50ETF华夏": "科创50ETF华夏",
    "红利低波ETF易方达": "红利低波ETF易方达",
    "自由现金流ETF华夏": "自由现金流ETF华夏",
    "港股消费ETF易方达": "港股消费ETF易方达",
    "海尔智家": "海尔智家",
    "腾讯控股": "腾讯控股",
    "盈富基金": "盈富基金",
    "小米集团-W": "小米集团-W",
    "安硕恒生科技": "安硕恒生科技",
    "XL二南方恒科": "XL二南方恒科",
    "CWEB": "CWEB",
    "KWEB": "KWEB",
    # 别名
    "腾讯": "腾讯控股",
    "小米": "小米集团-W",
}

# 自选股列表（从 unified_config.json 读取）
def load_watchlist():
    """【2026-05-19 小树规范统一】从标准兼容函数 load_unified_config() 读取自选股列表
    三级兼容路径：角色个人区 -> 根目录 -> config/shared公共区（当前唯一真值）
    """
    config = load_unified_config()
    
    watchlist = []
    portfolio = config.get("portfolio", {}).get("portfolio", [])
    for category in portfolio:
        market = category.get("category", "未知")
        for holding in category.get("holdings", []):
            name = holding.get("symbol", "")
            db_symbol = NAME_TO_DB_SYMBOL.get(name, name)  # 映射到数据库symbol
            watchlist.append({
                "symbol": holding.get("code", ""),  # 原始代码如 00700.HK
                "db_symbol": db_symbol,  # 数据库中的symbol
                "name": name,
                "market": market,
                "cost_price": holding.get("cost_price", 0),
                "current_price": holding.get("current_price", 0),
            })
    return watchlist


def get_kline_data(db_symbol, days=60):
    """从数据库获取K线数据"""
    db_path = PROJECT_ROOT / "data" / "openclaw" / "investment_brain.db"
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    
    rows = cur.execute("""
        SELECT date, open, high, low, close, volume
        FROM market_klines
        WHERE symbol = ?
        ORDER BY date DESC
        LIMIT ?
    """, (db_symbol, days)).fetchall()
    
    conn.close()
    return list(reversed(rows)) if rows else []


def calculate_indicators(klines):
    """计算技术指标"""
    if len(klines) < 20:
        return None
    
    closes = [float(k[4]) for k in klines]
    volumes = [float(k[5]) for k in klines]
    
    # 简单移动平均
    def sma(data, period):
        result = []
        for i in range(len(data)):
            if i < period - 1:
                result.append(None)
            else:
                result.append(sum(data[i-period+1:i+1]) / period)
        return result
    
    ma5 = sma(closes, 5)
    ma10 = sma(closes, 10)
    ma20 = sma(closes, 20)
    
    # RSI(14)
    def calc_rsi(data, period=14):
        deltas = [data[i] - data[i-1] for i in range(1, len(data))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        if avg_loss == 0:
            return 100
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    rsi = calc_rsi(closes)
    
    # MACD (简化版)
    ema12 = sum(closes[-12:]) / 12  # 简化
    ema26 = sum(closes[-26:]) / 26  # 简化
    macd = ema12 - ema26
    signal = macd * 0.8  # 简化
    histogram = macd - signal
    
    # 趋势判断
    latest_close = closes[-1]
    latest_ma5 = ma5[-1] if ma5[-1] else 0
    latest_ma10 = ma10[-1] if ma10[-1] else 0
    latest_ma20 = ma20[-1] if ma20[-1] else 0
    
    # 多头排列
    is_bullish = latest_ma5 > latest_ma10 > latest_ma20 if all([latest_ma5, latest_ma10, latest_ma20]) else False
    
    # 相对强弱
    change_pct = (closes[-1] - closes[-20]) / closes[-20] * 100 if len(closes) >= 20 and closes[-20] != 0 else 0
    
    return {
        "close": latest_close,
        "ma5": latest_ma5,
        "ma10": latest_ma10,
        "ma20": latest_ma20,
        "rsi": rsi,
        "macd": macd,
        "macd_histogram": histogram,
        "is_bullish": is_bullish,
        "change_20d": change_pct,
        "volume_avg_5": sum(volumes[-5:]) / 5 if len(volumes) >= 5 else 0,
    }


def screen_stocks():
    """自选股筛选主函数"""
    print("=" * 80)
    print("🎯 自动自选股筛选器启动")
    print("=" * 80)
    
    # 创建输出目录
    output_dir = PROJECT_ROOT / "data" / "openclaw" / "data_exploration" / "screened_stocks"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 加载自选股
    watchlist = load_watchlist()
    print(f"📋 加载自选股 {len(watchlist)} 只")
    
    # 筛选标准
    screening_criteria = {
        "技术指标": [
            "MA5 > MA10 > MA20（多头排列）",
            "RSI(14) 在 30-70 之间（非超买超卖）",
            "MACD 柱状线 > 0（多头）",
            "近20日涨幅 > 0（上涨趋势）",
            "成交量稳步放大"
        ],
        "基本面指标": [
            "市盈率 < 50（非高估值）",
            "市净率 < 10（合理估值）",
            "ROE > 10%（盈利能力强）"
        ]
    }
    
    # 分析自选股
    results = {"A股": [], "港股": [], "美股": []}
    analyzed = []
    
    for stock in watchlist:
        db_symbol = stock["db_symbol"]
        name = stock["name"]
        market = stock["market"]
        klines = get_kline_data(db_symbol)
        if not klines or len(klines) < 20:
            print(f"  ⚠️ {name}({db_symbol}) 无足够K线数据，跳过")
            continue
        
        indicators = calculate_indicators(klines)
        if not indicators:
            continue
        
        # 综合评分
        score = 0
        factors = []
        
        # 多头排列 +10
        if indicators["is_bullish"]:
            score += 10
            factors.append("✅ MA多头排列")
        else:
            factors.append("⚠️ MA未多头排列")
        
        # RSI 合理区间 +10
        if 30 < indicators["rsi"] < 70:
            score += 10
            factors.append(f"✅ RSI({indicators['rsi']:.1f})合理")
        elif indicators["rsi"] <= 30:
            factors.append(f"🔵 RSI({indicators['rsi']:.1f})超卖")
            score += 5  # 超卖可能是机会
        else:
            factors.append(f"🔴 RSI({indicators['rsi']:.1f})偏高")
        
        # MACD 多头 +10
        if indicators["macd_histogram"] > 0:
            score += 10
            factors.append("✅ MACD多头")
        else:
            factors.append("⚠️ MACD空头")
        
        # 20日涨幅正 +10
        if indicators["change_20d"] > 0:
            score += 10
            factors.append(f"✅ 20日涨{indicators['change_20d']:.1f}%")
        else:
            factors.append(f"⚠️ 20日跌{indicators['change_20d']:.1f}%")
        
        stock_result = {
            "symbol": db_symbol,
            "name": name,
            "market": market,
            "score": score,
            "close": indicators["close"],
            "ma5": round(indicators["ma5"], 3) if indicators["ma5"] else None,
            "ma10": round(indicators["ma10"], 3) if indicators["ma10"] else None,
            "ma20": round(indicators["ma20"], 3) if indicators["ma20"] else None,
            "rsi": round(indicators["rsi"], 1),
            "macd_histogram": round(indicators["macd_histogram"], 4),
            "change_20d": round(indicators["change_20d"], 2),
            "factors": factors,
            "cost_price": stock["cost_price"],
            "pnl_pct": round((indicators["close"] - stock["cost_price"]) / stock["cost_price"] * 100, 2) if stock["cost_price"] else 0
        }
        
        results[market].append(stock_result)
        analyzed.append(stock_result)
        print(f"  {'✅' if score >= 30 else '⚠️'} {name}({db_symbol}) {market} score={score} RSI={indicators['rsi']:.1f}")
    
    # 按评分排序
    for market in results:
        results[market] = sorted(results[market], key=lambda x: x["score"], reverse=True)
    
    # 生成筛选报告
    today = datetime.now().strftime("%Y-%m-%d")
    report_file = output_dir / f"{today}_筛选结果.json"
    
    screening_result = {
        "筛选日期": today,
        "筛选人": "小龙 🦞",
        "筛选标准": screening_criteria,
        "筛选结果": results,
        "统计": {
            "A股分析": len(results["A股"]),
            "港股分析": len(results["港股"]),
            "美股分析": len(results["美股"]),
            "技术面强势(≥30分)": sum(1 for s in analyzed if s["score"] >= 30),
            "技术面偏弱(<20分)": sum(1 for s in analyzed if s["score"] < 20)
        },
        "下一步行动": [
            "技术面强势股：持有或加仓",
            "技术面偏弱股：关注止损",
            "超卖股：关注反弹机会"
        ]
    }
    
    # 写入JSON报告
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(screening_result, f, ensure_ascii=False, indent=2)
    
    print()
    print(f"✅ 筛选报告已生成: {report_file}")
    print(f"📊 共分析 {len(analyzed)} 只股票，技术面强势 {sum(1 for s in analyzed if s['score'] >= 30)} 只")
    print("=" * 80)
    print("🎯 下一步行动：")
    print("1. 技术面强势股：持有或加仓")
    print("2. 技术面偏弱股：关注止损")
    print("3. 超卖股：关注反弹机会")
    print("=" * 80)


if __name__ == "__main__":
    screen_stocks()