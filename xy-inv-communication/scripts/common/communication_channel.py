#!/usr/bin/env python3
"""
Agent间通信的中央通道
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import json
import time
from typing import Any, Dict, List, Optional
from datetime import datetime
from modules.core.db_helper import AgentCollaborationDB

class AgentCommunicationChannel:
    """Agent间通信的中央通道"""
    
    def __init__(self):
        self.db = AgentCollaborationDB()
        self.timeout = 30  # 默认超时时间（秒）
    
    def send_message(self, sender: str, receiver: str, message: Dict, priority: int = 1):
        """发送消息"""
        try:
            message_data = {
                "sender": sender,
                "receiver": receiver,
                "content": message,
                "priority": priority,
                "sent_time": datetime.now().isoformat(),
                "status": "pending"
            }
            
            self.db.save_message(message_data)
            return True
        except Exception as e:
            print(f"❌ 发送消息失败: {e}")
            return False
    
    def receive_message(self, receiver: str, timeout: Optional[int] = None) -> Optional[Dict]:
        """接收消息"""
        timeout = timeout or self.timeout
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # 获取未读消息
                message = self.db.get_pending_message(receiver)
                if message:
                    # 标记为已读
                    self.db.update_message_status(message["id"], "read")
                    return message
                time.sleep(0.5)
            except Exception as e:
                print(f"❌ 接收消息失败: {e}")
                time.sleep(1)
        
        return None
    
    def broadcast_message(self, sender: str, topic: str, message: Dict, priority: int = 1):
        """广播消息"""
        try:
            broadcast_data = {
                "sender": sender,
                "topic": topic,
                "content": message,
                "priority": priority,
                "sent_time": datetime.now().isoformat(),
                "status": "pending"
            }
            
            self.db.save_broadcast(broadcast_data)
            return True
        except Exception as e:
            print(f"❌ 广播消息失败: {e}")
            return False
    
    def get_broadcast_messages(self, topic: str, start_time: Optional[str] = None) -> List[Dict]:
        """获取广播消息"""
        try:
            return self.db.get_broadcast_messages(topic, start_time)
        except Exception as e:
            print(f"❌ 获取广播消息失败: {e}")
            return []
    
    def send_response(self, message_id: int, response: Dict, status: str = "completed"):
        """发送响应"""
        try:
            self.db.save_response(message_id, response, status)
            return True
        except Exception as e:
            print(f"❌ 发送响应失败: {e}")
            return False
    
    def get_response(self, message_id: int) -> Optional[Dict]:
        """获取响应"""
        try:
            return self.db.get_response(message_id)
        except Exception as e:
            print(f"❌ 获取响应失败: {e}")
            return None
