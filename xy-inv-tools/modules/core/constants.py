import os

# 项目根目录（通过 __file__ 计算：modules/core/constants.py → 项目根）
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOME_DIR = PROJECT_DIR

CONFIG_DIR = os.path.join(HOME_DIR, "config")
DATA_DIR = os.path.join(HOME_DIR, "data")
LOG_DIR = os.path.join(HOME_DIR, "logs")
CACHE_DIR = os.path.join(DATA_DIR, "cache")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")
SENTIMENT_DIR = os.path.join(DATA_DIR, "sentiment")
DAILY_DIR = os.path.join(DATA_DIR, "daily")

DB_PATH = os.path.join(DATA_DIR, "investment_brain.db")
AGENT_COLLABORATION_DB = os.path.join(DATA_DIR, "agent_collaboration_logs.db")

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_CONFIG_DIR = os.path.join(SKILL_DIR, "config")
SKILL_DATA_DIR = os.path.join(SKILL_DIR, "data")
SKILL_DOCS_DIR = os.path.join(SKILL_DIR, "docs")
SKILL_SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
SKILL_MODULES_DIR = os.path.join(SKILL_DIR, "modules")

LEGACY_MARKET_DATA = os.path.expanduser("~/market-data")

DEFAULT_CONFIG_FILE = os.path.join(CONFIG_DIR, "unified_config.json")
DEFAULT_PUSH_CONFIG = os.path.join(CONFIG_DIR, "push_channels.json")
DEFAULT_PARAMETERS_FILE = os.path.join(CONFIG_DIR, "parameters.yaml")
DEFAULT_MONITORING_FILE = os.path.join(CONFIG_DIR, "monitoring.yaml")


def ensure_directories():
    """确保所有必要目录存在"""
    dirs_to_create = [
        HOME_DIR,
        CONFIG_DIR,
        DATA_DIR,
        LOG_DIR,
        CACHE_DIR,
        REPORTS_DIR,
        SENTIMENT_DIR,
        DAILY_DIR,
    ]
    for dir_path in dirs_to_create:
        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)


def get_config_path(filename: str) -> str:
    """获取配置文件路径"""
    return os.path.join(CONFIG_DIR, filename)


def get_data_path(filename: str) -> str:
    """获取数据文件路径"""
    return os.path.join(DATA_DIR, filename)


def get_log_path(filename: str) -> str:
    """获取日志文件路径"""
    return os.path.join(LOG_DIR, filename)
