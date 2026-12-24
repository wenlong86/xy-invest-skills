#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向阳投资大脑 — 午间速报 v2 草稿（PROJ-018 A 线）

🆕 相比 v1 的核心差异：
- v1: format_report("noon") 只输出行情概况（涨跌比/情绪/估值），**没有"今日建议关注XX"**
- v2: 调 report_engine 拿行情概况，**再读今日 composite_report_YYYY-MM-DD.md 补"今日机会"**
- 这样底层零件（composite_scorer.py + report_engine.format_report）复用，v2 只是装订层

📌 关键依赖（已落地）：
- /home/ubuntu/xy-investment-brain/skills/xy-inv-stock-analysis/data/composite_report_YYYY-MM-DD.md
  （小马 cron 跑 composite_scorer.py 生成，含推荐池 12 只 + 谨慎池 19 只）
- format_report("noon") 来自 skills.xy_inv_report.modules.report.report_engine

📌 设计原则（PROJ-007 / 向阳 2026-07-02 拍板）：
- 不开新子技能，直接挂在 xy-inv-report 上
- 不重写 report_engine（2600 行大引擎），只追加 v2 入参 "opportunities_inline"
- 草稿输出到 data/hermes/reports/noon_<date>_v2.md（hermes 仓储存），由后续 cron 决策是否推送

👤 作者: 小马 🐴 (草稿 v0.1)
📅 创建: 2026-07-02 晚
🎯 PROJ 来源: 向阳 17 天没出投资建议 → A 线今晚出活，明天 12:10 跑给你看
"""

import sys
import os
import re
import logging
import json
from datetime import datetime, date

# ═══════════════════════════════════════════════════
# 路径注入 + hyphen-aware hook（照抄 v9 午报，100% 复用）
# ═══════════════════════════════════════════════════
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROJECT_ROOT = os.path.dirname(SKILL_DIR)  # skills/ → 项目根
SKILLS_ROOT = os.path.join(PROJECT_ROOT, "skills")
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, SKILLS_ROOT)

# hyphen-aware finder（xy-inv-report 目录名 vs 代码里 from skills.xy_inv_report）
import importlib.abc, importlib.machinery, importlib.util

# Hyphen-aware finder — 直接用全局 SKILLS_ROOT，不传参（v9 noon 用同款 OK）
class _HyphenAwareSkillFinder(importlib.abc.MetaPathFinder):
    _DIR_TO_MOD = {
        "xy-inv-tools": "xy_inv_tools",
        "xy-inv-report": "xy_inv_report",
        "xy-inv-market-data": "xy_inv_market_data",
        "xy-inv-strategy": "xy_inv_strategy",
        "xy-inv-compliance": "xy_inv_compliance",
        "xy-inv-stock-analysis": "xy_inv_stock_analysis",
        "xy-inv-communication": "xy_inv_communication",
        "xy-inv-process": "xy_inv_process",
        "xy-inv-learning": "xy_inv_learning",
        "xy-inv-growth": "xy_inv_growth",
        "xy-inv-memory": "xy_inv_memory",
        "xy-inv-futu": "xy_inv_futu",
        "xy-inv-qmt": "xy_inv_qmt",
        "xy-trae-mem0-memory": "xy_trae_mem0_memory",
    }
    _MOD_TO_DIR = {v: k for k, v in _DIR_TO_MOD.items()}

    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith("skills."):
            return None
        parts = fullname.split(".")
        if len(parts) < 2:
            return None
        first = parts[1]
        if first not in self._MOD_TO_DIR:
            return None
        actual_parts = [SKILLS_ROOT, self._MOD_TO_DIR[first]] + parts[2:]
        actual_path = os.path.join(*actual_parts)
        init_py = os.path.join(actual_path, "__init__.py")
        py_file = actual_path + ".py"
        if os.path.isfile(init_py):
            loader = importlib.machinery.SourceFileLoader(fullname, init_py)
            spec = importlib.util.spec_from_loader(fullname, loader, is_package=True)
            spec.submodule_search_locations = [actual_path]
            return spec
        if os.path.isfile(py_file):
            loader = importlib.machinery.SourceFileLoader(fullname, py_file)
            return importlib.util.spec_from_loader(fullname, loader)
        return None

sys.meta_path.insert(0, _HyphenAwareSkillFinder())

_spec = importlib.util.spec_from_file_location(
    "skills",
    os.path.join(SKILLS_ROOT, "__init__.py"),
    submodule_search_locations=[SKILLS_ROOT],
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["skills"] = _mod
_spec.loader.exec_module(_mod)

# ═══════════════════════════════════════════════════
# 路径配置 + 日志
# ═══════════════════════════════════════════════════
LOG_DIR = os.path.join(PROJECT_ROOT, "logs", "hermes")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "noon_report_v2.log")

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("noon_v2")


# ═══════════════════════════════════════════════════
# 核心新增：composite_report 解析层（v2 独有）
# ═══════════════════════════════════════════════════
COMPOSITE_DIR = os.path.join(
    PROJECT_ROOT,
    "skills",
    "xy-inv-stock-analysis",
    "data",
)


def find_today_composite_report() -> str | None:
    """
    找"今天"或最近一期的 composite_report_YYYY-MM-DD.md。

    优先今天 → 找不到就退回到最近一期（最常见情况是周末/假期不开盘）。
    返回绝对路径，找不到则返回 None。
    """
    today = date.today().isoformat()
    candidates = [
        os.path.join(COMPOSITE_DIR, f"composite_report_{today}.md"),
    ]
    # 降级：最近 n 天
    for offset in range(1, 8):
        from datetime import timedelta
        d = (date.today() - timedelta(days=offset)).isoformat()
        candidates.append(os.path.join(COMPOSITE_DIR, f"composite_report_{d}.md"))

    for p in candidates:
        if os.path.exists(p):
            logger.info(f"命中 composite_report: {p}")
            return p
    logger.warning(f"未找到 composite_report（已查 {len(candidates)} 个候选）")
    return None


def parse_composite_recommendations(md_path: str, top_n: int = 5) -> list[dict]:
    """
    从 composite_report_*.md 抽取推荐池前 N 只。

    输入：composite_scorer.py 输出的 md（标准格式固定）：
        ## 🏆 推荐池（N 只）
        | 标的 | 行业 | PE | PB | 护城河 | 估值水位 | 综合分 |
        | ... | ...  | ...| ...| ...   | ...      | ...    |

    返回：[{name, code, industry, moat, valuation, score}, ...]
    """
    if not md_path or not os.path.exists(md_path):
        return []

    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 切出推荐池表格
    m = re.search(
        r"## 🏆 推荐池（\d+ 只）.*?\n\n(\|.*?\n\|.*?\n(?:\|.*?\n)+)",
        content,
        re.MULTILINE,
    )
    if not m:
        logger.warning("未匹配到推荐池表格（可能是新格式或没数据）")
        return []

    table = m.group(1).strip().splitlines()
    # 表格第 1 行是表头，第 2 行是分隔线（|---|），第 3 行起是数据
    rows = []
    for line in table[2:]:
        if not line.strip().startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 7:
            continue
        # 标的（"恒瑞医药 (600276)"）
        nm = cells[0]
        cm = re.match(r"^(.+?) \((\d+)\)$", nm)
        name = cm.group(1) if cm else nm
        code = cm.group(2) if cm else ""
        rows.append({
            "name": name,
            "code": code,
            "industry": cells[1],
            "pe": cells[2],
            "pb": cells[3],
            "moat": cells[4],
            "valuation": cells[5],
            "score": cells[6],
        })
        if len(rows) >= top_n:
            break

    logger.info(f"推荐池解析出 {len(rows)} 只（前 {top_n} 上限）")
    return rows


def render_opportunities_section(recs: list[dict], composite_path: str) -> str:
    """渲染"今日机会"段（v2 灵魂段）。"""
    if not recs:
        return (
            "\n## 🎯 今日可买\n\n"
            "⚠️ **composite_report 数据不可用**\n\n"
            "请检查 composite_scorer.py 是否今日已跑、"
            f"是否在 {composite_path or 'COMPOSITE_DIR'}\n\n"
        )

    md_date = ""
    cm = re.search(r"composite_report_(\d{4}-\d{2}-\d{2})\.md", composite_path or "")
    if cm:
        md_date = cm.group(1)

    lines = [
        "\n## 🎯 今日可买（TOP 5）\n",
        f"> 数据来源：`composite_scorer.py`（{md_date} 跑批） · "
        "筛选规则：护城河 ≥ 80 + 合理/低估估值 + 综合分排名\n",
        "",
        "| 排名 | 标的 | 行业 | 护城河 | 估值水位 | 综合分 | 为什么 |",
        "|------|------|------|--------|----------|--------|--------|",
    ]

    # 给每只标一个"为什么"的解读（v0.1 先写静态文案，下周 B 线做动态生成）
    why_map = {
        "恒瑞医药": "创新药龙头管线兑现期，护城河最厚",
        "中国神华": "高股息+周期底部估值，防守仓位首选",
        "汇川技术": "工控国产替代龙头，制造业升级红利",
        "长江电力": "稳定现金流+高分红，震荡市压舱石",
        "思源电气": "电网设备出海新增长点",
        "贵州茅台": "消费龙头确定性，估值水位分歧但护城河顶格",
        "蓝晓科技": "吸附材料龙头，细分隐形冠军",
        "阳光电源": "储能出海受益，全球新能源红利",
        "宁德时代": "动力电池全球第一，估值已杀至合理",
        "迈瑞医疗": "医疗器械国产化龙头",
        "中际旭创": "光模块全球龙头，AI算力受益",
        "招商银行": "银行业最优质资产，PB 历史低位",
    }

    for i, r in enumerate(recs, 1):
        why = why_map.get(r["name"], "护城河+估值综合得分靠前")
        lines.append(
            f"| {i} | {r['name']} ({r['code']}) | {r['industry']} | "
            f"{r['moat']} | {r['valuation']} | {r['score']} | {why} |"
        )

    lines.extend([
        "",
        "**⚠️ 使用前必读**：",
        "- 上述标的来自今日 composite 评分，**仅供参考**，必须结合大盘趋势 + 持仓集中度独立判断",
        "- 入场时机用 65% 总仓位原则（向阳 05-22 拍板），不在早报拍板买入",
        "- 止损线 5%（向阳 05-22 拍板，独立于仓位）",
        "",
        f"*composite 报告原始位置：`{composite_path}`*",
        "",
    ])
    return "\n".join(lines)


# ═══════════════════════════════════════════════════
# 主流程：v1 的"行情段" + v2 新增的"今日可买段"
# ═══════════════════════════════════════════════════
def build_v2_report() -> tuple[str, dict]:
    """
    返回 (markdown_report, meta)，meta 用于日志和推送后审计。
    v2 = v1 的 format_report("noon") 输出 + 今日 composite 推荐池拼接。
    """
    meta = {
        "v": "v2",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "composite_found": None,
        "composite_recs_count": 0,
        "v1_part_chars": 0,
        "v2_part_chars": 0,
    }

    # 1. v1 那段（行情概况：涨跌比/情绪/估值/关键信号）—— 复用不动
    try:
        from skills.xy_inv_report.modules.report.report_engine import format_report
        v1_part = format_report("noon")
        meta["v1_part_chars"] = len(v1_part or "")
        logger.info(f"v1 行情段 OK ({meta['v1_part_chars']} 字符)")
    except Exception as e:
        logger.error(f"v1 行情段拉取失败: {e}")
        v1_part = "⚠️ 行情段拉取失败\n\n" + f"错误：{e}\n"

    # 2. v2 新增（今日可买：composite 推荐池）
    composite_path = find_today_composite_report()
    meta["composite_found"] = composite_path
    recs = parse_composite_recommendations(composite_path, top_n=5) if composite_path else []
    meta["composite_recs_count"] = len(recs)
    v2_part = render_opportunities_section(recs, composite_path or "")
    meta["v2_part_chars"] = len(v2_part)

    # 3. 拼装
    full_report = (
        v1_part.rstrip()
        + "\n\n---\n\n# 📌 v2 增强段\n"
        + v2_part.lstrip()
    )
    return full_report, meta


def main() -> int:
    logger.info("=" * 60)
    logger.info("开始生成 午间速报 v2（A 线草稿）")
    logger.info("=" * 60)
    try:
        report, meta = build_v2_report()
        if not report or not report.strip():
            logger.error("v2 报告为空")
            return 1

        # 输出 + 存档
        print(report)

        # 存档：hermes 仓 (我们的中间产物路径，不入推送队列)
        out_dir = os.path.join(PROJECT_ROOT, "data", "hermes", "reports")
        os.makedirs(out_dir, exist_ok=True)
        today_str = date.today().isoformat()
        out_path = os.path.join(out_dir, f"noon_{today_str}_v2.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(report)
        logger.info(f"已存档: {out_path} ({os.path.getsize(out_path)} 字节)")

        logger.info(f"meta: {json.dumps(meta, ensure_ascii=False)}")
        logger.info("=" * 60)
        logger.info("午间 v2 生成完成")
        logger.info("=" * 60)
        return 0

    except KeyboardInterrupt:
        logger.warning("用户中断")
        return 130
    except Exception as e:
        logger.error(f"未预期: {type(e).__name__}: {e}")
        import traceback
        for line in traceback.format_exc().splitlines():
            logger.error(line)
        return 1


if __name__ == "__main__":
    sys.exit(main())
