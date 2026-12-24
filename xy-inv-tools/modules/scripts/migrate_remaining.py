#!/usr/bin/env python3
import os
import shutil

def migrate_files(src_dir, dest_dir, file_patterns=None):
    if not os.path.exists(src_dir):
        return 0
    os.makedirs(dest_dir, exist_ok=True)
    count = 0
    for item in os.listdir(src_dir):
        src_path = os.path.join(src_dir, item)
        dest_path = os.path.join(dest_dir, item)
        if os.path.isdir(src_path):
            shutil.move(src_path, dest_path)
            count += len([f for f in os.listdir(dest_path) if f.endswith('.py')])
        elif file_patterns is None or any(item.endswith(p) for p in file_patterns):
            shutil.move(src_path, dest_path)
            count += 1
    return count

# 迁移 modules/ 目录
print("=== 迁移 modules/ ===")
total = 0

# xy-inv-tools
total += migrate_files("modules/core", "skills/xy-inv-tools/modules/core")
total += migrate_files("modules/utils", "skills/xy-inv-tools/modules/utils")
total += migrate_files("modules/account", "skills/xy-inv-tools/modules/account")
migrate_files(".", "skills/xy-inv-tools/modules", ["config_loader.py", "constants.py", "shadow_account_manager_v2.py"])

# xy-inv-market-data
total += migrate_files("modules/data", "skills/xy-inv-market-data/modules/data")
total += migrate_files("modules/data_fetch", "skills/xy-inv-market-data/modules/data_fetch")
total += migrate_files("modules/macro", "skills/xy-inv-market-data/modules/macro")
total += migrate_files("modules/market", "skills/xy-inv-market-data/modules/market")
total += migrate_files("modules/tushare", "skills/xy-inv-market-data/modules/tushare")
total += migrate_files("modules/watchlist", "skills/xy-inv-market-data/modules/watchlist")
migrate_files(".", "skills/xy-inv-market-data/modules", ["db_helper.py", "indicators.py"])

# xy-inv-strategy
total += migrate_files("modules/strategy", "skills/xy-inv-strategy/modules/strategy")
total += migrate_files("modules/trading", "skills/xy-inv-strategy/modules/trading")
total += migrate_files("modules/attribution", "skills/xy-inv-strategy/modules/attribution")
total += migrate_files("modules/opportunities", "skills/xy-inv-strategy/modules/opportunities")
migrate_files(".", "skills/xy-inv-strategy/modules", ["attribution_analyzer.py", "strategy_signals.py"])

# xy-inv-stock-analysis
total += migrate_files("modules/analysis", "skills/xy-inv-stock-analysis/modules/analysis")
total += migrate_files("modules/allocation", "skills/xy-inv-stock-analysis/modules/allocation")

# xy-inv-compliance
total += migrate_files("modules/risk", "skills/xy-inv-compliance/modules/risk")
total += migrate_files("modules/monitor", "skills/xy-inv-compliance/modules/monitor")
migrate_files(".", "skills/xy-inv-compliance/modules", ["alert_engine.py", "risk_manager.py"])

# xy-inv-report
total += migrate_files("modules/report", "skills/xy-inv-report/modules/report")
migrate_files(".", "skills/xy-inv-report/modules", ["report_engine.py"])

# xy-inv-communication
total += migrate_files("modules/debate", "skills/xy-inv-communication/modules/debate")
migrate_files(".", "skills/xy-inv-communication/modules", ["debate_engine.py"])

# xy-inv-learning
total += migrate_files("modules/learning", "skills/xy-inv-learning/modules/learning")

# xy-inv-memory
total += migrate_files("modules/memory", "skills/xy-inv-memory/modules/memory")
total += migrate_files("modules/agent", "skills/xy-inv-memory/modules/agent")

# 删除空的modules目录
if os.path.exists("modules"):
    shutil.rmtree("modules")

print(f"✅ modules/ 迁移完成，共 {total} 个文件")

# 迁移 scripts/ 目录
print("\n=== 迁移 scripts/ ===")
total = 0

# xy-inv-market-data
total += migrate_files("scripts/data", "skills/xy-inv-market-data/scripts/data")
total += migrate_files("scripts/monitors", "skills/xy-inv-market-data/scripts/monitors")

# xy-inv-report
total += migrate_files("scripts/reports", "skills/xy-inv-report/scripts/reports")
total += migrate_files("scripts/push_queue", "skills/xy-inv-report/scripts/push_queue")
migrate_files(".", "skills/xy-inv-report/scripts", ["push_daily_report.py", "push_weekly_report.py", "push_temp_message.py", "run_push_daemon.py", "gen_daily_strategy_report.py"])

# xy-inv-strategy
total += migrate_files("scripts/projects", "skills/xy-inv-strategy/scripts/projects")
migrate_files(".", "skills/xy-inv-strategy/scripts", ["scan_technical_indicators.py", "optimize_ma_strategy.py", "monitor_index_data.py"])

# xy-inv-learning
total += migrate_files("scripts/learning", "skills/xy-inv-learning/scripts/learning")

# xy-inv-tools
total += migrate_files("scripts/account", "skills/xy-inv-tools/scripts/account")
total += migrate_files("scripts/operations", "skills/xy-inv-tools/scripts/operations")
total += migrate_files("scripts/network", "skills/xy-inv-tools/scripts/network")
total += migrate_files("scripts/migrations", "skills/xy-inv-tools/scripts/migrations")
total += migrate_files("scripts/maintenance", "skills/xy-inv-tools/scripts/maintenance")
migrate_files(".", "skills/xy-inv-tools/scripts", ["check_git_sync.py", "ma_git_merge_and_study.py", "ma_git_push_all.py", "process_queue.py"])

# xy-inv-stock-analysis
total += migrate_files("scripts/analysis", "skills/xy-inv-stock-analysis/scripts/analysis")

# xy-inv-trading
total += migrate_files("scripts/trading", "skills/xy-inv-tools/scripts/trading")

# 删除空的scripts目录
if os.path.exists("scripts") and len(os.listdir("scripts")) == 0:
    shutil.rmtree("scripts")

print(f"✅ scripts/ 迁移完成，共 {total} 个文件")

# 迁移 tools/ 目录
print("\n=== 迁移 tools/ ===")
total = 0
total += migrate_files("tools", "skills/xy-inv-tools/scripts")
print(f"✅ tools/ 迁移完成，共 {total} 个文件")

print("\n🎉 所有剩余文件迁移完成！")

if os.path.exists("scripts/generate_cron_configs.py"):
    os.remove("scripts/generate_cron_configs.py")
    print("清理临时脚本")
