#!/usr/bin/env python3
"""
记录Agent协作过程的日志系统
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import json
from typing import Any, Dict, List, Optional
from datetime import datetime
from modules.core.db_helper import AgentCollaborationDB

class CollaborationLogger:
    """记录Agent协作过程的日志系统"""
    
    def __init__(self):
        self.db = AgentCollaborationDB()
    
    def log_task_start(self, task_id: str, agent: str, description: str):
        """记录任务开始"""
        log_entry = {
            "task_id": task_id,
            "agent": agent,
            "description": description,
            "timestamp": datetime.now().isoformat(),
            "type": "task_start",
            "status": "running",
            "details": {}
        }
        
        try:
            self.db.save_log_entry(log_entry)
            print(f"✅ 任务开始: {task_id} - {description}")
        except Exception as e:
            print(f"❌ 记录任务开始失败: {e}")
    
    def log_task_progress(self, task_id: str, agent: str, progress: int, details: Optional[Dict] = None):
        """记录任务进度"""
        log_entry = {
            "task_id": task_id,
            "agent": agent,
            "timestamp": datetime.now().isoformat(),
            "type": "task_progress",
            "status": "running",
            "details": {
                "progress": progress,
                "additional_info": details or {}
            }
        }
        
        try:
            self.db.save_log_entry(log_entry)
            print(f"📊 任务进度: {task_id} - {progress}%")
        except Exception as e:
            print(f"❌ 记录任务进度失败: {e}")
    
    def log_task_completion(self, task_id: str, agent: str, result: Dict, metrics: Optional[Dict] = None):
        """记录任务完成"""
        log_entry = {
            "task_id": task_id,
            "agent": agent,
            "timestamp": datetime.now().isoformat(),
            "type": "task_completion",
            "status": "completed",
            "details": {
                "result": result,
                "metrics": metrics or {}
            }
        }
        
        try:
            self.db.save_log_entry(log_entry)
            print(f"🎉 任务完成: {task_id}")
        except Exception as e:
            print(f"❌ 记录任务完成失败: {e}")
    
    def log_error(self, task_id: str, agent: str, error: str, context: Optional[Dict] = None):
        """记录错误"""
        log_entry = {
            "task_id": task_id,
            "agent": agent,
            "timestamp": datetime.now().isoformat(),
            "type": "error",
            "status": "failed",
            "details": {
                "error": error,
                "context": context or {}
            }
        }
        
        try:
            self.db.save_log_entry(log_entry)
            print(f"❌ 任务错误: {task_id} - {error}")
        except Exception as e:
            print(f"❌ 记录错误失败: {e}")
    
    def log_agent_status(self, agent: str, status: str, resource_usage: Optional[Dict] = None):
        """记录Agent状态"""
        log_entry = {
            "agent": agent,
            "timestamp": datetime.now().isoformat(),
            "type": "agent_status",
            "status": status,
            "details": {
                "resource_usage": resource_usage or {}
            }
        }
        
        try:
            self.db.save_log_entry(log_entry)
        except Exception as e:
            print(f"❌ 记录Agent状态失败: {e}")
    
    def log_collaboration_summary(self, task_id: str, collaboration_result: Dict):
        """记录协作摘要"""
        log_entry = {
            "task_id": task_id,
            "timestamp": datetime.now().isoformat(),
            "type": "collaboration_summary",
            "status": "completed",
            "details": collaboration_result
        }
        
        try:
            self.db.save_log_entry(log_entry)
            print(f"📋 协作摘要: {task_id}")
        except Exception as e:
            print(f"❌ 记录协作摘要失败: {e}")
    
    def get_task_logs(self, task_id: str) -> List[Dict]:
        """获取任务日志"""
        try:
            return self.db.get_task_logs(task_id)
        except Exception as e:
            print(f"❌ 获取任务日志失败: {e}")
            return []
    
    def get_agent_logs(self, agent: str, time_range: Optional[Dict] = None) -> List[Dict]:
        """获取Agent日志"""
        try:
            return self.db.get_agent_logs(agent, time_range)
        except Exception as e:
            print(f"❌ 获取Agent日志失败: {e}")
            return []
