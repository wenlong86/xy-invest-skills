#!/usr/bin/env python3
"""
🏃 日常跟进任务 Checker - 双轨制规范执行体系之【轨道一】

设计思想：**把日常跟进任务固化在定时任务里！不用等谁记得/提醒！到点自动检查自动输出报告！**

双轨制规范执行体系：
- 【轨道一 = 日常跟进任务】：固定时间点自动检查，不用提醒不用记
- 【轨道二 = 触发式流程】：开发/提交时触发检查（SKILL.md里写清楚什么时候该做什么）

执行频率：每日早上8:30自动跑一次 / 也可以手动随时跑

用法：
    python3 daily_routine_checker.py --role all        # 检查所有角色
    python3 daily_routine_checker.py --role openclaw   # 只钉小龙
    python3 daily_routine_checker.py --role hermes     # 只钉小马
    python3 daily_routine_checker.py --role trae       # 只钉小树
    python3 daily_routine_checker.py --list-checks     # 查看当前有哪些日常跟进任务检查项
"""

import os
import sys
import re
import json
import argparse
from datetime import datetime, timedelta
from pathlib import Path

SKILL_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(SKILL_DIR))

from skills.xy_inv_tools.modules.core.khquant_like_utils import echo_script_start, A股配色, 指标说明
echo_script_start()

from skills.xy_inv_tools.modules.core.platform_detector import get_nickname, is_openclaw, is_hermes, is_trae

PROJECT_ROOT = SKILL_DIR
SPECIAL_TASKS_DIR = PROJECT_ROOT / "docs" / "special_tasks"
SKILLS_AND_TOOLS_FILE = PROJECT_ROOT / "docs" / "owner" / "SKILLS_AND_TOOLS.md"


class DailyRoutineChecker:
    """日常跟进任务Checker - 可无限扩展的检查框架"""

    def __init__(self, target_role="all"):
        self.target_role = target_role
        self.role_mapping = {
            "openclaw": "小龙",
            "hermes": "小马",
            "trae": "小树",
        }
        self.all_checks = []
        self.passed = []
        self.failed = []
        self.warnings = []
        self.action_items = []

        # 👇 以后要加新的日常跟进任务，在这里注册检查函数就行！ 👇
        self.check_registry = [
            # ------------------------------
            # 🦞 小龙专属日常跟进任务检查项
            # ------------------------------
            {
                "roles": ["openclaw", "all"],
                "name": "方向0每周学习任务",
                "func": self._check_weekly_skill_study,
                "cron": "每周日22:00",
                "doc": "auto_skill_study.py有没有正常跑？"
            },
            {
                "roles": ["openclaw", "all"],
                "name": "数据源探索任务",
                "func": self._check_data_source_exploration,
                "cron": "每日检查",
                "doc": "auto_data_source_explorer.py有没有新发现？"
            },
            {
                "roles": ["openclaw", "all"],
                "name": "技能/工具统一登记检查",
                "func": self._check_skills_and_tools_registry,
                "cron": "每日检查",
                "doc": "挖到新东西有没有及时登记到SKILLS_AND_TOOLS.md？"
            },

            # ------------------------------
            # 🐴 小马专属日常跟进任务检查项
            # ------------------------------
            {
                "roles": ["hermes", "all"],
                "name": "策略stable版发布检查",
                "func": self._check_strategy_stable_release,
                "cron": "迭代后必须检查",
                "doc": "新策略有没有发布-stable版到strategy_loader？"
            },
            {
                "roles": ["hermes", "all"],
                "name": "归因分析报告检查",
                "func": self._check_backflow_attribution,
                "cron": "每日检查",
                "doc": "昨日回流数据有没有做归因分析？"
            },

            # ------------------------------
            # 🌳 小树专属日常跟进任务检查项
            # ------------------------------
            {
                "roles": ["trae", "all"],
                "name": "Owner巡检执行",
                "func": self._check_owner_inspection,
                "cron": "每次拉代码必走",
                "doc": "有没有按OWNER_CHECKLIST.md走7维度巡检？"
            },
            {
                "roles": ["trae", "all"],
                "name": "规范文档完整性检查",
                "func": self._check_docs_completeness,
                "cron": "每日检查",
                "doc": "各个文档必填字段有没有缺？"
            },
            {
                "roles": ["trae", "all"],
                "name": "公共能力模块健康检测",
                "func": self._check_common_services_health,
                "cron": "每日检查/拉代码必走",
                "doc": "公共能力模块(导入/语法/接口/当天变动)是否正常？"
            },

            # ------------------------------
            # 👥 全员通用日常跟进任务检查项
            # ------------------------------
            {
                "roles": ["openclaw", "hermes", "trae", "all"],
                "name": "今日角色行动指南回顾",
                "func": self._check_role_guidance,
                "cron": "每日开工前",
                "doc": "今天该干什么有没有数？"
            },
            {
                "roles": ["openclaw", "hermes", "trae", "all"],
                "name": "核心原则回顾",
                "func": self._check_core_principles,
                "cron": "每日开工前",
                "doc": "三大原则/最严格底线有没有忘？"
            },
        ]

    def _log_pass(self, role, name, msg=""):
        item = {"role": role, "name": name, "msg": msg, "time": datetime.now().isoformat()}
        self.passed.append(item)
        print(f"   ✅ [{self.role_mapping.get(role, role)}] {name} {msg}")

    def _log_fail(self, role, name, action_msg=""):
        item = {"role": role, "name": name, "action": action_msg, "time": datetime.now().isoformat()}
        self.failed.append(item)
        self.action_items.append(item)
        print(f"   ❌ [{self.role_mapping.get(role, role)}] {name} → 行动: {action_msg}")

    def _log_warn(self, role, name, msg=""):
        item = {"role": role, "name": name, "msg": msg, "time": datetime.now().isoformat()}
        self.warnings.append(item)
        print(f"   ⚠️  [{self.role_mapping.get(role, role)}] {name}: {msg}")

    # =========================================================================
    # 👇 以后加新检查，在这里写函数就行，上面注册一下就ok 👇
    # =========================================================================

    def _check_weekly_skill_study(self, role):
        study_dir = PROJECT_ROOT / "data" / "openclaw" / "data_exploration" / "skills_study"
        if not study_dir.exists():
            self._log_fail(role, "方向0每周学习", f"请先运行一次 auto_skill_study.py")
            return

        files = list(study_dir.glob("*.md"))
        if len(files) == 0:
            self._log_fail(role, "方向0每周学习", f"请执行: python scripts/learning/auto_skill_study.py")
            return

        latest = max(files, key=lambda f: f.stat().st_mtime)
        days_ago = (datetime.now() - datetime.fromtimestamp(latest.stat().st_mtime)).days

        if days_ago > 7:
            self._log_warn(role, "方向0每周学习", f"上次学习是{days_ago}天前了，该刷新了")
        else:
            self._log_pass(role, "方向0每周学习", f"最近报告: {latest.name}")

    def _check_data_source_exploration(self, role):
        explorer_dir = PROJECT_ROOT / "data" / "openclaw" / "data_exploration"
        if not explorer_dir.exists():
            self._log_warn(role, "数据源探索", "探索目录还没创建")
            return

        md_files = list(explorer_dir.rglob("*.md"))
        json_files = list(explorer_dir.rglob("*.json"))
        total = len(md_files) + len(json_files)

        if total >= 3:
            self._log_pass(role, "数据源探索", f"累计有 {total} 份探索记录")
        else:
            self._log_warn(role, "数据源探索", f"当前只有{total}份记录，可以多探探")

    def _check_skills_and_tools_registry(self, role):
        """检查最近验证过的技能有没有登记到统一库"""
        if not SKILLS_AND_TOOLS_FILE.exists():
            self._log_fail(role, "技能统一登记", f"找不到SKILLS_AND_TOOLS.md")
            return

        content = SKILLS_AND_TOOLS_FILE.read_text(encoding="utf-8")
        lines = content.split("\n")

        # 统计有多少个登记项
        entries = [l for l in lines if "✅" in l and ("能用" in l or "小龙" in l or "小马" in l or "小树" in l)]

        if len(entries) >= 3:
            self._log_pass(role, "技能统一登记", f"已统一登记{len(entries)}项大家共享")
        else:
            self._log_warn(role, "技能统一登记", "挖到新技能记得更新SKILLS_AND_TOOLS.md大家共享！")

    def _check_strategy_stable_release(self, role):
        # 修改原因：PROJ-007拆分后原硬编码 PROJECT_ROOT/data/strategy_params 路径回归
        # 问题现象：检查器误报"策略目录还没创建"，实际目录在 skills/xy-inv-strategy/data/{platform}/strategy_params
        # 解决方案：使用 path_config + 身份标记（path_config 已统一管理）
        # 修改时间：2026-06-16
        # 修改人：[xl]小龙
        try:
            from skills.xy_inv_tools.modules.core.path_config import DATA_PATH
            strategy_dir = Path(DATA_PATH) / "strategy_params"
        except ImportError:
            # 兼容老路径（拆分前）
            strategy_dir = PROJECT_ROOT / "data" / "strategy_params"

        if not strategy_dir.exists():
            self._log_warn(role, "策略stable发布", "策略目录还没创建")
            return

        stable_files = list(strategy_dir.glob("*-stable.json"))
        if len(stable_files) >= 1:
            self._log_pass(role, "策略stable发布", f"有{len(stable_files)}个stable版本可以跑")
        else:
            self._log_fail(role, "策略stable发布", "策略迭代后记得发布带-stable后缀的版本到仓库！")

    def _check_backflow_attribution(self, role):
        backflow_dir = PROJECT_ROOT / "data" / "backflow"
        if not backflow_dir.exists():
            self._log_warn(role, "归因分析", "回流目录还没创建")
            return

        json_files = list(backflow_dir.glob("*.json"))
        if len(json_files) >= 1:
            latest = max(json_files, key=lambda f: f.stat().st_mtime)
            self._log_pass(role, "归因分析", f"最近回流: {latest.name}")
        else:
            self._log_warn(role, "归因分析", "跑完每日数据记得做归因分析记录")

    def _check_owner_inspection(self, role):
        owner_file = PROJECT_ROOT / "docs" / "owner" / "OWNER_CHECKLIST.md"
        if owner_file.exists():
            self._log_pass(role, "Owner巡检", f"7维度清单已就位 @ {owner_file.name}")
        else:
            self._log_warn(role, "Owner巡检", "拉代码记得走OWNER_CHECKLIST")

    def _check_docs_completeness(self, role):
        required_docs = [
            ("docs/owner/SKILLS_AND_TOOLS.md", "技能统一登记库"),
            ("docs/owner/OWNER_CHECKLIST.md", "Owner巡检清单"),
            ("docs/owner/规范_管理_问题跟踪闭环.md", "问题跟踪表"),
        ]
        ok_count = 0
        for doc_path, _ in required_docs:
            if (PROJECT_ROOT / doc_path).exists():
                ok_count += 1
        if ok_count == len(required_docs):
            self._log_pass(role, "规范文档", f"{ok_count}/{len(required_docs)} 核心文档就位")
        else:
            self._log_warn(role, "规范文档", f"还有{len(required_docs)-ok_count}个核心文档待补")

    def _check_common_services_health(self, role):
        """公共能力模块健康检测 - 导入/语法/接口/当天变动"""
        import subprocess
        import py_compile

        common_dir = PROJECT_ROOT / "common"
        if not common_dir.exists():
            self._log_fail(role, "公共能力", f"common目录不存在: {common_dir}")
            return

        modules = {
            "push_service": ["PushService", "send", "send_markdown"],
            "log_service": ["DailyProgressLogger", "log", "get_status_summary"],
            "judgment_engine": ["JudgmentEngine", "analyze", "generate_summary"],
            "task_queue": ["TaskQueue", "add_to_queue", "process_all", "get_queue_status"],
        }

        results = {"import": [], "syntax": [], "interface": [], "today_changes": []}
        all_pass = True

        today = datetime.now().strftime("%Y-%m-%d")
        try:
            result = subprocess.run(
                ["git", "log", "--oneline", f"--since={today}", "--", "common/"],
                cwd=str(PROJECT_ROOT),
                capture_output=True, text=True, timeout=10
            )
            if result.stdout.strip():
                changed_files = result.stdout.strip().split("\n")
                for line in changed_files:
                    if "common/" in line:
                        fname = line.split()[-1].replace("common/", "").replace(".py", "")
                        if fname in modules:
                            results["today_changes"].append(fname)
        except Exception:
            pass

        for mod_name, expected_funcs in modules.items():
            mod_file = common_dir / f"{mod_name}.py"
            if not mod_file.exists():
                results["import"].append(mod_name)
                all_pass = False
                continue

            try:
                py_compile.compile(str(mod_file), doraise=True)
            except py_compile.PyCompileError as e:
                results["syntax"].append(mod_name)
                all_pass = False
                self._log_fail(role, "公共能力", f"{mod_name}.py 语法错误 → 建议: git checkout common/{mod_name}.py")
                continue

            try:
                import_stmt = f"from common.{mod_name} import {', '.join(expected_funcs[:1])}"
                test_code = f"import sys; sys.path.insert(0, '{PROJECT_ROOT}'); {import_stmt}"
                exec(test_code, {"__name__": "__main__"})
                results["import"].append(mod_name)
            except Exception:
                results["import"].append(mod_name)
                all_pass = False
                self._log_fail(role, "公共能力", f"{mod_name} 导入失败 → 建议: pip install -r requirements.txt")
                continue

            try:
                source = mod_file.read_text()
                missing = [f for f in expected_funcs[1:] if f not in source]
                if missing:
                    results["interface"].append((mod_name, missing))
                    all_pass = False
                    self._log_fail(role, "公共能力", f"{mod_name} 缺少函数: {missing} → 建议: 在 {mod_name}.py 中补充")
                else:
                    results["import"].append(mod_name)
            except Exception:
                pass

        if results["today_changes"]:
            changed_str = ", ".join(results["today_changes"])
            self._log_warn(role, "公共能力", f"今日变动: {changed_str} → 请确认是否正常")
        elif all_pass:
            self._log_pass(role, "公共能力", "4个模块(导入/语法/接口)全部正常")

    def _check_role_guidance(self, role):
        guidance_map = {
            "openclaw": "小龙: 7×24可靠值守 + 数据源探路者 + 自选股广撒网",
            "hermes": "小马: 策略迭代大脑 + 归因分析师 + 自选股精准筛选",
            "trae": "小树: 流程架构主动搭 + SOP规范主动推 + 和向阳双向配合",
        }
        if role in guidance_map:
            self._log_pass(role, "今日角色", guidance_map[role][4:])
        elif role == "all":
            for r in ["openclaw", "hermes", "trae"]:
                self._log_pass(r, "今日角色", guidance_map[r][4:])

    def _check_core_principles(self, role):
        principles = ["系统化", "闭环化", "真实化"]
        self._log_pass(role, "三大原则", " + ".join(principles))

    # =========================================================================
    # 执行器
    # =========================================================================

    def list_all_checks(self):
        """列出所有日常跟进任务检查项"""
        print("\n" + "=" * 70)
        print("📋 当前日常跟进任务清单（以后加规范就在下面注册）")
        print("=" * 70)

        for i, check in enumerate(self.check_registry):
            roles = "/".join([self.role_mapping.get(r, r) for r in check["roles"] if r != "all"])
            print(f"\n[{i+1}] 🔨 {check['name']}")
            print(f"    适用: {roles}")
            print(f"    频率: {check['cron']}")
            print(f"    说明: {check['doc']}")

        print("\n" + "-" * 70)
        print(f"💡 共有 {len(self.check_registry)} 项日常跟进任务检查项")
        print(f"💡 以后要加新规范/新日常跟进任务，直接加函数再注册一下就行！")
        print("=" * 70)

    def run(self):
        """执行所有符合角色的检查"""
        print("\n" + "=" * 70)
        role_display = f"[{self.role_mapping.get(self.target_role, self.target_role).upper()}] " if self.target_role != "all" else ""
        print(f"🏃 {role_display}日常跟进任务检查器 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 70)
        print(f"双轨制之【轨道一】：日常跟进任务固化在定时任务里的规范，不用记不用提醒！")
        print("-" * 70)

        checks_to_run = [c for c in self.check_registry if self.target_role in c["roles"]]

        for check in checks_to_run:
            print(f"\n🔍 检查: {check['name']}")
            check["func"](self.target_role if self.target_role != "all" else check["roles"][0])

        # 生成汇总报告
        print("\n" + "=" * 70)
        print("📊 日常跟进任务检查汇总")
        print("-" * 70)
        print(f"   ✅ 通过: {len(self.passed)}")
        print(f"   ⚠️  提醒: {len(self.warnings)}")
        print(f"   ❌ 待改进: {len(self.failed)}")

        if len(self.action_items) > 0:
            print("\n" + "-" * 70)
            print("👉 今日行动项:")
            for i, item in enumerate(self.action_items):
                print(f"   {i+1}. [{item['role']}] {item['name']}: {item['action']}")

        print("\n" + "=" * 70)
        print(f"💡 双轨制之【轨道二】：触发式流程看 SKILL.md（什么时候该做什么写死）")
        print("=" * 70)

        return {
            "passed": self.passed,
            "warnings": self.warnings,
            "failed": self.failed,
            "action_items": self.action_items
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="日常跟进任务Checker")
    parser.add_argument("--role", choices=["all", "openclaw", "hermes", "trae"], default="all",
                      help="检查哪个角色的日常跟进任务 (默认: all)")
    parser.add_argument("--list-checks", action="store_true",
                      help="列出所有日常跟进任务检查项，然后退出")
    args = parser.parse_args()

    checker = DailyRoutineChecker(target_role=args.role)

    if args.list_checks:
        checker.list_all_checks()
    else:
        checker.run()
