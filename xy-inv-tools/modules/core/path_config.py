#!/usr/bin/env python3
"""
向阳投资大脑 — 统一路径配置
职责：所有脚本路径基准的唯一来源，避免硬编码不一致

历史教训（2026-06-28）：
- 之前多个脚本各自硬编码 investment_brain.db 路径，指向 0 字节空文件
- 历史软链断了之后，没人重建，导致全系统静默使用空 DB
- 创建本文件做 single source of truth，任何脚本都应该 `from path_config import DATA_PATH, DB_PATH`

向阳原话（2026-06-28）：
"确认你不做就是我的责任" — 这意味着我必须主动收敛所有路径到单点，不能等出事了再修
"""

import os
import sys

# 本文件在 skills/xy-inv-tools/modules/core/path_config.py
# 向上 5 层到仓库根：core -> modules -> xy-inv-tools -> skills -> xy-investment-brain
_THIS = os.path.abspath(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(_THIS)))))

# 唯一数据目录（仓库根 data/）
DATA_DIR = os.path.join(REPO_ROOT, "data")
# 【2026-07-02 第34轮 小马 ISSUE-099 修复】老路径仍有 20 个文件用 `from path_config import DATA_PATH`
# PROJ-007 拆分时 path_config 移位后引用未批量更新，这里加 1 行 shim 让老引用继续工作。
DATA_PATH = DATA_DIR

# 报告目录（生成日报/午报/晚报）
REPORTS_DIR = os.path.join(DATA_DIR, "openclaw", "reports")
REPORTS_ARCHIVE_DIR = os.path.join(REPORTS_DIR, "archive")

# 各子目录
HERMES_DIR = os.path.join(DATA_DIR, "hermes")
OPENCLAW_DIR = os.path.join(DATA_DIR, "openclaw")

# 【2026-07-02 小马补全别名】下游脚本（如 xy-inv-report/modules/report/report_engine.py）
# 还会 `from skills.xy_inv_tools.modules.core.path_config import PROJECT_ROOT/LOGS_PATH/REPORTS_PATH`
# 这里补出与 xy-inv-report/scripts/path_config.py 同名的别名，避免再散落硬编码。
PROJECT_ROOT = REPO_ROOT
LOGS_PATH = os.path.join(REPO_ROOT, "logs", "openclaw")
REPORTS_PATH = os.path.join(REPO_ROOT, "reports", "openclaw")

# 唯一数据库路径（真库在 skills/xy-inv-market-data/data/hermes/investment_brain.db，58MB）
# 2026-06-28 重大修正：之前以为真库在仓库根 data/hermes/，但实际全功能库（35万K线+影子账户+宏观+情绪+symbol映射）在 xy-inv-market-data/
# 仓库根那个只有 market_klines 表（25万K线），是精简版，不能满足策略/风控/选股需求
DB_PATH = os.path.join(REPO_ROOT, "skills", "xy-inv-market-data", "data", "hermes", "investment_brain.db")

# 兼容旧代码：保留 investment_brain.db 作为常量名（避免散落字符串）
DB_FILENAME = "investment_brain.db"

# 统一配置路径（2026-06-29 新增，补全 portfolio_config_reader.py 依赖）
# CONFIG_PATH 指向 skills/xy-inv-tools/config/（因为 unified_config.json 在这里）
_CONFIG_THIS = os.path.abspath(__file__)
_SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_CONFIG_THIS)))  # core->modules->xy-inv-tools
CONFIG_PATH = os.path.join(_SKILL_ROOT, "config")
SHARED_CONFIG_PATH = os.path.join(_SKILL_ROOT, "config", "shared")

# 历史 0 字节空文件路径（仅为提示，不要再写数据到这些路径）
DEPRECATED_EMPTY_PATHS = [
    os.path.join(DATA_DIR, DB_FILENAME),  # data/investment_brain.db（链断了的 0 字节空壳）
    os.path.join(REPO_ROOT, "skills", "xy-inv-compliance", "data", DB_FILENAME),
]

# 历史精简版库（只有 market_klines 表，25万K线），不能用于策略/风控/选股
# 仅作为只读数据源备份使用，业务写入请用 DB_PATH
LEGACY_REDUCED_DB = os.path.join(HERMES_DIR, DB_FILENAME)


def get_unified_config_path() -> str:
    """
    获取统一配置文件路径（规范优先级）
    1. CONFIG_PATH/unified_config.json - 角色自己的
    2. REPO_ROOT/config/unified_config.json - 仓库根目录
    3. SHARED_CONFIG_PATH/unified_config.json - 公共区（默认）
    """
    import os as _os
    role_config = os.path.join(CONFIG_PATH, "unified_config.json")
    if _os.path.exists(role_config):
        return role_config
    root_config = os.path.join(REPO_ROOT, "config", "unified_config.json")
    if _os.path.exists(root_config):
        return root_config
    shared_config = os.path.join(SHARED_CONFIG_PATH, "unified_config.json")
    return shared_config


def load_unified_config() -> dict:
    """按规范路径优先级读取统一配置"""
    import json
    path = get_unified_config_path()
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def ensure_dirs() -> None:
    """确保所有需要的目录存在（不创建数据库文件）"""
    for d in [DATA_DIR, HERMES_DIR, OPENCLAW_DIR, REPORTS_DIR, REPORTS_ARCHIVE_DIR]:
        os.makedirs(d, exist_ok=True)


# 【2026-07-02 小马修复】兼容别名：xy-inv-report 等子技能仍依赖此模块导出 configure_path
# 历史：2026-06-28 路径收敛后，xy-inv-tools/core/path_config 不再实现 configure_path，
# 但 xy-inv-report/modules/report/report_engine.py 仍写
#   `from skills.xy_inv_tools.modules.core.path_config import configure_path`
# 导致日报生成连续 5 天（06-28 ~ 07-02）失败。为不动 report_engine.py，
# 在此处补一个等价实现：把项目根 + 各 skills 子技能根插入 sys.path。
def configure_path() -> None:
    """
    等价于 skills/xy-inv-report/scripts/path_config.py 中的 configure_path：
    - 把项目根（xy-investment-brain/）插入 sys.path
    - 把 skills/ 下所有子技能目录插入 sys.path（用于跨技能裸模块引用）
    """
    project_root = REPO_ROOT
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    skills_root = os.path.join(project_root, "skills")
    if os.path.isdir(skills_root):
        for item in sorted(os.listdir(skills_root)):
            sub_skill_dir = os.path.join(skills_root, item)
            if os.path.isdir(sub_skill_dir) and sub_skill_dir not in sys.path:
                sys.path.insert(2, sub_skill_dir)
            sub_modules = os.path.join(sub_skill_dir, "modules", "core")
            if os.path.isdir(sub_modules) and sub_modules not in sys.path:
                sys.path.insert(2, sub_modules)
            sub_modules2 = os.path.join(sub_skill_dir, "modules")
            if os.path.isdir(sub_modules2) and sub_modules2 not in sys.path:
                sys.path.insert(2, sub_modules2)


def get_db_path() -> str:
    """获取当前唯一数据库路径。如果真库不存在则抛出明确错误，而不是悄悄新建空库"""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"真库不存在: {DB_PATH}\n"
            f"检查项：\n"
            f"  1. 是否需要从备份恢复？\n"
            f"  2. 是否上次删除后没重建？\n"
            f"  3. 历史上的 0 字节空壳（{DEPRECATED_EMPTY_PATHS}）不要使用！\n"
            f"参见 skills/xy-inv-tools/modules/core/path_config.py 修复记录 2026-06-28"
        )
    if os.path.getsize(DB_PATH) == 0:
        raise RuntimeError(
            f"数据库路径 {DB_PATH} 是 0 字节空文件！\n"
            f"很可能是软链断了。绝不能往里写数据——会丢失所有历史。"
        )
    return DB_PATH


if __name__ == "__main__":
    # 自检：运行 `python3 path_config.py` 验证配置正确性
    print(f"REPO_ROOT    = {REPO_ROOT}")
    print(f"DATA_DIR     = {DATA_DIR}")
    print(f"DB_PATH      = {DB_PATH}")
    print(f"DB exists    = {os.path.exists(DB_PATH)}")
    if os.path.exists(DB_PATH):
        print(f"DB size      = {os.path.getsize(DB_PATH)} bytes")
    ensure_dirs()
    print(f"✅ all dirs ensured")