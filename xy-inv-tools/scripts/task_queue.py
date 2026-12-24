#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务队列服务 - 公共能力模块
push_queue目录监控、文件优先级排序、消息发送与归档
"""

import json
import os
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from .push_service import PushService

class TaskQueue:
    """任务队列服务"""

    def __init__(self, queue_dir: str = None, service_name: str = None):
        # 【2026-06-08 小龙修复】使用path_config统一路径
        import sys
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'modules'))
        from core.path_config import PUSH_QUEUE_PATH, PUSHED_PATH
        
        if queue_dir is None:
            # 使用path_config的绝对路径
            self.queue_dir = Path(PUSH_QUEUE_PATH)
            self.pushed_dir = Path(PUSHED_PATH)
        else:
            self.queue_dir = Path(queue_dir)
            self.pushed_dir = self.queue_dir / "pushed"
        
        self.queue_dir.mkdir(parents=True, exist_ok=True)
        self.pushed_dir.mkdir(exist_ok=True)
        self.push_service = PushService()
    
    def get_pending_files(self) -> List[Path]:
        """获取待处理的队列文件（支持 txt/json/md 三种格式）"""
        files = (list(self.queue_dir.glob("*.txt")) + 
                 list(self.queue_dir.glob("*.json")) +
                 list(self.queue_dir.glob("*.md")))
        files.sort(key=lambda f: f.stat().st_mtime)
        return files
    
    def read_file_content(self, file_path: Path) -> Optional[str]:
        """读取文件内容"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception:
            return None
    
    def process_file(self, file_path: Path) -> bool:
        """处理单个队列文件
        
        策略：
        - 如果所有渠道都失败 → 保留文件，下次重试
        - 如果至少一个渠道成功 → 归档文件（部分成功也归档，避免卡死）
        - rate-limited 渠道 → 不重试（推送服务已内置重试逻辑）
        """
        content = self.read_file_content(file_path)
        if not content:
            return False
        
        report_type = self._detect_report_type(file_path.name)
        channels = self._get_channels(report_type)
        
        try:
            result = self.push_service.send(content, channels)
            total_channels = len(channels)
            success_count = sum(1 for v in result.values() if v)
            failed_count = total_channels - success_count
            
            # 【2026-06-11 修复】部分成功也归档，避免文件卡在队列里
            # rate-limited 等临时错误会在下次重试时解决
            # 只要有一个渠道成功就归档，否则保留重试
            if success_count > 0:
                self._mark_as_pushed(file_path)
                return True
            else:
                # 全部失败，保留文件
                print(f"  [TaskQueue] 所有渠道失败，保留文件: {file_path.name}")
                return False
        except Exception as e:
            print(f"  [TaskQueue] 处理异常: {e}，保留文件: {file_path.name}")
            return False
    
    def _detect_report_type(self, filename: str) -> str:
        """检测报告类型"""
        if 'daily' in filename.lower():
            return 'daily'
        elif 'weekly' in filename.lower():
            return 'weekly'
        elif 'noon' in filename.lower():
            return 'noon'
        elif 'evening' in filename.lower():
            return 'evening'
        elif 'growth' in filename.lower():
            return 'growth'
        return 'general'
    
    def _get_channels(self, report_type: str) -> List[str]:
        """根据报告类型获取推送渠道"""
        critical_types = ['daily', 'weekly']
        if report_type in critical_types:
            return ['feishu', 'wechat', 'qq']
        return ['qq']
    
    def _mark_as_pushed(self, file_path: Path):
        """标记文件为已推送"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_name = f"{timestamp}_{file_path.name}"
        shutil.move(str(file_path), str(self.pushed_dir / new_name))
    
    def process_all(self, max_files: int = 10) -> Dict[str, int]:
        """处理所有待推送文件"""
        files = self.get_pending_files()[:max_files]
        results = {'success': 0, 'failed': 0, 'total': len(files)}
        
        for file_path in files:
            if self.process_file(file_path):
                results['success'] += 1
            else:
                results['failed'] += 1
        
        return results
    
    def add_to_queue(self, content: str, report_type: str = 'general') -> str:
        """添加消息到队列"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{report_type}.txt"
        file_path = self.queue_dir / filename
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return str(file_path)
    
    def get_queue_status(self) -> Dict:
        """获取队列状态"""
        pending = self.get_pending_files()
        pushed_count = len(list(self.pushed_dir.glob("*")))
        
        return {
            'pending_count': len(pending),
            'pending_files': [f.name for f in pending],
            'pushed_count': pushed_count
        }
    
    def clean_old_files(self, days_to_keep: int = 7):
        """清理旧文件"""
        cutoff = datetime.now() - timedelta(days=days_to_keep)
        
        for file in self.pushed_dir.glob("*"):
            mtime = datetime.fromtimestamp(file.stat().st_mtime)
            if mtime < cutoff:
                file.unlink()

if __name__ == '__main__':
    queue = TaskQueue()
    queue.add_to_queue("测试消息内容", "general")
    print(f"队列状态: {queue.get_queue_status()}")
    result = queue.process_all()
    print(f"处理结果: {result}")