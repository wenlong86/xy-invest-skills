#!/usr/bin/env python3
"""
向阳投资大脑 — 运营成长日报生成（凌晨00:05）
归属：小马（hermes分支），不能删

功能：
  - 读近5天 daily_progress/ 日志
  - 读 push_queue/ 历史报告（对比内容）
  - 分析今日成长性：学到了什么/推进了什么/原地踏步什么
  - 如果原地踏步 → 点名 + 分配具体改进任务
  - 输出格式化运营成长日报 → 写 push_queue/
  - 推送专员统一发送

触发：每天凌晨00:05（UTC+8）
日志：logs/hermes/daily_report.log
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os
import json
import glob
from datetime import datetime, timedelta
import croniter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "../.."))
sys.path.insert(0, PROJECT_ROOT)

from modules.core.path_config import configure_path, LOGS_PATH, PUSH_QUEUE_PATH, DATA_PATH
configure_path()

LOG_DIR = LOGS_PATH
QUEUE_DIR = PUSH_QUEUE_PATH  # 修复：写入正确队列目录，让 push_hermes_queue.py 能读到
PROGRESS_DIR = os.path.join(LOG_DIR, "hermes", "daily_progress")
REPORT_DATA_DIR = os.path.join(DATA_PATH, "growth_reports")  # 小马专属目录（防小龙冲突）

DAYS_TO_COMPARE = 3  # 近3天（日报对比）
SAME_DAY_LAST_WEEK = 7  # 上周同一天（周报对比）
SAME_DAY_LAST_MONTH = 30  # 前30天（月报对比）


def get_progress_file(date_str):
    """获取指定日期的progress文件路径"""
    return os.path.join(PROGRESS_DIR, f"{date_str}.json")


def load_progress(date_str):
    """加载指定日期的progress数据"""
    path = get_progress_file(date_str)
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return json.load(f)


def get_comparison_dates():
    """
    返回三级对比日期：
    1. 近3天（日报同比）
    2. 上周同一天（周报环比）
    3. 前30天（月报同比）
    后续有了周报/日报文件后，可改为读历史报告文件做对比
    """
    today = datetime.now()
    dates = {"近3天": [], "上周同天": None, "前30天": None}

    # 近3天（排除今天）
    for i in range(1, 4):
        d = today - timedelta(days=i)
        if d.weekday() < 5:
            dates["近3天"].append(d.strftime("%Y-%m-%d"))

    # 上周同一天
    last_week = today - timedelta(days=SAME_DAY_LAST_WEEK)
    if last_week.weekday() < 5:
        dates["上周同天"] = last_week.strftime("%Y-%m-%d")

    # 前30天
    last_month = today - timedelta(days=SAME_DAY_LAST_MONTH)
    if last_month.weekday() < 5:
        dates["前30天"] = last_month.strftime("%Y-%m-%d")

    return dates


def extract_tasks_from_records(records):
    """从日志记录中提取任务摘要（兼容多种字段名）"""
    tasks = []
    for r in records:
        # 兼容两种字段名：task 和 task_name
        task_name = r.get("task") or r.get("task_name", "")
        tasks.append({
            "time": r.get("time", ""),
            "task": task_name,
            "result": r.get("result") or r.get("status", ""),
            "detail": r.get("detail") or r.get("summary", ""),
        })
    return tasks


def find_stagnation(recent_records_by_date):
    """
    识别原地踏步的事项
    返回：[(事项描述, 持续天数, 相关记录)]
    """
    from collections import defaultdict

    # 统计每个task关键词出现的次数
    task_counter = defaultdict(list)
    for date_str, records in recent_records_by_date.items():
        for r in records:
            task = r.get("task", "")
            if task:
                task_counter[task].append((date_str, r.get("result", ""), r.get("detail", "")))

    stagnation = []
    for task, occurrences in task_counter.items():
        if len(occurrences) >= 3:
            # 检查结果是否都一样（原地踏步信号）
            results = [o[1] for o in occurrences]
            if len(set(results)) == 1 and "成功" in results[0] or "✅" in results[0]:
                stagnation.append((task, len(occurrences), occurrences))

    return stagnation


def detect_no_progress_pattern(recent_records_by_date):
    """
    检测"每天内容差不多"的模式
    返回：需要关注的事项列表
    """
    concerns = []

    for date_str, records in recent_records_by_date.items():
        for r in records:
            detail = r.get("detail", "")
            result = r.get("result", "")

            # 检测"巡检通过"但没有具体推进的记录
            if "巡检通过" in detail or "日常巡检通过" in detail:
                if not any(kw in detail for kw in ["推进", "✅ 完成", "闭环", "解决"]):
                    concerns.append({
                        "date": date_str,
                        "task": r.get("task", ""),
                        "issue": "巡检通过但无实质推进",
                        "detail": detail
                    })

            # 检测ISSUE长期未处理
            if "待处理" in result or "进行中" in result:
                concerns.append({
                    "date": date_str,
                    "task": r.get("task", ""),
                    "issue": "存在待推进项",
                    "detail": detail
                })

    return concerns


def check_cron_execution_quality(today_str):
    """
    检查定时任务执行质量：
    1. 从cron_config.json读取配置的任务列表
    2. 读取当天daily_progress日志，看哪些任务实际运行了
    3. 对比配置 vs 实际，输出执行质量表格
    """
    CRON_CONFIG_PATH = os.path.join(PROJECT_ROOT, "config/hermes/cron_config.json")

    # 1. 加载cron配置
    if not os.path.exists(CRON_CONFIG_PATH):
        return None, "cron_config.json不存在"

    with open(CRON_CONFIG_PATH, encoding="utf-8") as f:
        cron_config = json.load(f)

    jobs = cron_config.get("jobs", [])
    now = datetime.now()

    # 2. 读取当天progress日志
    progress_file = os.path.join(
        LOGS_PATH, "hermes", "daily_progress", f"{today_str}.json"
    )
    actual_runs = {}
    if os.path.exists(progress_file):
        with open(progress_file, encoding="utf-8") as f:
            records = json.load(f)
        for r in records:
            task = r.get("task", "")
            if task:
                actual_runs[task] = r

    # 3. 逐个任务对比
    rows = []
    for job in jobs:
        if not job.get("enabled", True):
            continue

        job_name = job.get("name", "未知任务")
        schedule_expr = job.get("schedule", {}).get("display", "")
        job_id = job.get("id", "")

        # 找出这个任务今天应该跑几次
        try:
            # croniter从today_start开始往后算
            today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            cron = croniter.croniter(schedule_expr, today_start)
            runs_today = 0
            for dt in cron.all_next(datetime):
                if dt > now:
                    break
                if dt >= today_start:
                    runs_today += 1
            expected_runs = runs_today
        except Exception:
            expected_runs = "?"

        # 找实际运行记录（模糊匹配task名称）
        matched_records = []
        for task_key, rec in actual_runs.items():
            if task_key in job_name or job_name in task_key:
                matched_records.append(rec)

        actual_count = len(matched_records)
        if expected_runs == "?":
            quality = "⚠️ 无法计算"
        elif actual_count == 0:
            quality = "🔴 未运行"
        elif actual_count >= expected_runs:
            quality = "✅ 正常"
        else:
            quality = f"⚠️ 少{expected_runs - actual_count}次"

        # 最近一次运行状态
        latest = matched_records[-1] if matched_records else None
        latest_status = latest.get("result", "") or latest.get("status", "") if latest else "无记录"
        latest_time = latest.get("time", "") if latest else ""

        rows.append({
            "name": job_name,
            "schedule": schedule_expr,
            "expected": expected_runs,
            "actual": actual_count,
            "quality": quality,
            "latest_status": latest_status,
            "latest_time": latest_time,
        })

    return rows, None


def build_growth_report(today_str, recent_records_by_date, comp_dates, stagnation, concerns, cron_rows=None, cron_err=None):
    """构建运营成长日报内容"""

    # 今日数据
    today_records = recent_records_by_date.get(today_str, [])

    # 计算近5天任务总数
    total_tasks = sum(len(recs) for recs in recent_records_by_date.values())

    lines = []
    lines.append("=" * 60)
    lines.append(f"🐴 运营成长日报 | {today_str}")
    lines.append("=" * 60)
    lines.append("")

    # ==========1. 今日执行摘要 ==========
    lines.append("【一、今日执行摘要】")
    if today_records:
        for r in today_records:
            lines.append(f"  {r.get('time','')} {r.get('task','')}")
            lines.append(f"    结果：{r.get('result','')}")
            if r.get('detail'):
                lines.append(f"    详情：{r.get('detail','')}")
            lines.append("")
    else:
        lines.append("  今日暂无执行记录")
    lines.append("")

    # ========== 2. 三级成长性评估 ==========
    lines.append("【二、三级成长性评估】")
    lines.append("")
    lines.append(f"  近3天（日报同比）：{len(comp_dates.get('近3天',[]))}天有数据")
    if comp_dates.get('近3天'):
        for d in sorted(comp_dates['近3天'], reverse=True):
            recs = recent_records_by_date.get(d, [])
            count = len(recs)
            key = []
            for r in recs:
                if any(kw in r.get('result','') for kw in ["✅","成功","完成"]):
                    key.append(r.get('task','')[:20])
            lines.append(f"    {d}: {count}条执行，{', '.join(key[:2]) if key else '无关键结果'}")
    lines.append("")
    lines.append(f"  上周同天（周报环比）：{comp_dates.get('上周同天','无数据')}")
    if comp_dates.get('上周同天'):
        recs = recent_records_by_date.get(comp_dates['上周同天'], [])
        for r in recs:
            lines.append(f"    {r.get('time')} {r.get('task','')} → {r.get('result','')}")
    lines.append(f"  前30天（月报同比）：{comp_dates.get('前30天','无数据')}")
    if comp_dates.get('前30天'):
        recs = recent_records_by_date.get(comp_dates['前30天'], [])
        for r in recs:
            lines.append(f"    {r.get('time')} {r.get('task','')} → {r.get('result','')}")
    lines.append("")
    lines.append("  【对比判断】")
    # 判断今日 vs 昨日
    recent_3 = comp_dates.get('近3天', [])
    if len(recent_3) >= 2:
        today_equiv = recent_3[0]  # 最近的那天
        yesterday_equiv = recent_3[1]  # 前一天
        today_recs = recent_records_by_date.get(today_equiv, [])
        yesterday_recs = recent_records_by_date.get(yesterday_equiv, [])
        today_count = len(today_recs)
        yesterday_count = len(yesterday_recs)
        if today_count > yesterday_count:
            lines.append(f"    今日执行量（{today_count}条）比昨日（{yesterday_count}条）↑，节奏加快")
        elif today_count < yesterday_count:
            lines.append(f"    今日执行量（{today_count}条）比昨日（{yesterday_count}条）↓，节奏放缓")
        else:
            lines.append(f"    今日执行量（{today_count}条）与昨日持平，节奏稳定")
    lines.append("")

    # ========== 3. 原地踏步点名 ==========
    lines.append("【三、原地踏步事项（需重点改进）】")
    if stagnation:
        for item, days, occurrences in stagnation:
            lines.append(f"  ⚠️ {item}")
            lines.append(f"     已持续 {days} 天，结果雷同无变化")
            lines.append(f"     最近：{occurrences[-1][0]} → {occurrences[-1][1]}")
            lines.append("")
    else:
        lines.append("  ✅ 未发现明显原地踏步事项")
        lines.append("")

    # ========== 4. 待改进事项 ==========
    lines.append("【四、待改进事项】")
    if concerns:
        unique_concerns = {}
        for c in concerns:
            key = c.get("issue", "")
            if key not in unique_concerns:
                unique_concerns[key] = c
        for issue, c in unique_concerns.items():
            lines.append(f"  ❗ {issue}")
            lines.append(f"     首次发现：{c['date']}")
            lines.append(f"     详情：{c['detail']}")
            lines.append("")
    else:
        lines.append("  ✅ 未发现明显待改进模式")
        lines.append("")

    # ========== 5. 成长判断 + 建议 ==========
    lines.append("【五、成长判断与建议】")

    # 简单判断逻辑
    has_new_completion = any("✅ 完成" in str(r) or "闭环" in str(r.get('detail',''))
                             for recs in recent_records_by_date.values() for r in recs)
    has_stagnation = len(stagnation) > 0
    has_concerns = len(concerns) > 0

    if has_new_completion and not has_stagnation:
        lines.append("  📈 今日成长性：【良好】有关键任务闭环")
    elif has_stagnation:
        lines.append("  📉 今日成长性：【停滞】存在原地踏步事项")
    elif has_concerns:
        lines.append("  ⚠️ 今日成长性：【待观察】有事项需要跟进")
    else:
        lines.append("➡️ 今日成长性：【一般】无重大进展也无明显问题")

    lines.append("")

    # 具体建议
    if stagnation:
        lines.append("  【改进建议】")
        for item, days, _ in stagnation:
            lines.append(f"    → {item} 已{days}天无变化，需明确截止时间或降级处理")
        lines.append("")
    else:
        lines.append("  继续保持当前节奏")

    lines.append("")
    lines.append(f"📅 报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 60)

    # ========================================
    # 【新增】定时任务执行质量检查
    # ========================================
    lines.append("")
    lines.append("【六、定时任务执行质量检查】")
    lines.append("")
    if cron_err:
        lines.append(f"  ⚠️ 无法检查：{cron_err}")
    elif cron_rows:
        # 表头
        lines.append("  | 任务名称 | 调度规则 | 预期次数 | 实际次数 | 执行质量 |")
        lines.append("  |------|------|------|------|------|")
        for row in cron_rows:
            # 高亮异常项
            marker = "🔴" if "🔴" in row["quality"] else ("⚠️" if "⚠️" in row["quality"] else "  ")
            lines.append(
                f"  | {marker}{row['name']} | `{row['schedule']}` | {row['expected']} | {row['actual']} | {row['quality']} |"
            )
        lines.append("")
        # 异常汇总
        abnormal = [r for r in cron_rows if "🔴" in r["quality"] or "⚠️" in r["quality"]]
        if abnormal:
            lines.append("  【异常项】：")
            for r in abnormal:
                lines.append(f"    → {r['name']}：预期{r['expected']}次，实际{r['actual']}次")
        else:
            lines.append("  ✅ 所有定时任务执行正常")
    else:
        lines.append("⚠️ 暂无cron配置数据")

    lines.append("")
    lines.append(f"📅 报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 60)

    return "\n".join(lines)


def main():
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    yesterday = (today - timedelta(days=1)).strftime("%Y-%m-%d")

    print(f"[运营成长日报] 开始生成 {today_str}")

    # 1. 读取三级对比日期数据
    comp_dates = get_comparison_dates()
    recent_records_by_date = {}

    # 近3天数据
    for d in comp_dates.get("近3天", []):
        recs = load_progress(d)
        if recs:
            recent_records_by_date[d] = recs

    # 上周同天
    if comp_dates.get("上周同天"):
        d = comp_dates["上周同天"]
        recs = load_progress(d)
        if recs:
            recent_records_by_date[d] = recs

    # 前30天
    if comp_dates.get("前30天"):
        d = comp_dates["前30天"]
        recs = load_progress(d)
        if recs:
            recent_records_by_date[d] = recs

    print(f"[运营成长日报] 近3天：{comp_dates.get('近3天',[])}，上周同天：{comp_dates.get('上周同天')}，前30天：{comp_dates.get('前30天')}")

    # 2. 识别原地踏步
    stagnation = find_stagnation(recent_records_by_date)
    print(f"[运营成长日报] 发现原地踏步：{len(stagnation)}项")

    # 3. 检测模式问题
    concerns = detect_no_progress_pattern(recent_records_by_date)
    print(f"[运营成长日报] 待改进事项：{len(concerns)}项")

    # 4. 定时任务执行质量检查
    cron_rows, cron_err = check_cron_execution_quality(today_str)
    if cron_err:
        print(f"[运营成长日报] ⚠️ {cron_err}")
    else:
        print(f"[运营成长日报] cron执行质量：{len(cron_rows)}个任务已检查")

    # 5. 生成报告
    report = build_growth_report(today_str, recent_records_by_date, comp_dates, stagnation, concerns, cron_rows, cron_err)

    # 5. 写队列（JSON格式，供QQ识别type字段渲染）
    os.makedirs(QUEUE_DIR, exist_ok=True)
    filename = f"report_{today.strftime('%Y%m%d')}_0005_growth.json"
    filepath = os.path.join(QUEUE_DIR, filename)
    payload = {
        "type": "growth_report",
        "date": today.strftime("%Y-%m-%d"),
        "time": "00:05",
        "generated_by": "小马 🐴",
        "content": report
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[运营成长日报] 已写入：{filepath}")

    # 6. 保存 .md 到小马专属目录（防小龙冲突）
    os.makedirs(REPORT_DATA_DIR, exist_ok=True)
    md_filepath = os.path.join(REPORT_DATA_DIR, f"{today.strftime('%Y%m%d')}_growth_report.md")
    with open(md_filepath, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"[运营成长日报] .md已保存：{md_filepath}")

    # ========================================
    # 新增功能：自动写入改进项到专项管理文档（2026-06-10）
    # ========================================
    if concerns:
        print(f"[运营成长日报] 发现 {len(concerns)} 个待改进事项，自动写入专项管理文档")
        
        SPECIAL_PROJECTS_FILE = os.path.join(PROJECT_ROOT, "docs/owner/专项管理.md")
        
        if os.path.exists(SPECIAL_PROJECTS_FILE):
            with open(SPECIAL_PROJECTS_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 找到P2级专项部分
            p2_section_start = content.find("### P2级（日常优化）")
            if p2_section_start != -1:
                # 找到表格结束位置（下一个"---"）
                p2_section_end = content.find("\n---", p2_section_start)
                if p2_section_end == -1:
                    p2_section_end = len(content)
                
                # 构建新的改进项内容
                new_improvements_md = "\n\n**自动识别的改进项**：\n"
                for i, concern in enumerate(concerns, 1):
                    priority = "P0" if "严重" in concern or "紧急" in concern else "P1"
                    new_improvements_md += f"{i}. [{priority}] {concern}（截止：{(datetime.now() + timedelta(days=2 if priority == 'P0' else 5)).strftime('%Y-%m-%d')}）\n"
                
                # 插入改进项
                new_content = content[:p2_section_end] + new_improvements_md + content[p2_section_end:]
                
                # 写回文件
                with open(SPECIAL_PROJECTS_FILE, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                
                print(f"[运营成长日报] ✅ 已添加 {len(concerns)} 个改进项到专项管理文档")
            else:
                print("[运营成长日报] ⚠️ 未找到P2级专项部分，无法写入改进项")
        else:
            print(f"[运营成长日报] ⚠️ 专项管理文档不存在：{SPECIAL_PROJECTS_FILE}")
    else:
        print("[运营成长日报] ✅ 未发现需要改进的问题")

    return 0


if __name__ == "__main__":
    sys.exit(main())