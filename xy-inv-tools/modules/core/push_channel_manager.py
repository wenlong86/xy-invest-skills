#!/usr/bin/env python3
"""
推送渠道管理器 - 根据平台自动筛选推送渠道
使用新的配置管理器获取平台专属配置
"""

from .platform_detector import CURRENT_PLATFORM, get_platform_name
from .config_manager import config_manager

class PushChannelManager:
    """推送渠道管理器"""
    
    def __init__(self):
        # 使用配置管理器获取配置
        self.config = self._load_config()
    
    def _load_config(self):
        """加载配置（优先平台专属配置，其次共用配置）"""
        config = config_manager.get_platform_config("push_channels")
        
        if not config:
            # 回退到共用配置
            config = config_manager.get_shared_config("push_channels")
        
        return config
    
    def get_all_channels(self):
        """获取所有渠道"""
        return self.config.get("channels", [])
    
    def get_platform_channels(self, platform=None):
        """
        获取指定平台的推送渠道
        
        Args:
            platform: 平台名称 (openclaw/hermes/trae)，默认为当前检测到的平台
        
        Returns:
            list: 该平台可用的推送渠道列表
        """
        if platform is None:
            platform = CURRENT_PLATFORM
        
        channels = []
        for channel in self.config.get("channels", []):
            # 检查渠道是否启用
            if not channel.get("enabled", True):
                continue
            
            # 检查平台匹配（新结构：配置已按平台分离）
            # 如果配置来自平台专属目录，直接返回所有启用渠道
            config_platform = self.config.get("platform")
            if config_platform == platform:
                channels.append(channel)
            else:
                # 共用配置的情况，按平台字段过滤
                channel_platforms = channel.get("platforms", [])
                if not channel_platforms or platform in channel_platforms:
                    channels.append(channel)
        
        return channels
    
    def get_channel_by_name(self, name):
        """按名称获取渠道"""
        for channel in self.get_platform_channels():
            if channel.get("name") == name:
                return channel
        return None
    
    def get_channels_by_type(self, channel_type):
        """按类型获取渠道"""
        return [
            channel for channel in self.get_platform_channels()
            if channel.get("type") == channel_type
        ]
    
    def get_report_schedule(self):
        """获取报告调度配置"""
        return self.config.get("report_schedule", {})
    
    def get_daemon_config(self):
        """获取守护进程配置"""
        return self.config.get("daemon", {})
    
    def print_platform_channels(self):
        """打印当前平台的推送渠道"""
        channels = self.get_platform_channels()
        print(f"当前平台: {get_platform_name()} ({CURRENT_PLATFORM})")
        print(f"可用推送渠道 ({len(channels)}):")
        for i, channel in enumerate(channels, 1):
            print(f"  {i}. {channel.get('name')} ({channel.get('type')})")

# 全局实例
push_channel_manager = PushChannelManager()

if __name__ == "__main__":
    manager = PushChannelManager()
    manager.print_platform_channels()
    
    # 测试获取渠道
    print("\n按类型获取渠道:")
    qq_channels = manager.get_channels_by_type("qqbot")
    for channel in qq_channels:
        print(f"  - {channel.get('name')}")