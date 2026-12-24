#!/usr/bin/env python3
"""
学习早报汇总器 - 读取凌晨学习任务生成的报告，汇总成精简早报推送到QQ

功能：
1. 读取昨日的 learning_accumulator 和 data_exploration 目录下的报告
2. 汇总成精简早报
3. 推送到 QQ

cron 配置：0 8 * * * (每日早上08:00)

【2026-05-24 小龙优化】增加周末学习说明：
- 周六/日显示学习任务执行计划，说明哪些任务不运行
- 周六增加周末学习综合报告
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

# 临时设置路径以便导入路径配置模块
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

# 统一路径配置
from modules.core.path_config import configure_path, PROJECT_ROOT, REPORTS_PATH, PUSH_QUEUE_PATH, PUSHED_PATH
configure_path()

# 学习报告目录
LEARNING_ACCUMULATOR = os.path.join(PROJECT_ROOT, "data", "openclaw", "learning_accumulator")
DATA_EXPLORATION = os.path.join(PROJECT_ROOT, "data", "openclaw", "data_exploration")
WEEKLY_DIR = os.path.join(LEARNING_ACCUMULATOR, "weekly")


def get_yesterday_date():
    """获取昨天的日期"""
    return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")


def is_weekend():
    """判断今天是否是周末"""
    weekday = datetime.now().weekday()
    return weekday >= 5  # 5=周六, 6=周日


def get_weekday_name():
    """获取今天是周几"""
    weekday = datetime.now().weekday()
    names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    return names[weekday]


def read_file(filepath):
    """读取文件内容"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"[读取失败: {e}]"


def extract_key_content(content, max_lines=15):
    """从报告内容中提取关键信息"""
    lines = content.strip().split("\n")
    result = []
    for line in lines:
        # 跳过空行和简单分隔线
        if line.strip() and "---" not in line and "==" not in line:
            result.append(line)
        if len(result) >= max_lines:
            break
    return "\n".join(result)


def summarize_learning_report(date):
    """汇总学习报告内容"""
    summary = {}
    
    # 技术指标学习记录
    tech_file = os.path.join(LEARNING_ACCUMULATOR, "technical_indicators", f"{date}_学习记录.md")
    if os.path.exists(tech_file):
        content = read_file(tech_file)
        summary["技术指标学习"] = extract_key_content(content, 10)
    else:
        summary["技术指标学习"] = "[无报告]"
    
    # 市场复盘
    review_file = os.path.join(LEARNING_ACCUMULATOR, "market_review", f"{date}_市场复盘.md")
    if os.path.exists(review_file):
        content = read_file(review_file)
        summary["市场复盘"] = extract_key_content(content, 10)
    else:
        summary["市场复盘"] = "[无报告]"
    
    # 数据源探索
    explore_file = os.path.join(DATA_EXPLORATION, "daily", f"{date}_数据源探索.md")
    if os.path.exists(explore_file):
        content = read_file(explore_file)
        summary["数据源探索"] = extract_key_content(content, 10)
    else:
        summary["数据源探索"] = "[无报告]"
    
    # 自选股筛选
    screener_file = os.path.join(DATA_EXPLORATION, "screened_stocks", f"{date}_筛选结果.json")
    if os.path.exists(screener_file):
        try:
            data = json.loads(read_file(screener_file))
            cnt_a = len(data.get("筛选结果", {}).get("A股", []))
            cnt_h = len(data.get("筛选结果", {}).get("港股", []))
            cnt_u = len(data.get("筛选结果", {}).get("美股", []))
            summary["自选股筛选"] = f"A股:{cnt_a}只 港股:{cnt_h}只 美股:{cnt_u}只"
        except:
            summary["自选股筛选"] = "[数据异常]"
    else:
        summary["自选股筛选"] = "[无报告]"
    
    return summary


def generate_weekend_explanation():
    """生成周末学习说明（方案B）"""
    weekday_name = get_weekday_name()
    today = datetime.now()
    weekday = today.weekday()
    
    report_lines = [
        f"📚 小龙学习早报 | {today.strftime('%Y.%m.%d')} 08:00",
        "=" * 40,
        "",
    ]
    
    if weekday == 6:  # 周日
        # 周日说明下周一到周五的学习计划
        report_lines.append(f"🌙 今日({weekday_name})学习说明：")
        report_lines.append("")
        report_lines.append("📋 学习任务执行计划（周一至周五）：")
        report_lines.append("━━━━━━━━━━━━━━━━━━━━━━")
        report_lines.append("📈 **技术指标学习** - 周一、三、五 22:00")
        report_lines.append("   学习TA-Lib、均线、RSI、MACD等技术指标")
        report_lines.append("")
        report_lines.append("📊 **市场复盘** - 交易日 19:00")
        report_lines.append("   分析当日大盘走势和持仓股表现")
        report_lines.append("")
        report_lines.append("🔍 **数据源探索** - 周二、四 22:00")
        report_lines.append("   探索新的免费数据源，丰富数据体系")
        report_lines.append("")
        report_lines.append("✨ **自选股筛选** - 周六 21:00")
        report_lines.append("   对64只自选股进行技术面分析")
        report_lines.append("")
        report_lines.append("💡 明天(周一)开始新一周的学习！")
        report_lines.append("")
        report_lines.append("=" * 40)
        report_lines.append("💡 备注：详细报告见 data/openclaw/learning_accumulator/")
    else:  # 周六
        # 周六说明并显示周末学习内容
        report_lines.append(f"🌙 今日({weekday_name})学习说明：")
        report_lines.append("")
        report_lines.append("📋 学习任务执行计划说明：")
        report_lines.append("━━━━━━━━━━━━━━━━━━━━━━")
        report_lines.append("📈 技术指标学习 → 周六不运行（周一/三/五执行）")
        report_lines.append("📊 市场复盘 → 周六不运行（非交易日）")
        report_lines.append("🔍 数据源探索 → 周六不运行（周二/四执行）")
        report_lines.append("✨ 自选股筛选 → ✅ 周六21:00已运行")
        report_lines.append("")
        report_lines.append("🎯 周六新增学习内容：")
        report_lines.append("━━━━━━━━━━━━━━━━━━━━━━")
        report_lines.append("📝 周末学习综合报告 - 汇总本周学习成果")
        report_lines.append("💹 自选股周度筛选 - 64只标的技术面分析")
        report_lines.append("")
        
        # 检查周末报告是否存在
        today_str = today.strftime("%Y-%m-%d")
        weekly_report = os.path.join(WEEKLY_DIR, f"{today_str}_周末学习报告.md")
        if os.path.exists(weekly_report):
            content = read_file(weekly_report)
            report_lines.append("📊 本周学习完成情况：")
            report_lines.append("（详见下方周末报告）")
        else:
            report_lines.append("📊 本周学习完成情况：")
            report_lines.append("[报告生成中，预计21:00完成]")
        
        report_lines.append("")
        report_lines.append("=" * 40)
        report_lines.append("💡 备注：详细报告见 data/openclaw/learning_accumulator/")
    
    return "\n".join(report_lines)


def generate_report(date_str):
    """生成学习早报"""
    # 如果是周末，生成特殊说明
    if is_weekend():
        return generate_weekend_explanation()
    
    # 工作日生成常规早报
    yesterday = get_yesterday_date()
    
    # 获取学习报告汇总
    summary = summarize_learning_report(yesterday)
    
    # 构建报告
    report_lines = [
        f"📚 小龙学习早报 | {date_str} 08:00",
        "=" * 40,
        "",
        "🌙 昨日({})学习成果：".format(yesterday),
        "",
    ]
    
    # 技术指标学习
    report_lines.append("📈 技术指标学习：")
    report_lines.append(summary.get("技术指标学习", "[无]"))
    report_lines.append("")
    
    # 市场复盘
    report_lines.append("📊 市场复盘：")
    report_lines.append(summary.get("市场复盘", "[无]"))
    report_lines.append("")
    
    # 数据源探索
    report_lines.append("🔍 数据源探索：")
    report_lines.append(summary.get("数据源探索", "[无]"))
    report_lines.append("")
    
    # 自选股筛选
    report_lines.append("✨ 自选股筛选：")
    report_lines.append(summary.get("自选股筛选", "[无]"))
    report_lines.append("")
    
    report_lines.append("=" * 40)
    report_lines.append("💡 备注：详细报告见 data/openclaw/learning_accumulator/")
    
    return "\n".join(report_lines)


def main():
    now = datetime.now()
    date_str = now.strftime("%Y.%m.%d")
    
    print(f"📚 生成学习早报...")
    
    # 生成报告
    report = generate_report(date_str)
    print(report)
    
    # 保存报告到本地文件
    os.makedirs(REPORTS_PATH, exist_ok=True)
    report_file = os.path.join(REPORTS_PATH, f"learning_{now.strftime('%Y%m%d')}.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n✅ 报告已保存: {report_file}")
    
    # 加入推送队列
    os.makedirs(PUSH_QUEUE_PATH, exist_ok=True)
    queue_file = os.path.join(PUSH_QUEUE_PATH, f"learning_{now.strftime('%Y%m%d_%H%M%S')}.txt")
    with open(queue_file, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"✅ 已加入推送队列: {queue_file}")


if __name__ == "__main__":
    main()