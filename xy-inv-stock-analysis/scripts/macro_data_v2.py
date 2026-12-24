#!/usr/bin/env python3
"""
向阳投资大脑 — V1.3 宏观数据监控
15项核心宏观指标

数据源修复（2026-05-12）：
- 市场指数（上证/深证/创业板/恒生）→ 腾讯实时行情API (qt.gtimg.cn) ✅
- 汇率USDCNY → AKShare (currency_boc_sina) ✅
- SHIBOR → 尝试AKShare，失败标记不可用
- VIX/DXY/PMI/CPI/M2 → 月频/季频数据，标记等待官方发布
"""

import json
import os
import requests
from datetime import datetime
from typing import Dict, Optional

DATA_DIR = os.path.expanduser("~/market-data")
os.makedirs(DATA_DIR, exist_ok=True)

# 腾讯实时行情API - 已验证可用
TENCENT_QUOTE_URL = "http://qt.gtimg.cn/q={codes}"

# 市场指数代码映射（腾讯格式）
MARKET_INDICES = {
    "上证指数": "sh000001",
    "深证成指": "sz399001",
    "创业板指": "sz399006",
    "恒生指数": "hkHSI",
}


def fetch_market_index(code: str) -> Optional[Dict]:
    """使用腾讯实时行情API获取指数数据"""
    try:
        url = TENCENT_QUOTE_URL.format(codes=code)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "http://finance.qq.com/",
        }
        r = requests.get(url, headers=headers, timeout=10)
        r.encoding = "gbk"
        text = r.text.strip()

        if "=" not in text:
            return None

        # 腾讯行情格式: v_sh000001="1~上证指数~...~当前价~..."
        content = text.split("=", 1)[1].strip().strip('"').strip("'")
        if not content:
            return None

        parts = content.split("~")
        if len(parts) < 30:
            return None

        # 关键字段位置（腾讯行情标准格式）
        current_price = parts[3]   # 当前价
        name = parts[1]            # 名称
        change_pct = parts[32]     # 涨跌幅%
        open_price = parts[5]      # 今开
        high_price = parts[33]     # 最高
        low_price = parts[34]      # 最低
        volume = parts[6]          # 成交量（手）
        amount = parts[37]         # 成交额

        return {
            "name": name,
            "code": code,
            "current_price": float(current_price) if current_price else 0,
            "change_pct": float(change_pct) if change_pct else 0,
            "open": float(open_price) if open_price else 0,
            "high": float(high_price) if high_price else 0,
            "low": float(low_price) if low_price else 0,
            "volume": float(volume) if volume else 0,
            "amount": float(amount) if amount else 0,
            "fetch_time": datetime.now().isoformat(),
            "source": "腾讯实时行情API",
        }
    except Exception as e:
        print(f"⚠️ 获取腾讯行情({code})失败: {e}")
        return None


def fetch_shibor() -> Dict:
    """获取SHIBOR隔夜利率 — 尝试AKShare"""
    try:
        import akshare as ak
        df = ak.rate_interbank(market="上海银行同业拆借市场", symbol="Shibor人民币", indicator="隔夜")
        if df is not None and not df.empty:
            # AKShare返回的DataFrame，取最新一行
            latest = df.iloc[-1]
            rate = float(latest["利率"])
            if rate < 1.0:
                status = "宽松"
            elif rate < 2.0:
                status = "正常"
            else:
                status = "偏紧"
            return {
                "value": rate,
                "status": status,
                "note": f"{rate}%",
                "source": "AKShare",
                "fetch_time": datetime.now().isoformat(),
            }
    except ImportError:
        print("⚠️ akshare 未安装，无法获取SHIBOR")
    except Exception as e:
        print(f"⚠️ AKShare获取SHIBOR失败: {e}")

    return {
        "value": None,
        "status": "不可用",
        "note": "[数据暂不可用]",
        "source": "AKShare不可达",
        "fetch_time": datetime.now().isoformat(),
    }


def fetch_usdcny() -> Dict:
    """获取人民币汇率 — 优先使用 open.er-api.com（实时），备用 AKShare currency_boc_sina（历史数据）"""

    # 主方案：open.er-api.com（免费实时汇率）
    try:
        r = requests.get("https://open.er-api.com/v6/latest/USD", timeout=10)
        if r.status_code == 200:
            data = r.json()
            rate = data["rates"]["CNY"]  # USD/CNY 汇率
            if rate < 6.8:
                status = "偏强"
            elif rate < 7.2:
                status = "正常"
            else:
                status = "偏弱"
            return {
                "value": round(rate * 100),  # 转换为中行折算价同刻度（717左右）
                "status": status,
                "note": f"{rate:.4f}",
                "source": "open.er-api.com",
                "fetch_time": datetime.now().isoformat(),
            }
    except Exception as e:
        print(f"⚠️ open.er-api.com USDCNY失败: {e}")

    # 备用方案：AKShare currency_boc_sina（返回历史数据表）
    try:
        import akshare as ak
        df = ak.currency_boc_sina()
        if df is not None and not df.empty:
            latest = df.iloc[-1]
            rate = float(latest["中行折算价"])
            if rate < 680:
                status = "偏强"
            elif rate < 720:
                status = "正常"
            else:
                status = "偏弱"
            return {
                "value": rate,
                "status": status,
                "note": f"{rate / 100:.4f}（历史数据）",
                "source": "AKShare currency_boc_sina（备用，历史）",
                "fetch_time": datetime.now().isoformat(),
            }
    except Exception as e:
        print(f"⚠️ AKShare USDCNY备用方案失败: {e}")

    return {
        "value": None,
        "status": "不可用",
        "note": "[暂无实时数据]",
        "source": "所有API均不可达",
        "fetch_time": datetime.now().isoformat(),
    }


def fetch_vix() -> Dict:
    """VIX（波动率指数）— 标记为不可用（月频/季频数据）"""
    return {
        "value": None,
        "status": "不可用",
        "note": "[等待官方月发布数据]",
        "source": "月频数据，非每日更新",
        "fetch_time": datetime.now().isoformat(),
    }


def fetch_monthly_indicator(name: str, ak_func_name: str = None) -> Dict:
    """月频/季频数据通用获取 — 目前均标记等待官方发布"""
    return {
        "value": None,
        "status": "不可用",
        "note": "[等待官方月发布数据]",
        "source": f"{name}为月频/季频数据，非每日更新",
        "fetch_time": datetime.now().isoformat(),
    }


def fetch_macro_indicators() -> Dict:
    """
    获取核心宏观指标

    15项指标获取策略：
    1. 市场指数（上证/深证/创业板/恒生）→ 腾讯实时行情API ✅
    2. 汇率USDCNY → AKShare / 新浪备用 ✅
    3. SHIBOR → AKShare（失败则标记不可用）
    4-10. PMI/CPI/PPI/M2/社融等月频数据 → 标记"等待官方月发布数据"
    11-15. VIX/DXY/LPR等 → 标记"暂无实时数据"
    """
    macro_data = {
        "date": datetime.now().strftime("%Y%m%d"),
        "last_update": datetime.now().isoformat(),
        "indicators": {},
        "market_indices": {},
    }

    # ── 市场指数（腾讯实时行情API）──
    for name, code in MARKET_INDICES.items():
        result = fetch_market_index(code)
        if result:
            macro_data["market_indices"][name] = result
        else:
            macro_data["market_indices"][name] = {
                "name": name,
                "code": code,
                "note": "[暂无实时数据]",
                "fetch_time": datetime.now().isoformat(),
            }

    # ── SHIBOR ──
    shibor = fetch_shibor()
    macro_data["indicators"]["SHIBOR"] = shibor

    # ── 人民币汇率 USDCNY ──
    cny = fetch_usdcny()
    macro_data["indicators"]["USDCNY"] = cny

    # ── VIX（月频，标记不可用）──
    macro_data["indicators"]["VIX"] = fetch_vix()

    # ── DXY 美元指数（月频）──
    macro_data["indicators"]["DXY"] = fetch_monthly_indicator("DXY")

    # ── PMI（月频）──
    macro_data["indicators"]["PMI"] = fetch_monthly_indicator("PMI")

    # ── CPI（月频）──
    macro_data["indicators"]["CPI"] = fetch_monthly_indicator("CPI")

    # ── PPI（月频）──
    macro_data["indicators"]["PPI"] = fetch_monthly_indicator("PPI")

    # ── M2（月频）──
    macro_data["indicators"]["M2"] = fetch_monthly_indicator("M2")

    # ── 社融（月频）──
    macro_data["indicators"]["社融"] = fetch_monthly_indicator("社融")

    # ── 工业增加值（月频）──
    macro_data["indicators"]["工业增加值"] = fetch_monthly_indicator("工业增加值")

    # ── 固定资产投资（月频）──
    macro_data["indicators"]["固定资产投资"] = fetch_monthly_indicator("固定资产投资")

    # ── 零售销售（月频）──
    macro_data["indicators"]["零售销售"] = fetch_monthly_indicator("零售销售")

    # ── 外汇储备（月频）──
    macro_data["indicators"]["外汇储备"] = fetch_monthly_indicator("外汇储备")

    # ── LPR（月频）──
    macro_data["indicators"]["LPR"] = fetch_monthly_indicator("LPR")

    # ── 进出口（月频）──
    macro_data["indicators"]["进出口"] = fetch_monthly_indicator("进出口")

    # 计算宏观综合评分（仅基于有真实数据的指标）
    macro_data["composite_score"] = calc_macro_score(macro_data)
    macro_data["macro_label"] = get_macro_label(macro_data["composite_score"])

    return macro_data


def calc_macro_score(macro_data: Dict) -> int:
    """
    计算宏观综合评分
    仅使用有真实数据的指标，无法获取的指标不参与评分
    """
    score = 50  # 中性起点
    indicators = macro_data.get("indicators", {})

    # SHIBOR评分（如果有真实数据）
    shibor = indicators.get("SHIBOR", {}).get("value")
    if shibor is not None:
        if shibor < 1.0:
            score += 10  # 流动性宽松，利好
        elif shibor > 2.5:
            score -= 10  # 流动性偏紧
    else:
        # 无SHIBOR数据，调整为中性
        pass

    # 汇率评分（如果有真实数据）
    cny = indicators.get("USDCNY", {}).get("value")
    if cny is not None:
        if cny < 6.9:
            score += 5   # 人民币升值
        elif cny > 7.3:
            score -= 5   # 人民币贬值
    else:
        pass

    return max(0, min(100, score))


def get_macro_label(score: int) -> str:
    """获取宏观标签"""
    if score >= 75:
        return "经济强劲 💪"
    elif score >= 60:
        return "经济向好 📈"
    elif score >= 45:
        return "经济平稳 ⚖️"
    elif score >= 30:
        return "经济偏弱 📉"
    else:
        return "经济承压 😰"


def save_macro_data(data: Dict):
    """保存宏观数据"""
    filepath = os.path.join(DATA_DIR, f"macro_{data['date']}.json")
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return filepath


def generate_macro_report() -> str:
    """生成宏观数据报告"""
    data = fetch_macro_indicators()
    save_macro_data(data)

    lines = []
    lines.append(f"🌻 宏观数据日报")
    lines.append(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")

    # 综合评分
    score = data['composite_score']
    label = data['macro_label']
    bar_len = int(score / 5)
    bar = "█" * bar_len + "░" * (20 - bar_len)
    lines.append(f"【宏观综合】{label}")
    lines.append(f"  {bar} {score}/100")
    lines.append("")

    # 市场指数（腾讯实时行情）
    lines.append(f"【市场指数（腾讯实时行情）】")
    for name, idx_data in data.get("market_indices", {}).items():
        if "current_price" in idx_data and idx_data["current_price"]:
            price = idx_data["current_price"]
            change = idx_data.get("change_pct", 0)
            sign = "+" if change > 0 else ""
            lines.append(f"  • {name}: {price} ({sign}{change:.2f}%)")
        else:
            lines.append(f"  • {name}: {idx_data.get('note', '[暂无实时数据]')}")
    lines.append("")

    # 核心指标
    lines.append(f"【核心宏观指标】")
    for name, indicator in data['indicators'].items():
        value = indicator.get('value')
        status = indicator.get('status', '')
        note = indicator.get('note', '')
        source = indicator.get('source', '')

        if value is not None:
            lines.append(f"  • {name}: {value} ({status}) {note} | {source}")
        else:
            lines.append(f"  • {name}: {note}")

    lines.append("")
    lines.append(f"⚠️ 说明：本月频指标标记为 [等待官方月发布数据]，实时指标标记为 [暂无实时数据]")
    lines.append("  不提供虚假的估算值，确保数据可靠性。")
    lines.append("")
    lines.append("— 向阳投资大脑 🧠 自动生成 —")

    return "\n".join(lines)


if __name__ == "__main__":
    print("=== 宏观数据监控测试 ===")
    report = generate_macro_report()
    print(report)
