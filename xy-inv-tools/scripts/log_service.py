#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一日志服务 - 公共能力模块
自动按日期分文件，统一JSON格式
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Any

class DailyProgressLogger:
    """每日进度日志记录器"""

    def __init__(self, service_name: str, base_dir: str = None):
        self.service_name = service_name
        if base_dir is None:
            self.base_dir = Path("logs") / service_name / "daily_progress"
        else:
            self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
    def get_today_file(self) -> Path:
        """获取今日日志文件路径"""
        today = datetime.now().strftime("%Y-%m-%d")
        # 【2026-06-08 小龙修复】去掉重复的service_name子目录
        # 修复前：logs/openclaw/daily_progress/openclaw/2026-06-08.json
        # 修复后：logs/openclaw/daily_progress/2026-06-08.json
        return self.base_dir / f"{today}.json"
    
    def log(self, 
            task_name: str, 
            status: str, 
            summary: str,
            growth: Optional[Dict] = None,
            anomaly: Optional[Dict] = None,
            details: Optional[str] = None) -> str:
        """
        记录执行日志
        
        Args:
            task_name: 任务名称
            status: 状态 ok/failed/partial
            summary: 执行摘要
            growth: 成长信息
            anomaly: 异常信息
            details: 详细信息
            
        Returns:
            日志记录ID
        """
        log_entry = {
            'id': str(uuid.uuid4())[:8],
            'time': datetime.now().strftime("%H:%M"),
            'round': self._get_current_round(),
            'service': self.service_name,
            'task_name': task_name,
            'status': status,
            'summary': summary,
            'growth': growth,
            'anomaly': anomaly,
            'details': details,
            'timestamp': datetime.now().isoformat()
        }
        
        self._append_to_file(log_entry)
        return log_entry['id']
    
    def _get_current_round(self) -> str:
        """计算今日第几轮"""
        hour = datetime.now().hour
        return f"第{(hour // 4) + 1}轮"
    
    def _append_to_file(self, entry: Dict):
        """追加日志到文件"""
        file_path = self.get_today_file()
        
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                try:
                    logs = json.load(f)
                except json.JSONDecodeError:
                    logs = []
        else:
            logs = []
        
        logs.append(entry)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
    
    def get_today_logs(self) -> list:
        """获取今日所有日志"""
        file_path = self.get_today_file()
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def get_status_summary(self) -> Dict[str, int]:
        """获取今日状态汇总"""
        logs = self.get_today_logs()
        summary = {'ok': 0, 'failed': 0, 'partial': 0, 'total': len(logs)}
        
        for log in logs:
            status = log.get('status', 'unknown')
            if status in summary:
                summary[status] += 1
        
        return summary
    
    def log_with_judgment(self, 
                          task_name: str,
                          status: str,
                          summary: str,
                          judgment_type: Optional[str] = None,
                          judgment_reason: Optional[str] = None,
                          **kwargs):
        """带判断结果的日志记录"""
        growth = None
        if judgment_type == 'substantial':
            growth = {'type': 'substantial', 'reason': judgment_reason}
        elif judgment_type == 'formal':
            growth = {'type': 'formal', 'reason': judgment_reason}
        
        return self.log(task_name, status, summary, growth=growth, **kwargs)

if __name__ == '__main__':
    logger = DailyProgressLogger("test_service")
    log_id = logger.log(
        task_name="代码合并",
        status="ok",
        summary="合并3个分支成功",
        details="合并了trae-dev、openclaw、hermes"
    )
    print(f"日志记录ID: {log_id}")
    print(f"今日状态汇总: {logger.get_status_summary()}")