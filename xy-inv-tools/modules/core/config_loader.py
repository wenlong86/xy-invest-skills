import yaml
import os
from typing import Dict, Any
from skills.xy_inv_tools.modules.core.constants import CONFIG_DIR


class ConfigLoader:
    _instance = None
    _config: Dict = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
        return cls._instance

    def _load_config(self):
        config_path = os.path.join(CONFIG_DIR, "parameters.yaml")
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f)
        else:
            self._config = self._get_default_config()

    def _get_default_config(self) -> Dict:
        return {
            'risk': {
                'stop_loss': {
                    'default_pct': 0.08,
                    'atr_multiplier': 2,
                    'levels': {
                        'high_risk': 0.30,
                        'medium_high': 0.25,
                        'medium': 0.15,
                        'low': 0.10
                    }
                },
                'concentration': {
                    'single_limit': 0.15,
                    'industry_limit': 0.25,
                    'us_limit': 0.20,
                    'cash_min': 0.05
                },
                'warning_thresholds': {
                    'low': 50,
                    'medium': 80,
                    'high': 100
                }
            },
            'strategy': {
                'value': {
                    'pe_threshold': 15,
                    'pb_threshold': 1.5,
                    'dividend_yield_min': 0.03
                },
                'trend': {
                    'ma_short': 20,
                    'ma_long': 60,
                    'trend_strength': 0.02
                },
                'mean_reversion': {
                    'lookback_period': 20,
                    'zscore_threshold': 2.0
                },
                'momentum': {
                    'momentum_period': 10,
                    'volume_factor': 1.5,
                    'rsi_threshold': 70
                }
            },
            'allocation': {
                'levels': {
                    'aggressive': {'equity': 0.90, 'bond': 0.05, 'cash': 0.05},
                    'balanced': {'equity': 0.60, 'bond': 0.30, 'cash': 0.10},
                    'conservative': {'equity': 0.30, 'bond': 0.50, 'cash': 0.20}
                },
                'weights': {'max_single': 0.15, 'max_industry': 0.25, 'max_market': 0.30}
            },
            'report': {
                'generation': {'timeout': 300, 'max_retries': 3},
                'schedule': {'daily': '08:30', 'noon': '12:00', 'evening': '18:00', 'weekly': '09:00'}
            },
            'data': {
                'fetch': {'timeout': 30, 'retry_delay': 5, 'max_retries': 3},
                'quality': {'min_score': 90, 'check_interval': 3600},
                'backfill': {'enabled': True, 'threshold': 0.95, 'max_days': 365}
            }
        }

    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def reload(self):
        """重新加载配置"""
        self._load_config()

    def get_risk_config(self) -> Dict:
        """获取风控配置"""
        return self._config.get('risk', {})

    def get_strategy_config(self) -> Dict:
        """获取策略配置"""
        return self._config.get('strategy', {})

    def get_allocation_config(self) -> Dict:
        """获取仓位配置"""
        return self._config.get('allocation', {})

    def get_report_config(self) -> Dict:
        """获取报告配置"""
        return self._config.get('report', {})

    def get_data_config(self) -> Dict:
        """获取数据配置"""
        return self._config.get('data', {})


config = ConfigLoader()
