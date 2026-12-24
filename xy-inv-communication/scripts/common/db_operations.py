#!/usr/bin/env python3
"""
Agent协作数据库操作类
用于管理任务分配、执行日志和消息通信的存储
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sqlite3
import json
from datetime import datetime
from typing import Any, Dict, List, Optional
import os

class AgentCollaborationDB:
    """Agent协作系统的数据库操作类"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            from modules.core.path_config import DATA_PATH as DATA_DIR
            self.db_path = os.path.join(DATA_DIR, "agent_collaboration_logs.db")
        else:
            self.db_path = db_path
        
        # 确保数据库目录存在
        db_dir = os.path.dirname(self.db_path)
        if not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            print(f"✅ 数据库目录创建成功: {db_dir}")
            
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表结构"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建任务表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'pending',
                    assigned_agent TEXT,
                    parameters TEXT,
                    priority INTEGER DEFAULT 5,
                    created_time TEXT,
                    assigned_time TEXT,
                    completed_time TEXT,
                    result TEXT
                )
            ''')
            
            # 创建任务执行日志表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS task_execution_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT,
                    agent TEXT,
                    description TEXT,
                    type TEXT,
                    status TEXT,
                    details TEXT,
                    timestamp TEXT,
                    FOREIGN KEY (task_id) REFERENCES tasks(id)
                )
            ''')
            
            # 创建Agent状态表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS agent_status (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    status TEXT DEFAULT 'online',
                    current_load INTEGER DEFAULT 0,
                    avg_response_time REAL DEFAULT 60,
                    success_rate REAL DEFAULT 0.8,
                    last_active TEXT,
                    specialization TEXT,
                    abilities TEXT
                )
            ''')
            
            # 创建消息通信表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT,
                    receiver TEXT,
                    content TEXT,
                    priority INTEGER DEFAULT 5,
                    status TEXT DEFAULT 'pending',
                    sent_time TEXT,
                    received_time TEXT,
                    read_time TEXT
                )
            ''')
            
            # 创建消息响应表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS message_responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id INTEGER,
                    response TEXT,
                    status TEXT DEFAULT 'pending',
                    sent_time TEXT,
                    FOREIGN KEY (message_id) REFERENCES messages(id)
                )
            ''')
            
            # 创建广播消息表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS broadcasts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT,
                    topic TEXT,
                    content TEXT,
                    priority INTEGER DEFAULT 5,
                    status TEXT DEFAULT 'pending',
                    sent_time TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"❌ 初始化数据库失败: {e}")
    
    # 任务管理方法
    def save_task(self, task: Dict) -> bool:
        """保存任务"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO tasks (
                    id, type, description, status, assigned_agent, parameters, 
                    priority, created_time, assigned_time, completed_time, result
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                task["id"],
                task.get("type", "unknown"),
                task.get("description", ""),
                task.get("status", "pending"),
                task.get("assigned_agent"),
                json.dumps(task.get("parameters", {})),
                task.get("priority", 5),
                task.get("created_time", datetime.now().isoformat()),
                task.get("assigned_time"),
                task.get("completed_time"),
                json.dumps(task.get("result", {}))
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 保存任务失败: {e}")
            return False
    
    def get_task(self, task_id: str) -> Optional[Dict]:
        """获取任务信息"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row[0],
                    "type": row[1],
                    "description": row[2],
                    "status": row[3],
                    "assigned_agent": row[4],
                    "parameters": json.loads(row[5]) if row[5] else {},
                    "priority": row[6],
                    "created_time": row[7],
                    "assigned_time": row[8],
                    "completed_time": row[9],
                    "result": json.loads(row[10]) if row[10] else {}
                }
            
            conn.close()
            return None
        except Exception as e:
            print(f"❌ 获取任务信息失败: {e}")
            return None
    
    def update_task_status(self, task_id: str, status: str) -> bool:
        """更新任务状态"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE tasks 
                SET status = ?, 
                    completed_time = ? 
                WHERE id = ?
            ''', (
                status,
                datetime.now().isoformat() if status == "completed" else None,
                task_id
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 更新任务状态失败: {e}")
            return False
    
    # 日志管理方法
    def save_log_entry(self, log_entry: Dict) -> bool:
        """保存日志条目"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO task_execution_logs (
                    task_id, agent, description, type, status, details, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                log_entry.get("task_id"),
                log_entry.get("agent"),
                log_entry.get("description", ""),
                log_entry.get("type", "unknown"),
                log_entry.get("status", "unknown"),
                json.dumps(log_entry.get("details", {})),
                log_entry.get("timestamp", datetime.now().isoformat())
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 保存日志失败: {e}")
            return False
    
    def get_task_logs(self, task_id: str) -> List[Dict]:
        """获取任务日志"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM task_execution_logs 
                WHERE task_id = ? 
                ORDER BY timestamp
            ''', (task_id,))
            
            logs = []
            for row in cursor.fetchall():
                logs.append({
                    "id": row[0],
                    "task_id": row[1],
                    "agent": row[2],
                    "description": row[3],
                    "type": row[4],
                    "status": row[5],
                    "details": json.loads(row[6]) if row[6] else {},
                    "timestamp": row[7]
                })
            
            conn.close()
            return logs
        except Exception as e:
            print(f"❌ 获取任务日志失败: {e}")
            return []
    
    def get_agent_logs(self, agent: str, time_range: Optional[Dict] = None) -> List[Dict]:
        """获取Agent日志"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = 'SELECT * FROM task_execution_logs WHERE agent = ?'
            params = (agent,)
            
            if time_range:
                query += ' AND timestamp BETWEEN ? AND ?'
                params += (time_range["start"], time_range["end"])
            
            query += ' ORDER BY timestamp'
            
            cursor.execute(query, params)
            
            logs = []
            for row in cursor.fetchall():
                logs.append({
                    "id": row[0],
                    "task_id": row[1],
                    "agent": row[2],
                    "description": row[3],
                    "type": row[4],
                    "status": row[5],
                    "details": json.loads(row[6]) if row[6] else {},
                    "timestamp": row[7]
                })
            
            conn.close()
            return logs
        except Exception as e:
            print(f"❌ 获取Agent日志失败: {e}")
            return []
    
    # Agent管理方法
    def save_agent_status(self, agent_status: Dict) -> bool:
        """保存Agent状态"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO agent_status (
                    id, name, type, status, current_load, avg_response_time, 
                    success_rate, last_active, specialization, abilities
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                agent_status["id"],
                agent_status.get("name", "Unknown"),
                agent_status.get("type", "unknown"),
                agent_status.get("status", "online"),
                agent_status.get("current_load", 0),
                agent_status.get("avg_response_time", 60),
                agent_status.get("success_rate", 0.8),
                agent_status.get("last_active", datetime.now().isoformat()),
                agent_status.get("specialization", "general"),
                json.dumps(agent_status.get("abilities", []))
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 保存Agent状态失败: {e}")
            return False
    
    def get_agent_status(self, agent_id: str) -> Optional[Dict]:
        """获取Agent状态"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM agent_status WHERE id = ?', (agent_id,))
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row[0],
                    "name": row[1],
                    "type": row[2],
                    "status": row[3],
                    "current_load": row[4],
                    "avg_response_time": row[5],
                    "success_rate": row[6],
                    "last_active": row[7],
                    "specialization": row[8],
                    "abilities": json.loads(row[9]) if row[9] else []
                }
            
            conn.close()
            return None
        except Exception as e:
            print(f"❌ 获取Agent状态失败: {e}")
            return None
    
    # 消息管理方法
    def save_message(self, message: Dict) -> bool:
        """保存消息"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO messages (
                    sender, receiver, content, priority, status, sent_time
                ) VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                message.get("sender"),
                message.get("receiver"),
                json.dumps(message.get("content", {})),
                message.get("priority", 5),
                message.get("status", "pending"),
                message.get("sent_time", datetime.now().isoformat())
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 保存消息失败: {e}")
            return False
    
    def get_pending_message(self, receiver: str) -> Optional[Dict]:
        """获取待处理消息"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM messages 
                WHERE receiver = ? AND status = 'pending' 
                ORDER BY priority DESC, sent_time
            ''', (receiver,))
            
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row[0],
                    "sender": row[1],
                    "receiver": row[2],
                    "content": json.loads(row[3]) if row[3] else {},
                    "priority": row[4],
                    "status": row[5],
                    "sent_time": row[6],
                    "received_time": row[7],
                    "read_time": row[8]
                }
            
            conn.close()
            return None
        except Exception as e:
            print(f"❌ 获取待处理消息失败: {e}")
            return None
    
    def update_message_status(self, message_id: int, status: str) -> bool:
        """更新消息状态"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            update_fields = {
                "status": status
            }
            
            if status == "read":
                update_fields["read_time"] = datetime.now().isoformat()
            elif status == "received":
                update_fields["received_time"] = datetime.now().isoformat()
            
            cursor.execute('''
                UPDATE messages 
                SET status = ?, received_time = ?, read_time = ? 
                WHERE id = ?
            ''', (
                update_fields["status"],
                update_fields.get("received_time"),
                update_fields.get("read_time"),
                message_id
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 更新消息状态失败: {e}")
            return False
    
    def save_response(self, message_id: int, response: Dict, status: str = "completed") -> bool:
        """保存响应"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO message_responses (message_id, response, status, sent_time)
                VALUES (?, ?, ?, ?)
            ''', (
                message_id,
                json.dumps(response),
                status,
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 保存响应失败: {e}")
            return False
    
    def get_response(self, message_id: int) -> Optional[Dict]:
        """获取响应"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM message_responses 
                WHERE message_id = ? 
                ORDER BY sent_time DESC
            ''', (message_id,))
            
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row[0],
                    "message_id": row[1],
                    "response": json.loads(row[2]) if row[2] else {},
                    "status": row[3],
                    "sent_time": row[4]
                }
            
            conn.close()
            return None
        except Exception as e:
            print(f"❌ 获取响应失败: {e}")
            return None
    
    # 广播消息方法
    def save_broadcast(self, broadcast: Dict) -> bool:
        """保存广播消息"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO broadcasts (
                    sender, topic, content, priority, status, sent_time
                ) VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                broadcast.get("sender"),
                broadcast.get("topic"),
                json.dumps(broadcast.get("content", {})),
                broadcast.get("priority", 5),
                broadcast.get("status", "pending"),
                broadcast.get("sent_time", datetime.now().isoformat())
            ))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ 保存广播消息失败: {e}")
            return False
    
    def get_broadcast_messages(self, topic: str, start_time: Optional[str] = None) -> List[Dict]:
        """获取广播消息"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = 'SELECT * FROM broadcasts WHERE topic = ?'
            params = (topic,)
            
            if start_time:
                query += ' AND sent_time >= ?'
                params += (start_time,)
            
            query += ' ORDER BY sent_time'
            
            cursor.execute(query, params)
            
            broadcasts = []
            for row in cursor.fetchall():
                broadcasts.append({
                    "id": row[0],
                    "sender": row[1],
                    "topic": row[2],
                    "content": json.loads(row[3]) if row[3] else {},
                    "priority": row[4],
                    "status": row[5],
                    "sent_time": row[6]
                })
            
            conn.close()
            return broadcasts
        except Exception as e:
            print(f"❌ 获取广播消息失败: {e}")
            return []
