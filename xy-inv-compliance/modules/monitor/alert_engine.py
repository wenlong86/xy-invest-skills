#!/usr/bin/env python3
"""
告警引擎 - AlertEngine

负责监控系统状态并发送告警通知
"""

import os
import sys
import yaml
import time
from typing import Dict, List, Optional, Any
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_tools.modules.core.constants import CONFIG_DIR


class AlertChannel:
    """告警渠道基类"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.enabled = config.get('enabled', True)
        self.priority = config.get('priority', 'medium')
    
    def send(self, message: str, severity: str = 'medium') -> bool:
        """发送告警消息"""
        raise NotImplementedError("Subclasses must implement send()")


class ConsoleChannel(AlertChannel):
    """控制台输出渠道"""
    
    def send(self, message: str, severity: str = 'medium') -> bool:
        """发送告警消息到控制台"""
        if not self.enabled:
            return False
        
        severity_color = {
            'low': '\033[94m',    # 蓝色
            'medium': '\033[93m',  # 黄色
            'high': '\033[91m',    # 红色
            'critical': '\033[41m' # 红底
        }
        reset_color = '\033[0m'
        
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        colored_severity = f"{severity_color.get(severity, '')}[{severity.upper()}]{reset_color}"
        
        print(f"[{timestamp}] {colored_severity} {message}")
        return True


class FeishuChannel(AlertChannel):
    """飞书告警渠道"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.webhook_url = config.get('webhook_url', '')
    
    def send(self, message: str, severity: str = 'medium') -> bool:
        """发送告警消息到飞书"""
        if not self.enabled or not self.webhook_url:
            return False
        
        try:
            import requests
            payload = {
                "msg_type": "text",
                "content": {
                    "text": f"【{severity.upper()}】{message}"
                }
            }
            response = requests.post(self.webhook_url, json=payload, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"飞书告警发送失败: {e}")
            return False


class QClawChannel(AlertChannel):
    """QClaw告警渠道"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.client_id = config.get('client_id', '')
        self.user_id = config.get('user_id', '')
    
    def send(self, message: str, severity: str = 'medium') -> bool:
        """发送告警消息到QClaw"""
        if not self.enabled:
            return False
        
        try:
            from push_manager import PushManager
            push_manager = PushManager()
            push_manager.push_to_qclaw(self.user_id, message)
            return True
        except Exception as e:
            print(f"QClaw告警发送失败: {e}")
            return False


class AlertEngine:
    """告警引擎"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def initialize(self):
        """初始化告警引擎"""
        if self._initialized:
            return
        
        self._load_config()
        self._init_channels()
        self._init_throttle()
        self._initialized = True
    
    def _load_config(self):
        """加载配置文件"""
        config_path = os.path.join(CONFIG_DIR, "monitoring.yaml")
        
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """获取默认配置"""
        return {
            'monitoring': {
                'data_source': {
                    'health_check_interval': 300,
                    'success_rate_threshold': 0.95,
                    'latency_threshold_ms': 5000,
                    'consecutive_failures': 3
                },
                'data_quality': {
                    'score_threshold': 90,
                    'check_interval': 3600
                },
                'stop_loss': {
                    'check_interval': 1800,
                    'notify_before_trigger': 0.05
                },
                'report': {
                    'generation_timeout': 300,
                    'delivery_timeout': 60
                }
            },
            'alert': {
                'channels': [
                    {'type': 'console', 'enabled': True, 'priority': 'low'}
                ],
                'rules': [],
                'throttle': {
                    'enabled': True,
                    'min_interval': 300,
                    'burst_limit': 5
                }
            }
        }
    
    def _init_channels(self):
        """初始化告警渠道"""
        self.channels = {}
        
        channel_configs = self.config.get('alert', {}).get('channels', [])
        for channel_config in channel_configs:
            channel_type = channel_config.get('type')
            if channel_type == 'console':
                self.channels['console'] = ConsoleChannel(channel_config)
            elif channel_type == 'feishu':
                self.channels['feishu'] = FeishuChannel(channel_config)
            elif channel_type == 'qclaw':
                self.channels['qclaw'] = QClawChannel(channel_config)
    
    def _init_throttle(self):
        """初始化限流机制"""
        self.throttle_enabled = self.config.get('alert', {}).get('throttle', {}).get('enabled', True)
        self.min_interval = self.config.get('alert', {}).get('throttle', {}).get('min_interval', 300)
        self.burst_limit = self.config.get('alert', {}).get('throttle', {}).get('burst_limit', 5)
        self.last_alert_time = {}
        self.alert_count = {}
    
    def check_throttle(self, alert_key: str) -> bool:
        """检查是否需要限流"""
        if not self.throttle_enabled:
            return False
        
        now = time.time()
        
        # 检查最小间隔
        if alert_key in self.last_alert_time:
            if now - self.last_alert_time[alert_key] < self.min_interval:
                return True
        
        # 检查突发限制
        if alert_key in self.alert_count:
            if self.alert_count[alert_key] >= self.burst_limit:
                return True
        
        return False
    
    def update_throttle(self, alert_key: str):
        """更新限流状态"""
        now = time.time()
        self.last_alert_time[alert_key] = now
        
        if alert_key in self.alert_count:
            self.alert_count[alert_key] += 1
        else:
            self.alert_count[alert_key] = 1
        
        # 定期重置计数
        if alert_key in self.last_alert_time:
            if now - self.last_alert_time[alert_key] > 3600:  # 1小时后重置
                self.alert_count[alert_key] = 0
    
    def send_alert(self, message: str, severity: str = 'medium', 
                   channels: Optional[List[str]] = None) -> Dict[str, bool]:
        """
        发送告警消息
        
        Args:
            message: 告警消息内容
            severity: 严重程度 (low/medium/high/critical)
            channels: 指定发送渠道列表，为空则根据优先级选择
        
        Returns:
            各渠道发送结果
        """
        if not self._initialized:
            self.initialize()
        
        results = {}
        alert_key = f"{severity}_{hash(message) % 1000}"
        
        # 检查限流
        if self.check_throttle(alert_key):
            print(f"告警被限流: {message[:50]}...")
            return results
        
        # 确定发送渠道
        target_channels = channels if channels else self._get_channels_by_severity(severity)
        
        # 发送告警
        for channel_name in target_channels:
            if channel_name in self.channels:
                channel = self.channels[channel_name]
                if channel.enabled:
                    results[channel_name] = channel.send(message, severity)
        
        # 更新限流状态
        self.update_throttle(alert_key)
        
        return results
    
    def _get_channels_by_severity(self, severity: str) -> List[str]:
        """根据严重程度选择渠道"""
        priority_map = {
            'critical': ['qclaw', 'feishu', 'console'],
            'high': ['qclaw', 'feishu', 'console'],
            'medium': ['feishu', 'console'],
            'low': ['console']
        }
        return priority_map.get(severity, ['console'])
    
    def alert_data_source_failure(self, source: str, success_rate: float):
        """数据源失败告警"""
        message = f"数据源 {source} 成功率仅 {success_rate:.1f}%，请检查"
        self.send_alert(message, 'high', ['qclaw', 'feishu'])
    
    def alert_data_quality(self, symbol: str, score: float):
        """数据质量告警"""
        message = f"{symbol} 数据质量下降至 {score:.1f} 分"
        self.send_alert(message, 'medium', ['feishu'])
    
    def alert_stop_loss(self, symbol: str, loss_pct: float):
        """止损预警"""
        message = f"{symbol} 亏损达 {loss_pct:.1f}%，接近止损线"
        self.send_alert(message, 'high', ['qclaw', 'feishu'])
    
    def alert_latency(self, source: str, latency_ms: float):
        """延迟告警"""
        message = f"{source} 响应延迟 {latency_ms:.0f}ms，性能下降"
        self.send_alert(message, 'medium', ['feishu'])
    
    def alert_report_failure(self, report_type: str, error: str = ""):
        """报告生成失败告警"""
        message = f"{report_type} 报告生成失败"
        if error:
            message += f": {error}"
        self.send_alert(message, 'high', ['qclaw', 'feishu'])
    
    def get_monitoring_config(self) -> Dict:
        """获取监控配置"""
        if not self._initialized:
            self.initialize()
        return self.config.get('monitoring', {})


# 全局告警引擎实例
alert_engine = AlertEngine()


if __name__ == "__main__":
    print("=" * 60)
    print("🔔 告警引擎测试")
    print("=" * 60)
    
    # 测试告警发送
    alert_engine.initialize()
    
    print("\n📤 测试控制台告警...")
    alert_engine.send_alert("这是一条测试告警消息", 'medium')
    
    print("\n📤 测试高优先级告警...")
    alert_engine.send_alert("系统异常！请立即检查", 'high')
    
    print("\n✅ 告警引擎测试完成")
