#!/usr/bin/env python3
"""
统一路径配置模块

【分角色隔离体系完整规范 - 2026-05-15】

原则：
1. 代码/配置 → Git管理
2. 运行时输出 → 不Git + 强制角色隔离（三人生成的文件不冲突）

          Git? 隔离?
modules/   ✅   共用   (所有人同一份代码)
scripts/   ✅   共用
tests/     ✅   共用
docs/      ✅   共用
config/    ✅   半隔离  config/shared/共用 + config/{openclaw/hermes}/各配各的

data/      ❌   ✅隔离  三人各拉各的数据库/缓存/情绪
reports/   ❌   ✅隔离  reports/shared/共用（向阳闲聊录）/reports/{openclaw/hermes}/各发各的日报
logs/      ❌   ✅隔离  三人各打各的日志不打架
alerts/    ❌   ✅隔离  告警/通知
analysis_results/ ❌ ✅隔离  挖掘/分析结果

解决：
1. 小龙日报不会覆盖小马的
2. 三人各拉各的数据库，不会把谁的本地库冲掉
3. 真正共用的（向阳闲聊录）统一放 reports/shared/
"""

import os
import sys
from pathlib import Path

PLATFORM_OPENCLAW = "openclaw"
PLATFORM_HERMES = "hermes"
PLATFORM_TRAE = "trae"


def detect_platform() -> str:
    platforms = [PLATFORM_OPENCLAW, PLATFORM_HERMES, PLATFORM_TRAE]
    env_platform = os.environ.get("PLATFORM", "").lower()
    if env_platform in platforms:
        return env_platform

    try:
        skill_dir = Path(__file__).parent.parent.parent
        import subprocess
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True,
            text=True,
            cwd=skill_dir
        )
        branch = result.stdout.strip().lower()
        if branch in platforms:
            return branch
    except:
        pass

    cwd = os.getcwd().lower()
    if "trae" in cwd:
        return PLATFORM_TRAE
    elif "hermes" in cwd:
        return PLATFORM_HERMES
    elif "openclaw" in cwd:
        return PLATFORM_OPENCLAW

    return PLATFORM_OPENCLAW


def get_platform() -> str:
    return detect_platform()


def get_project_root() -> str:
    """获取项目根目录 (xy-investment-brain/)"""
    # 当前文件位置: skills/xy-inv-report/scripts/path_config.py
    # 项目根目录: /home/ubuntu/xy-investment-brain/
    # 路径: scripts/ → xy-inv-report/ → skills/ → 项目根
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def get_modules_path() -> str:
    return os.path.join(get_project_root(), "modules")


def get_scripts_path() -> str:
    return os.path.join(get_project_root(), "scripts")


def configure_path() -> None:
    project_root = get_project_root()
    modules_path = get_modules_path()
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    if modules_path not in sys.path:
        sys.path.insert(1, modules_path)
    # 技能拆分后：自动发现所有同级子技能的根目录，解决跨技能模块引用
    # 报告脚本依赖 xy-inv-tools/modules/core/、xy-inv-strategy/modules/strategy/ 等
    # 注意：报表脚本的 import 格式是 from modules.core.xxx，不是 from core.xxx
    # 因此需要加子技能根目录（skills/xy-inv-tools/），而不是 skills/xy-inv-tools/modules/
    skill_root = os.path.abspath(os.path.join(project_root, ".."))  # skills/xy-inv-report/scripts/../../.. → skills/
    if os.path.isdir(skill_root) and "skills" in skill_root:
        for item in sorted(os.listdir(skill_root)):
            if item == os.path.basename(project_root):  # 跳过自己（已在 sys.path[0]）
                continue
            sub_skill_dir = os.path.join(skill_root, item)
            if os.path.isdir(sub_skill_dir) and sub_skill_dir not in sys.path:
                sys.path.insert(2, sub_skill_dir)
            # 【2026-06-15 补充】处理从 db_helper 这种裸 import 场景
            # 部分子技能代码还用 from db_helper import 模式
            sub_modules = os.path.join(sub_skill_dir, "modules", "core")
            if os.path.isdir(sub_modules) and sub_modules not in sys.path:
                sys.path.insert(2, sub_modules)
            sub_modules2 = os.path.join(sub_skill_dir, "modules")
            if os.path.isdir(sub_modules2) and sub_modules2 not in sys.path:
                sys.path.insert(2, sub_modules2)


PROJECT_ROOT = get_project_root()
MODULES_PATH = get_modules_path()
SCRIPTS_PATH = get_scripts_path()

# 【2026-07-02 小马补全】让 xy-inv-report/modules/report/report_engine.py
# `from path_config import DB_PATH` 能解析到 xy-inv-tools/modules/core/path_config.py
# 的统一真相（58MB 真库），避免硬编码 skills/xy-inv-market-data/...
try:
    import importlib.util as _ilu
    # 用本文件内置的 get_project_root()，避免外部脚本注入错的 PROJECT_ROOT
    _true_root = get_project_root()
    _tools_core = os.path.join(_true_root, "skills", "xy-inv-tools", "modules", "core")
    _pc_path = os.path.join(_tools_core, "path_config.py")
    _spec = _ilu.spec_from_file_location("_xy_inv_tools_core_path_config", _pc_path)
    _mod = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    DB_PATH = _mod.DB_PATH
    get_db_path = _mod.get_db_path
except Exception as _e:
    raise RuntimeError(f"无法定位统一 DB_PATH（xy-inv-tools/core/path_config 加载失败: {_e}）")

_CURRENT_PLATFORM = get_platform()

# =====================================================
# 【核心】所有运行时输出统一按角色分子目录（除共享配置）
# =====================================================
# ⚠️  写文件必须用以下PATH常量！禁止自己硬编码到工程根目录！
# PLATFORM=openclaw →  data/openclaw/   logs/openclaw/   (小龙目录)
# PLATFORM=hermes   →  data/hermes/     logs/hermes/     (小马目录)
# PLATFORM=trae     →  data/trae/       logs/trae/       (小树目录)
# =====================================================
# ✅ 正确写法示例：
#    from path_config import DATA_PATH, LOGS_PATH, get_skill_dir
#    log_file = os.path.join(LOGS_PATH, "xxx.log")        # ✅  logs/openclaw/xxx.log
#    json_file = os.path.join(DATA_PATH, "xxx.json")      # ✅  data/openclaw/xxx.json
# ❌ 错误写法（导致冲突）：
#    log_file = "logs/xxx.log"         # ❌  写死根目录logs导致两端both added冲突
#    json_file = "data/xxx.json"       # ❌  写死根目录data导致两端both added冲突
# =====================================================
DATA_PATH = os.path.join(PROJECT_ROOT, "data", _CURRENT_PLATFORM)
CONFIG_PATH = os.path.join(PROJECT_ROOT, "config", _CURRENT_PLATFORM)

_REPORTS_ROOT = os.path.join(PROJECT_ROOT, "reports")
REPORTS_PATH = os.path.join(_REPORTS_ROOT, _CURRENT_PLATFORM)
REPORTS_SHARED_PATH = os.path.join(_REPORTS_ROOT, "shared")  # 向阳闲聊录共用

_LOGS_ROOT = os.path.join(PROJECT_ROOT, "logs")
LOGS_PATH = os.path.join(_LOGS_ROOT, _CURRENT_PLATFORM)

_PUSH_ROOT = os.path.join(DATA_PATH, "_push")
ALERTS_PATH = os.path.join(DATA_PATH, "_alerts")
ANALYSIS_RESULTS_PATH = os.path.join(DATA_PATH, "_analysis")
PUSH_QUEUE_PATH = os.path.join(_PUSH_ROOT, "queue")
PUSHED_PATH = os.path.join(_PUSH_ROOT, "pushed")

# 【2026-06-08 小龙新增】统一日志路径（参考小马v7架构）
DAILY_PROGRESS_PATH = os.path.join(LOGS_PATH, "daily_progress")

DEPRECATED_PATH = os.path.join(PROJECT_ROOT, "deprecated")

SHARED_CONFIG_PATH = os.path.join(PROJECT_ROOT, "config", "shared")


def get_unified_config_path() -> str:
    """
    【2026-05-19 小树统一规范】小龙/小马/小树 三人统一持仓配置路径
    唯一真值现在在 config/shared/unified_config.json（角色个人配置已删除，仅保留公共区一份）
    向后多级兼容查找顺序（按规范优先级）：
    1. CONFIG_PATH/unified_config.json - 角色自己的（若你新建则个人优先级最高，给你留灵活度）
    2. PROJECT_ROOT/config/unified_config.json - 根目录（兼容旧逻辑）
    3. SHARED_CONFIG_PATH/unified_config.json - 公共共用区 ←【当前默认唯一真值】小龙+小马+小树 都读这里同一份
    """
    role_config = os.path.join(CONFIG_PATH, "unified_config.json")
    if os.path.exists(role_config):
        return role_config
    root_config = os.path.join(PROJECT_ROOT, "config", "unified_config.json")
    if os.path.exists(root_config):
        return root_config
    shared_config = os.path.join(SHARED_CONFIG_PATH, "unified_config.json")
    return shared_config


def load_unified_config() -> dict:
    """按规范路径优先级读取统一配置"""
    import json
    path = get_unified_config_path()
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_push_channels_path() -> str:
    """
    推送渠道配置路径（各角色私有，规范优先级）
    1. CONFIG_PATH/push_channels.json - 角色自己的webhook（最高优先级）
    2. SHARED_CONFIG_PATH/push_channels.json - 公共区模板（不应该有个人私物）
    """
    role_channels = os.path.join(CONFIG_PATH, "push_channels.json")
    if os.path.exists(role_channels):
        return role_channels
    shared_channels = os.path.join(SHARED_CONFIG_PATH, "push_channels.json")
    return shared_channels


def ensure_dirs():
    dirs_to_create = [
        DATA_PATH, CONFIG_PATH, SHARED_CONFIG_PATH,
        REPORTS_PATH, REPORTS_SHARED_PATH,
        LOGS_PATH, ALERTS_PATH, ANALYSIS_RESULTS_PATH,
        PUSH_QUEUE_PATH, PUSHED_PATH,
        DAILY_PROGRESS_PATH  # 【2026-06-08 小龙新增】统一日志路径
    ]
    for dir_path in dirs_to_create:
        os.makedirs(dir_path, exist_ok=True)


def get_role_nickname(platform: str = None) -> str:
    role_map = {
        PLATFORM_OPENCLAW: "小龙 🦞",
        PLATFORM_HERMES: "小马 🐴",
        PLATFORM_TRAE: "小树 🌳"
    }
    p = platform if platform else _CURRENT_PLATFORM
    return role_map.get(p, f"未知角色 ({p})")


def print_path_spec_summary(use_colors: bool = True) -> None:
    """
    【润物细无声】运行时自动打印当前生效的角色+路径+Git规范
    - 小龙/小马不用人提醒，跑脚本自动就看到自己的角色+产物路径
    - 潜移默化自然记住，不需要专门开培训
    """
    B = "\033[1m" if use_colors else ""  # 粗体
    N = "\033[0m" if use_colors else ""
    I = "\033[90m" if use_colors else ""
    print(f"{B}📂 当前角色: {get_role_nickname()} ({_CURRENT_PLATFORM}){N}")
    print(f"   日报输出: reports/{_CURRENT_PLATFORM}/    {I}(三人各发各的，同名也不冲突){N}")
    print(f"   日志路径: logs/{_CURRENT_PLATFORM}/       {I}(务必提交Git，方便回溯失败原因){N}")
    print(f"   数据库:   data/{_CURRENT_PLATFORM}/*.db  {I}(.db大文件不提交，本地脚本fetch拉取){N}")
    print(f"   Git规范:  cat .gitignore                     {I}(什么该提交什么不该提交的完整定义){N}")
    print(f"   加新脚本: from path_config import print_path_spec_summary; print_path_spec_summary()")
    print()


configure_path()
