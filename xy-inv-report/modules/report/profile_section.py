#!/usr/bin/env python3
"""
标的画像报告段生成器
新增日期：2026-06-18
负责人：🦞 小龙

职责（单一职责原则）：
1. 从 stock-analysis/data/hermes/analysis.db 读取画像/策略/目标评分
2. 生成可嵌入到日报/午报/晚报的"标的画像"段落
3. 格式化输出（Markdown 表格）

不负责：报告其他段落、推送、调度

📋 配套说明：docs/skills/xy-inv-report/profile_section.md
🎯 触发时机：每份报告自动嵌入（早报/午报/晚报/周报）
"""

import os
import sys
import sqlite3
from datetime import date
from typing import List, Dict, Optional

# 路径配置
# profile_section.py 在 xy-investment-brain/skills/xy-inv-report/modules/report/
# 向上 1 层 = xy-inv-report/modules/report/  (REPORT_DIR)
# 向上 2 层 = xy-inv-report/modules/
# 向上 3 层 = xy-inv-report/  (REPORT_SKILL_DIR)
# 向上 4 层 = skills/
# 向上 5 层 = xy-investment-brain/  (PROJECT_ROOT)
REPORT_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_SKILL_DIR = os.path.abspath(os.path.join(REPORT_DIR, "..", ".."))
PROJECT_ROOT = os.path.abspath(os.path.join(REPORT_DIR, "..", "..", "..", ".."))

# stock-analysis 的 analysis.db（PROJ-007角色目录规范：data/hermes/）
ANALYSIS_DB = os.path.join(
    PROJECT_ROOT, "skills", "xy-inv-stock-analysis", "data", "hermes", "analysis.db"
)

# 股票名称映射（code -> name）
_SYMBOL_NAME_MAP = None

def _load_symbol_name_map() -> Dict[str, str]:
    """从 symbols.json 加载 code->name 映射"""
    global _SYMBOL_NAME_MAP
    if _SYMBOL_NAME_MAP is not None:
        return _SYMBOL_NAME_MAP
    _SYMBOL_NAME_MAP = {}
    sym_file = os.path.join(PROJECT_ROOT, "skills", "xy-inv-market-data", "config", "shared", "symbols.json")
    try:
        import json
        with open(sym_file, encoding="utf-8") as f:
            data = json.load(f)
        for name, info in data.items():
            if name.startswith("_") or not isinstance(info, dict):
                continue
            code = info.get("code", "")
            if code:
                _SYMBOL_NAME_MAP[str(code)] = name
    except Exception:
        pass
    return _SYMBOL_NAME_MAP

# 常见股硬编码兜底
_FALLBACK_NAMES = {
    "00700": "腾讯控股", "03690": "美团-W", "09988": "阿里巴巴",
    "01024": "快手-W", "01810": "小米集团-W", "09618": "京东集团-SW",
    "002415": "海康威视", "600519": "贵州茅台", "000858": "五粮液",
    "600036": "招商银行", "601318": "中国平安", "002594": "比亚迪",
    "300750": "宁德时代", "688041": "海光信息",
}

def get_stock_name(symbol: str) -> str:
    """根据标的代码返回可读名称，优先symbols.json，兜底硬编码"""
    code_map = _load_symbol_name_map()
    # symbol 可能是 00700 或 sz00700，去前缀再查
    clean = symbol.replace("sz", "").replace("sh", "").replace("hk", "").replace("us", "")
    name = code_map.get(clean) or _FALLBACK_NAMES.get(clean)
    return name if name else symbol


def get_profiles_with_match_and_fit() -> List[Dict]:
    """
    关联读取：画像 + 策略 + 目标分
    按目标分降序排序
    """
    if not os.path.exists(ANALYSIS_DB):
        return []

    conn = sqlite3.connect(ANALYSIS_DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 拿全部画像
    cur.execute("SELECT * FROM stock_profiles ORDER BY profile_date DESC")
    profiles = [dict(r) for r in cur.fetchall()]

    # 拿最新一次策略匹配（按 symbol 取最新一条）
    cur.execute("""
        SELECT * FROM strategy_matches
        WHERE (symbol, match_date) IN (
            SELECT symbol, MAX(match_date) FROM strategy_matches GROUP BY symbol
        )
    """)
    matches = {r["symbol"]: dict(r) for r in cur.fetchall()}

    # 拿最新一次目标分
    cur.execute("""
        SELECT * FROM goal_fit_scores
        WHERE (symbol, fit_date) IN (
            SELECT symbol, MAX(fit_date) FROM goal_fit_scores GROUP BY symbol
        )
    """)
    fits = {r["symbol"]: dict(r) for r in cur.fetchall()}

    conn.close()

    # 关联
    results = []
    for p in profiles:
        sym = p["symbol"]
        m = matches.get(sym, {})
        f = fits.get(sym, {})
        results.append({
            "symbol": sym,
            "tags": p.get("tags", ""),
            "pe_ttm": p.get("pe_ttm"),
            "pb": p.get("pb"),
            "roe": p.get("roe"),
            "market_cap": p.get("market_cap"),
            "strategy": m.get("strategy", "未匹配"),
            "strategy_score": m.get("score", 0),
            "recommended_weight": m.get("recommended_weight", 0),
            "fit_score": f.get("fit_score", 0),
            "contribution": f.get("contribution_estimate", 0),
            "recommendation": f.get("recommendation", "未评分"),
        })

    # 按目标分降序
    results.sort(key=lambda x: x["fit_score"], reverse=True)
    return results


def format_profile_table() -> List[str]:
    """生成画像表格（Markdown）"""
    profiles = get_profiles_with_match_and_fit()
    if not profiles:
        return ["⚠️  标的画像库为空，请先运行 stock_profile.py"]

    lines = []
    lines.append("| 标的 | 标签 | 估值 | 质量 | 弹性 | 推荐策略 | 目标分 | 推荐仓位 |")
    lines.append("|------|------|------|------|------|---------|-------|---------|")

    for p in profiles:
        pe = f"{p['pe_ttm']:.1f}" if p['pe_ttm'] else "-"
        pb = f"{p['pb']:.2f}" if p['pb'] else "-"
        roe = f"{p['roe']:.1f}%" if p['roe'] else "-"
        # 拆标签
        tags = p.get("tags", "").split("+")
        valuation = tags[1] if len(tags) > 1 else "-"
        quality = tags[0] if len(tags) > 0 else "-"
        elasticity = tags[2] if len(tags) > 2 else "-"
        weight = f"≤{p['recommended_weight']*100:.0f}%" if p['recommended_weight'] else "-"
        fit = p['fit_score'] or "-"
        # 标的列显示 代码 名称
        sym = p['symbol']
        name = get_stock_name(sym)
        sym_disp = f"{sym} {name}" if name != sym else sym

        lines.append(
            f"| {sym_disp} | {p['tags']} | PE={pe} PB={pb} | ROE={roe} | {elasticity} | {p['strategy']} | {fit} | {weight} |"
        )

    return lines


def generate_profile_section() -> List[str]:
    """
    生成"标的画像"完整段落（嵌入到报告）
    输出格式：
      🎯 标的画像
      [表格]
      [组合整体评估]
    """
    profiles = get_profiles_with_match_and_fit()
    if not profiles:
        return []

    lines = []
    lines.append("**🎯 标的画像库（基于个股基本面的策略+目标匹配）**")
    lines.append("")
    lines.extend(format_profile_table())
    lines.append("")

    # 组合整体评估
    total_contrib = sum(p.get("contribution", 0) or 0 for p in profiles)
    total_weight = sum(p.get("recommended_weight", 0) or 0 for p in profiles)
    avg_fit = sum(p.get("fit_score", 0) or 0 for p in profiles) / len(profiles) if profiles else 0

    lines.append(f"**🌐 组合整体评估：**")
    lines.append(f"- 平均目标适配分: {avg_fit:.0f}/100")
    lines.append(f"- 总推荐权重: {total_weight*100:.0f}%")
    lines.append(f"- 预期年化贡献: {total_contrib*100:.2f}%（目标 20%）")
    if total_contrib >= 0.20:
        lines.append(f"- ✅ 当前组合可达年化目标")
    elif total_contrib >= 0.10:
        lines.append(f"- ⚠️  接近目标，差距 {(0.20-total_contrib)*100:.1f}%")
    else:
        lines.append(f"- ❌ 距目标 {(0.20-total_contrib)*100:.1f}%，建议加配高分标的或提升仓位")
    lines.append("")

    # Top 标的亮点
    top = profiles[0] if profiles else None
    if top and top.get("fit_score", 0) >= 70:
        lines.append(f"**⭐ 最优标的：{top['symbol']}（{top['tags']}）**")
        lines.append(f"- {top['recommendation']}")
        lines.append(f"- 预期年化贡献: {top['contribution']*100:.2f}%")
    lines.append("")
    lines.append("---")
    lines.append("")

    return lines


if __name__ == "__main__":
    # 单独运行测试
    lines = generate_profile_section()
    if lines:
        print("\n".join(lines))
    else:
        print("画像库为空")
