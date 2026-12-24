#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
消息推送服务 - 公共能力模块
统一多渠道推送（飞书/微信/QQ）
"""

import json
import time
from typing import List, Dict, Optional
from pathlib import Path

class PushService:
    """统一消息推送服务"""
    
    def __init__(self):
        # 【2026-06-08 小龙修复】从配置文件读取渠道配置，避免硬编码过期值
        try:
            config_path = Path(__file__).parent.parent / 'config' / 'shared' / 'push_channels.json'
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.channels = config.get('channels', {})
            else:
                # 默认配置（正确值）
                self.channels = {
                    'feishu': {'enabled': True, 'chat_id': 'user:ou_a7d1e52b643b102eef5631b217fbf459'},
                    'qq': {'enabled': True, 'chat_id': 'qqbot:c2c:8E53CE46FB6385E71433D8D0C4CD52BF'},
                    'qclaw': {'enabled': True, 'chat_id': 'qclaw:387916045'}
                }
        except Exception:
            # 默认配置（兜底）
            self.channels = {
                'qq': {'enabled': True, 'chat_id': 'qqbot:c2c:8E53CE46FB6385E71433D8D0C4CD52BF'}
            }
        self.retry_max = 3
        self.retry_delay = 30
        
    def send(self, content: str, channels: Optional[List[str]] = None) -> Dict[str, bool]:
        """
        发送消息到指定渠道
        
        Args:
            content: 消息内容
            channels: 渠道列表，默认所有渠道
            
        Returns:
            各渠道发送结果 {'feishu': True, 'wechat': False, 'qq': True}
        """
        if channels is None:
            channels = list(self.channels.keys())
            
        results = {}
        for channel in channels:
            if channel in self.channels and self.channels[channel]['enabled']:
                results[channel] = self._send_to_channel(channel, content)
            else:
                results[channel] = False
        return results
    
    def _send_to_channel(self, channel: str, content: str) -> bool:
        """发送到单个渠道，带重试机制"""
        chat_id = self.channels[channel]['chat_id']
        
        for attempt in range(self.retry_max):
            try:
                return self._do_send(channel, chat_id, content)
            except Exception as e:
                if attempt < self.retry_max - 1:
                    time.sleep(self.retry_delay)
        return False
    
    def _do_send(self, channel: str, chat_id: str, content: str) -> bool:
        """实际发送逻辑：通过独立wrapper调用send_message_tool，避免sys.path污染"""
        import subprocess
        wrapper = "/home/ubuntu/.hermes/hermes-agent/tools/send_message_wrapper.py"
        try:
            result = subprocess.run(
                ["python3", wrapper, chat_id, content],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0:
                resp = json.loads(result.stdout.strip())
                return resp.get("success", False)
            return False
        except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception):
            return False
    
    def send_markdown(self, title: str, content: str, channels: Optional[List[str]] = None) -> Dict[str, bool]:
        """发送Markdown格式消息"""
        markdown_content = f"## {title}\n\n{content}"
        return self.send(markdown_content, channels)
    
    def format_report(self, report_type: str, data: Dict) -> str:
        """格式化报告内容"""
        templates = {
            'daily': self._format_daily_report,
            'weekly': self._format_weekly_report,
            'summary': self._format_summary_report
        }
        return templates.get(report_type, self._format_summary_report)(data)
    
    def _format_daily_report(self, data: Dict) -> str:
        """格式化日报"""
        return f"""
📊 **{data.get('date', '')} 日报**

【今日执行】
{data.get('execution', '')}

【实质性进展】
{data.get('progress', '')}

【待处理事项】
{data.get('pending', '')}
        """.strip()
    
    def _format_weekly_report(self, data: Dict) -> str:
        """格式化周报"""
        return f"""
📈 **{data.get('week', '')} 周报**

【本周亮点】
{data.get('highlights', '')}

【数据汇总】
{data.get('summary', '')}

【下周计划】
{data.get('next_week', '')}
        """.strip()
    
    def _format_summary_report(self, data: Dict) -> str:
        """格式化汇总报告"""
        return f"""
📋 **汇总报告**

{data.get('content', '')}
        """.strip()

if __name__ == '__main__':
    push = PushService()
    result = push.send("测试消息", channels=['qq'])
    print(f"发送结果: {result}")