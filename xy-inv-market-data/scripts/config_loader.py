"""
兼容性导入文件 - config_loader.py
从 modules.core.config_loader 导入，保持向后兼容
"""
from config_loader import config, ConfigLoader

__all__ = ['config', 'ConfigLoader']
