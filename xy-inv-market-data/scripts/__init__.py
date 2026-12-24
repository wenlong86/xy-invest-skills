"""
向阳投资大脑 - 模块包

目录结构：
- core/      核心模块（常量、配置、数据库、日志）
- data/      数据模块（数据获取、质量检查、回补）
- analysis/  分析模块（指标计算、市场分析、相关性分析）
- strategy/  策略模块（回测、信号确认、买入检查）
- risk/      风控模块（止损、止盈、告警）
- account/   账户模块（影子账户、行为分析）
- report/    报告模块（报告生成）
- monitor/   监控模块（告警引擎、任务监控）
- utils/     工具模块（日志、错误处理）
"""

from constants import *
from config_loader import config, ConfigLoader

__all__ = [
    'config',
    'ConfigLoader',
    'HOME_DIR',
    'CONFIG_DIR',
    'DATA_DIR',
    'LOG_DIR',
    'CACHE_DIR',
    'DB_PATH',
    'SKILL_DIR',
    'ensure_directories',
    'get_config_path',
    'get_data_path',
]
