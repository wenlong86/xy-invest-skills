"""
兼容性导入文件 - constants.py
从 modules.core.constants 导入，保持向后兼容
"""
from skills.xy_inv_tools.modules.core.constants import *

__all__ = [
    'HOME_DIR', 'CONFIG_DIR', 'DATA_DIR', 'LOG_DIR', 'CACHE_DIR',
    'DB_PATH', 'SKILL_DIR', 'ensure_directories', 'get_config_path', 'get_data_path'
]
