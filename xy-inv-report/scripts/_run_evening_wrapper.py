#!/usr/bin/env python3
"""
晚报 wrapper：修补 tools.modules.core.path_config 缺失的符号，
然后调用真正的 evening_brain_report。

为什么不改业务代码：
- skills.xy_inv_tools.modules.core.path_config 没有 configure_path / get_unified_config_path / load_unified_config / PROJECT_ROOT / LOGS_PATH
- 但 modules/report/report_engine.py 显式从那里导入这些符号
- 临时补丁工具模块，加载正确 path_config 的同名符号 + REPO_ROOT 别名到 PROJECT_ROOT
- 业务代码（report_engine）不动，避免扩散改动

登记：references/ISSUES_TRACKER.md
"""
import sys
import os
import importlib.util as _ilu

PROJECT_ROOT = "/home/ubuntu/xy-investment-brain"

# 1. 加载 market-data 的完整 path_config（提供 configure_path 等）
sys.path.insert(0, os.path.join(PROJECT_ROOT, "skills", "xy-inv-market-data", "scripts"))
# tools 的 core 模块也要在 path（提供 khquant_like_utils）
sys.path.insert(0, os.path.join(PROJECT_ROOT, "skills", "xy-inv-tools", "modules", "core"))

_md_spec = _ilu.spec_from_file_location(
    "_real_path_config_md",
    os.path.join(PROJECT_ROOT, "skills", "xy-inv-market-data", "scripts", "path_config.py"),
)
assert _md_spec is not None and _md_spec.loader is not None
_real_path_config = _ilu.module_from_spec(_md_spec)
_md_spec.loader.exec_module(_real_path_config)

# 2. 加载 tools 的 path_config（提供 DB_PATH / get_db_path 等）
_tools_pc_path = os.path.join(PROJECT_ROOT, "skills", "xy-inv-tools", "modules", "core", "path_config.py")
_tools_spec = _ilu.spec_from_file_location(
    "skills.xy_inv_tools.modules.core.path_config", _tools_pc_path
)
assert _tools_spec is not None and _tools_spec.loader is not None
_tools_pc = _ilu.module_from_spec(_tools_spec)
_tools_spec.loader.exec_module(_tools_pc)

# 3. 给 tools path_config 补缺失符号
for sym in ("configure_path", "get_unified_config_path", "load_unified_config"):
    if not hasattr(_tools_pc, sym):
        setattr(_tools_pc, sym, getattr(_real_path_config, sym))

# 同步 PROJECT_ROOT 别名（tools 用 REPO_ROOT，report_engine 期望 PROJECT_ROOT）
if not hasattr(_tools_pc, "PROJECT_ROOT") and hasattr(_tools_pc, "REPO_ROOT"):
    _tools_pc.PROJECT_ROOT = _tools_pc.REPO_ROOT
if not hasattr(_tools_pc, "LOGS_PATH"):
    _tools_pc.LOGS_PATH = os.path.join(_tools_pc.REPO_ROOT, "logs", os.environ.get("PLATFORM", "openclaw"))

# 4. 注册到 sys.modules，让所有 `from skills.xy_inv_tools.modules.core.path_config import ...` 找到
sys.modules["skills.xy_inv_tools.modules.core.path_config"] = _tools_pc

# 5. 把项目根和 skills/ 加到 sys.path，让 report_engine 的 `from skills.xy_inv_report.modules...` 找到
sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "skills"))

# 5.5 同时给 report/scripts/path_config 注入 DB_PATH（它没有），让任何裸 `from path_config import DB_PATH` 找到
_rc_spec = _ilu.spec_from_file_location(
    "_report_scripts_pc",
    os.path.join(PROJECT_ROOT, "skills", "xy-inv-report", "scripts", "path_config.py"),
)
assert _rc_spec is not None and _rc_spec.loader is not None
_report_pc = _ilu.module_from_spec(_rc_spec)
_rc_spec.loader.exec_module(_report_pc)
if not hasattr(_report_pc, "DB_PATH"):
    _report_pc.DB_PATH = getattr(_tools_pc, "DB_PATH", None)
if not hasattr(_report_pc, "get_db_path"):
    _report_pc.get_db_path = getattr(_tools_pc, "get_db_path", lambda: _report_pc.DB_PATH)
sys.modules["path_config"] = _report_pc  # 让晚间脚本的 `from path_config import` 命中这里

# 6. 把 report/scripts 也加到 path（让 evening_brain_report 自己的 path_config 找到）
sys.path.insert(0, os.path.join(PROJECT_ROOT, "skills", "xy-inv-report", "scripts"))

# 7. exec 真正的晚报脚本
script_path = os.path.join(PROJECT_ROOT, "skills", "xy-inv-report", "scripts", "evening_brain_report.py")
with open(script_path, encoding="utf-8") as f:
    code = f.read()
exec(compile(code, script_path, "exec"), {"__name__": "__main__", "__file__": script_path})