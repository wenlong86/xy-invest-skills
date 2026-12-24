#!/usr/bin/env python3
"""策略学习渠道连接器"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class ChannelConnector:
    """策略学习渠道连接器基类"""
    
    def __init__(self):
        self.name = "未知渠道"
        self.url = ""
        self.description = ""
    
    def fetch_content(self, params=None):
        """获取策略学习内容"""
        raise NotImplementedError
    
    def parse_content(self, raw_content):
        """解析策略内容"""
        raise NotImplementedError
    
    def validate_strategy(self, content):
        """验证策略有效性"""
        raise NotImplementedError


class GitHubConnector(ChannelConnector):
    """GitHub策略学习连接器"""
    
    def __init__(self):
        self.name = "GitHub"
        self.url = "https://github.com"
        self.description = "开源社区策略学习"


class QuantPlatformConnector(ChannelConnector):
    """量化平台策略学习连接器"""
    
    def __init__(self):
        self.name = "量化平台"
        self.url = "https://www.joinquant.com"
        self.description = "量化平台策略学习"


class StrategyForumConnector(ChannelConnector):
    """策略论坛策略学习连接器"""
    
    def __init__(self):
        self.name = "策略论坛"
        self.url = "https://www.ixigua.com"
        self.description = "策略论坛学习"


class ResearchReportConnector(ChannelConnector):
    """研究报告策略学习连接器"""
    
    def __init__(self):
        self.name = "研究报告"
        self.url = "https://www.wind.com.cn"
        self.description = "研究报告学习"


class SocialMediaConnector(ChannelConnector):
    """社交媒体策略学习连接器"""
    
    def __init__(self):
        self.name = "社交媒体"
        self.url = "https://weibo.com"
        self.description = "社交媒体学习"
