"""
兼容性导入文件 - alert_engine.py
从 modules.monitor.alert_engine 导入，保持向后兼容
"""
from skills.xy_inv_compliance.modules.monitor.alert_engine import alert_engine, AlertEngine, AlertChannel

__all__ = ['alert_engine', 'AlertEngine', 'AlertChannel']
