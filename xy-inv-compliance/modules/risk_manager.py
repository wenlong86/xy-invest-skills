"""
兼容性导入文件 - risk_manager.py
从 modules.risk.risk_manager 导入，保持向后兼容
"""
from skills.xy_inv_compliance.modules.risk.risk_manager import RiskManager, RiskStatus

__all__ = ['RiskManager', 'RiskStatus']
