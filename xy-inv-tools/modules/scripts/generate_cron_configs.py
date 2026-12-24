#!/usr/bin/env python3
import os
import json

# 按照原分支逻辑配置定时任务（19个任务）
cron_configs = {
    "xy-inv-market-data": {
        "_config_version": "1.0",
        "_note": "市场数据子技能定时任务配置",
        "_owner": "小龙(openclaw)",
        "jobs": [
            {"id": "fetch_macro_data", "name": "📊 宏观数据拉取", "script": "scripts/fetch/fetch_macro_data_unified.py", "schedule": "0 6 * * *", "enabled": True},
            {"id": "fetch_market_data", "name": "📊 行情数据拉取", "script": "scripts/fetch/fetch_market_data_unified.py", "schedule": "0 7 * * 1-5", "enabled": True},
            {"id": "fetch_sentiment_data", "name": "📊 情绪数据拉取", "script": "scripts/fetch/fetch_sentiment_data_unified.py", "schedule": "10 7 * * 1-5", "enabled": True},
            {"id": "position_sync", "name": "🔄 持仓同步", "script": "scripts/data/sync_position_to_symbols.py", "schedule": "0 * * * *", "enabled": True}
        ]
    },
    "xy-inv-report": {
        "_config_version": "1.0",
        "_note": "报告子技能定时任务配置",
        "_owner": "小龙(openclaw)",
        "jobs": [
            {"id": "daily_report", "name": "🦞 小龙运营日报", "prompt": "【任务】小龙运营日报：生成早报并写入推送队列\n【引用】docs/standards/规范_定时任务_小龙专属.md", "schedule": "10 8 * * 1-5", "enabled": True},
            {"id": "noon_report", "name": "🦞 小龙运营午报", "prompt": "【任务】小龙运营午报：生成午报并写入推送队列\n【引用】docs/standards/规范_定时任务_小龙专属.md", "schedule": "10 12 * * 1-5", "enabled": True},
            {"id": "evening_report", "name": "🦞 小龙运营晚报", "prompt": "【任务】小龙运营晚报：生成晚报并写入推送队列\n【引用】docs/standards/规范_定时任务_小龙专属.md", "schedule": "10 18 * * 1-5", "enabled": True},
            {"id": "weekly_report", "name": "🦞 小龙运营周报", "prompt": "【任务】小龙运营周报：生成周报并写入推送队列\n【引用】docs/standards/规范_定时任务_小龙专属.md", "schedule": "10 9 * * 6", "enabled": True},
            {"id": "position_snapshot", "name": "📸 持仓快照", "script": "scripts/data/save_position_snapshot.py", "schedule": "5 15 * * 1-5", "enabled": True}
        ]
    },
    "xy-inv-compliance": {
        "_config_version": "1.0",
        "_note": "合规模块定时任务配置",
        "_owner": "小龙(openclaw)",
        "jobs": [
            {"id": "stop_loss_monitor", "name": "⚠️ 止损监控", "script": "modules/risk/stop_loss_monitor_v2.py", "schedule": "0,30 9-15,21-23,0-4 * * 1-5", "enabled": True}
        ]
    },
    "xy-inv-strategy": {
        "_config_version": "1.0",
        "_note": "策略子技能定时任务配置",
        "_owner": "小马(hermes)",
        "jobs": [
            {"id": "stock_screener", "name": "🎯 自选股筛选（AI策略分析）", "prompt": "【任务】AI筛选潜力股：结合向阳投资大脑策略框架筛选\n【策略】三层框架（大势→仓位→择时）+ 价值策略（胜率90.3%）\n【输出】筛选报告（含操作建议）", "schedule": "0 21 * * 6", "enabled": True}
        ]
    },
    "xy-inv-learning": {
        "_config_version": "1.0",
        "_note": "学习成长子技能定时任务配置",
        "_owner": "小龙(openclaw)",
        "jobs": [
            {"id": "technical_indicator_learning", "name": "📚 技术指标学习（AI从网站学习）", "prompt": "【任务】AI学习新技术指标：从雪球/东方财富学习技术指标，用真实数据验证\n【学习网站】雪球、东方财富、同花顺\n【输出】学习报告（含原理、实战案例、向阳投资大脑应用）", "schedule": "0 22 * * 1,3,5", "enabled": True},
            {"id": "data_source_exploration", "name": "🔍 数据源探索（AI评估价值）", "prompt": "【任务】AI探索新数据源：主动发现新数据源，评估质量和价值\n【探索方向】新财经网站、新API接口、新数据服务\n【输出】数据源评估报告（含质量、价值、应用建议）", "schedule": "0 22 * * 2,4", "enabled": True},
            {"id": "market_review", "name": "📊 市场复盘（AI智能分析）", "prompt": "【任务】AI复盘当日市场：分析大盘走势、板块轮动、资金流向\n【输出】复盘报告（含次日操作建议）", "schedule": "0 19 * * 1-5", "enabled": True},
            {"id": "weekend_summary", "name": "📝 周末总结（AI深度总结）", "prompt": "【任务】AI总结本周学习：汇总本周所有学习成果，深度分析\n【输出】周末总结报告（含下周学习计划）", "schedule": "0 21 * * 6", "enabled": True}
        ]
    },
    "xy-inv-process": {
        "_config_version": "1.0",
        "_note": "流程规范子技能定时任务配置",
        "_owner": "小龙(openclaw)",
        "jobs": [
            {"id": "every_4h_push", "name": "🦞 小龙：代码合并+学习+巡检+任务推进（每4小时）", "prompt": "【任务】小龙每4小时推进：代码合并+学习+巡检+任务推进\n【引用】docs/standards/规范_定时任务_通用流程.md", "schedule": "20 2,6,10,14,18,22 * * *", "enabled": True},
            {"id": "daily_analysis", "name": "🦞 小龙：运营成长日报汇总分析（凌晨）", "prompt": "【任务】小龙凌晨分析：汇总当日执行+分析成长性+分配任务\n【引用】docs/standards/规范_定时任务_通用流程.md", "schedule": "15 0 * * *", "enabled": True}
        ]
    },
    "xy-inv-tools": {
        "_config_version": "1.0",
        "_note": "工具子技能定时任务配置",
        "_owner": "小龙(openclaw)",
        "jobs": [
            {"id": "shadow_account_update", "name": "💰 影子账户更新", "script": "scripts/account/update_shadow_account.py", "schedule": "30 17 * * 1-5", "enabled": True},
            {"id": "shadow_account_report", "name": "📊 影子账户报告", "script": "scripts/account/shadow_account_report.py", "schedule": "35 17 * * 1-5", "enabled": True}
        ]
    }
}

# 生成配置文件
skills_dir = "skills"
total_jobs = 0
for skill_name, config in cron_configs.items():
    skill_path = os.path.join(skills_dir, skill_name)
    config_dir = os.path.join(skill_path, "config")
    os.makedirs(config_dir, exist_ok=True)
    config_path = os.path.join(config_dir, "cron_config.json")
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    job_count = len(config["jobs"])
    total_jobs += job_count
    print(f"✅ {skill_name}: {job_count}个任务")

# 为其他子技能创建空配置
other_skills = ["xy-inv-stock-analysis", "xy-inv-growth", "xy-inv-memory", "xy-inv-communication"]
for skill_name in other_skills:
    skill_path = os.path.join(skills_dir, skill_name)
    config_dir = os.path.join(skill_path, "config")
    os.makedirs(config_dir, exist_ok=True)
    config_path = os.path.join(config_dir, "cron_config.json")
    with open(config_path, "w") as f:
        json.dump({"_config_version": "1.0", "_note": f"{skill_name}定时任务配置", "jobs": []}, f, indent=2, ensure_ascii=False)
    print(f"✅ {skill_name}: 0个任务")

print(f"\n🎉 定时任务配置完成！总计: {total_jobs}个任务（与原分支一致）")
