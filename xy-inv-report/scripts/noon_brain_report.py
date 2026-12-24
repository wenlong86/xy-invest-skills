#!/usr/bin/env python3
"""
向阳投资大脑 — 午间速报
使用新版统一风格报告引擎
加强版：异常捕捉 + 详细日志记录
"""

import sys
import os
import logging
from datetime import datetime

# ============================================================
# 【关键】注入 hyphen-aware import hook
# 解决三个并存问题：
# 1. skills/ 没有 __init__.py（我们刚创建了一个）
# 2. 子技能目录用连字符（xy-inv-tools），但代码里 import 用下划线（xy_inv_tools）
# 3. 子技能里有自循环软链（xy-inv-tools/xy-inv-tools -> xy-inv-tools），Python 默认 importer 卡死
# ============================================================
import importlib.abc
import importlib.machinery
import importlib.util


class _HyphenAwareSkillFinder(importlib.abc.MetaPathFinder):
    """把 'skills.xy_inv_xxx' 映射到 'skills/xy-inv-xxx/' 的自定义查找器"""

    # 连字符版本(目录名) <-> 下划线版本(import 名)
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
    # 反向：import 名 -> 目录名
    _MOD_TO_DIR = {v: k for k, v in _DIR_TO_MOD.items()}

    def __init__(self, skills_root):
        self._skills_root = skills_root

    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith("skills."):
            return None
        parts = fullname.split(".")
        if len(parts) < 2:
            return None
        first = parts[1]
        if first not in self._MOD_TO_DIR:
            return None
        actual_parts = [self._skills_root, self._MOD_TO_DIR[first]] + parts[2:]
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


# 计算项目根和 skills 根
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
SKILLS_ROOT = os.path.join(PROJECT_ROOT, "skills")

# 注册自定义查找器（最高优先级）
sys.meta_path.insert(0, _HyphenAwareSkillFinder(SKILLS_ROOT))

# 确保 skills 包本身已注册（依赖我刚创建的 /home/ubuntu/.../skills/__init__.py）
_spec = importlib.util.spec_from_file_location(
    "skills",
    os.path.join(SKILLS_ROOT, "__init__.py"),
    submodule_search_locations=[SKILLS_ROOT],
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["skills"] = _mod
_spec.loader.exec_module(_mod)

# 自此 from skills.xy_inv_xxx import yyy 就能工作

# 统一路径配置（注意：使用本目录的旧版 path_config，提供 configure_path）
from path_config import configure_path, PROJECT_ROOT, LOGS_PATH
configure_path()

# khquant-skill 借鉴：命令回显原则 + A股配色 + 指标说明
from skills.xy_inv_tools.modules.core.khquant_like_utils import echo_script_start, A股配色, 指标说明
echo_script_start()

# 兼容：报告引擎内部 + db_helper.py 等会依赖 path_config 的多种接口
# 老版 path_config 提供：configure_path / get_unified_config_path / load_unified_config / PROJECT_ROOT / LOGS_PATH
# 新版（xy-inv-tools.modules.core.path_config）提供：DB_PATH / REPO_ROOT / DATA_DIR / ensure_dirs / get_db_path
# 把新版的 DB_PATH / get_db_path 等挂到老版上，注入到 sys.modules['path_config']
try:
    from skills.xy_inv_tools.modules.core import path_config as _new_pc
    for _attr in ("DB_PATH", "DB_FILENAME", "REPO_ROOT", "DATA_DIR", "REPORTS_DIR", "HERMES_DIR",
                  "OPENCLAW_DIR", "ensure_dirs", "get_db_path"):
        if hasattr(_new_pc, _attr) and not hasattr(sys.modules["path_config"], _attr):
            setattr(sys.modules["path_config"], _attr, getattr(_new_pc, _attr))
    # 反向：把老版的函数注入到新版模块名下（让 from skills.xy_inv_tools.modules.core.path_config import configure_path 也能工作）
    for _attr in ("configure_path", "get_unified_config_path", "load_unified_config", "PROJECT_ROOT", "LOGS_PATH"):
        if not hasattr(_new_pc, _attr):
            setattr(_new_pc, _attr, getattr(sys.modules["path_config"], _attr))
except Exception as _e:
    pass  # 不致命

# 设置工作目录
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 设置日志（子技能规范路径）
LOG_DIR = os.path.join(SKILL_DIR, "logs", "openclaw")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "noon_report.log")

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("开始生成午间速报")
    logger.info("=" * 60)

    try:
        if not os.path.exists(SKILL_DIR):
            logger.error(f"工作目录不存在: {SKILL_DIR}")
            return 1

        logger.info(f"工作目录: {SKILL_DIR}")

        # 导入报告引擎
        try:
            from skills.xy_inv_report.modules.report.report_engine import format_report
            logger.info("成功导入报告引擎模块")
        except Exception as e:
            logger.error(f"导入报告引擎模块失败: {e}")
            logger.error("请检查modules/report/report_engine.py是否存在")
            import traceback
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            return 1

        # 生成报告
        logger.info("开始调用format_report生成报告...")
        start_time = datetime.now()

        try:
            report = format_report("noon")
            elapsed_time = (datetime.now() - start_time).total_seconds()
            logger.info(f"报告生成成功，耗时: {elapsed_time:.2f}秒")
        except Exception as e:
            elapsed_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"报告生成失败，耗时: {elapsed_time:.2f}秒")
            logger.error(f"错误类型: {type(e).__name__}")
            logger.error(f"错误信息: {e}")

            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)

            return 1

        # 检查报告内容（ISSUE-112 修复：补全"全市场休市"占位符检测，避免周末推送污染）
        if not report or not report.strip() or ("非交易日" in report) or ("全市场休市" in report):
            logger.error(f"报告内容为空或为非交易日/全市场休市占位符（{len(report)}字符）")
            logger.info("周末/节假日不推送占位符报告 → return 1")
            return 1

        report_length = len(report)
        report_lines = report.count('\n') + 1
        logger.info(f"报告内容: {report_length} 字符, {report_lines} 行")

        # 输出报告
        print(report)

        logger.info("=" * 60)
        logger.info("午间速报生成完成")
        logger.info("=" * 60)

        return 0

    except KeyboardInterrupt:
        logger.warning("用户中断操作")
        return 130
    except Exception as e:
        logger.error(f"未预期的错误: {type(e).__name__}: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        return 1


if __name__ == "__main__":
    sys.exit(main())