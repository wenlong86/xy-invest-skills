#!/usr/bin/env python3
"""
配置管理器 - 按平台加载配置文件
支持共用配置和平台专属配置的分离管理
"""

import os
import json
from pathlib import Path
from skills.xy_inv_tools.modules.core.platform_detector import detect_platform

class ConfigManager:
    """配置管理器"""
    
    def __init__(self):
        self.platform = detect_platform()
        self.skill_dir = Path(__file__).parent.parent.parent
        self.config_dir = self.skill_dir / "config"
    
    def _load_json(self, file_path):
        """加载JSON配置文件"""
        if not file_path.exists():
            return {}
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"警告: 加载配置文件失败 {file_path}: {e}")
            return {}
    
    def get_shared_config(self, config_name):
        """获取共用配置"""
        config_path = self.config_dir / "shared" / f"{config_name}.json"
        return self._load_json(config_path)
    
    def get_platform_config(self, config_name):
        """获取当前平台专属配置"""
        config_path = self.config_dir / self.platform / f"{config_name}.json"
        return self._load_json(config_path)
    
    def get_config(self, config_name, fallback_to_shared=True):
        """
        获取配置（优先平台专属，其次共用）
        
        Args:
            config_name: 配置文件名（不含.json）
            fallback_to_shared: 如果平台配置不存在，是否回退到共用配置
        
        Returns:
            dict: 配置内容
        """
        # 先尝试平台专属配置
        platform_config = self.get_platform_config(config_name)
        
        if platform_config:
            return platform_config
        
        # 回退到共用配置
        if fallback_to_shared:
            return self.get_shared_config(config_name)
        
        return {}
    
    def save_platform_config(self, config_name, data):
        """保存配置到当前平台目录"""
        config_path = self.config_dir / self.platform / f"{config_name}.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return config_path
    
    def save_shared_config(self, config_name, data):
        """保存配置到共用目录"""
        config_path = self.config_dir / "shared" / f"{config_name}.json"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return config_path
    
    def get_push_channels(self):
        """获取当前平台的推送渠道配置"""
        # 优先从平台专属配置获取
        channels = self.get_platform_config("push_channels")
        
        if not channels:
            # 如果没有平台专属配置，从共用配置获取并过滤
            all_channels = self.get_shared_config("push_channels")
            if all_channels:
                channels = {
                    "platform": self.platform,
                    "channels": [
                        ch for ch in all_channels.get("channels", [])
                        if self.platform in ch.get("platforms", [])
                    ]
                }
        
        return channels
    
    def get_cron_config(self):
        """获取当前平台的定时任务配置"""
        # 优先从平台专属配置获取
        cron = self.get_platform_config("cron")
        
        if not cron:
            # 回退到共用配置
            cron = self.get_shared_config("cron")
        
        return cron
    
    def get_settings(self):
        """获取当前平台的设置"""
        # 合并共用设置和平台专属设置（平台设置优先）
        shared_settings = self.get_shared_config("settings")
        platform_settings = self.get_platform_config("settings")
        
        merged = shared_settings.copy()
        merged.update(platform_settings)
        
        return merged
    
    def list_platform_configs(self):
        """列出当前平台的所有配置文件"""
        platform_config_dir = self.config_dir / self.platform
        if not platform_config_dir.exists():
            return []
        
        return [f.name for f in platform_config_dir.glob("*.json")]
    
    def list_shared_configs(self):
        """列出共用配置文件"""
        shared_config_dir = self.config_dir / "shared"
        if not shared_config_dir.exists():
            return []
        
        return [f.name for f in shared_config_dir.glob("*.json")]

# 全局配置管理器实例
config_manager = ConfigManager()

# 便捷函数
def get_config(config_name, fallback_to_shared=True):
    """便捷获取配置"""
    return config_manager.get_config(config_name, fallback_to_shared)

def get_push_channels():
    """便捷获取推送渠道"""
    return config_manager.get_push_channels()

def get_cron_config():
    """便捷获取定时任务配置"""
    return config_manager.get_cron_config()

def get_settings():
    """便捷获取设置"""
    return config_manager.get_settings()
