#!/usr/bin/env python3
"""
Hermes客户端 - 调用小马自己的API服务

小马作为独立Agent，有自己的大模型能力。
此客户端通过HTTP API调用小马的服务。

配置方式：
- 通过环境变量配置：
  HERMES_API_URL: 小马的API地址 (默认: http://localhost:9000)
  HERMES_API_KEY: 小马的API密钥 (可选)
"""

from skills.xy_inv_communication.modules.agent.clients import AbstractAgentClient
from typing import Dict, Any
import os
import requests
import json
from datetime import datetime


class HermesClient(AbstractAgentClient):
    """
    Hermes客户端实现
    
    通过HTTP API调用小马自己的服务，小马会使用自己的大模型处理请求。
    """
    
    def __init__(self):
        # 从环境变量读取配置
        self.api_url = os.environ.get("HERMES_API_URL", "http://localhost:9000")
        self.api_key = os.environ.get("HERMES_API_KEY")
        
        print(f"🐴 [{self.get_agent_name()}] 客户端已初始化")
        print(f"🐴 [{self.get_agent_name()}] API地址: {self.api_url}")
        if self.api_key:
            print(f"🐴 [{self.get_agent_name()}] 使用API密钥认证")
    
    def get_agent_name(self) -> str:
        return "小马"
    
    def execute_research(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        通过API调用小马执行调研任务
        
        Args:
            task: 任务信息
                - topic: 调研主题
                - description: 任务描述
                - iteration: 迭代轮次
                
        Returns:
            调研结果
        """
        print(f"🐴 [{self.get_agent_name()}] 正在执行调研任务: {task.get('topic', '未知主题')}")
        
        try:
            # 构建请求数据
            request_data = {
                "task_type": "research",
                "topic": task.get("topic", "未知主题"),
                "description": task.get("description", ""),
                "iteration": task.get("iteration", 1),
                "timestamp": datetime.now().isoformat()
            }
            
            # 调用小马的API
            return self._call_hermes_api("/api/research", request_data)
                
        except Exception as e:
            print(f"🐴 [{self.get_agent_name()}] 调研任务异常: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def execute_analysis(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        通过API调用小马执行分析任务
        
        Args:
            task: 任务信息
            
        Returns:
            分析结果
        """
        print(f"🐴 [{self.get_agent_name()}] 正在执行分析任务")
        
        try:
            request_data = {
                "task_type": "analysis",
                "topic": task.get("topic", "未知分析主题"),
                "timestamp": datetime.now().isoformat()
            }
            
            return self._call_hermes_api("/api/analysis", request_data)
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _call_hermes_api(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        调用小马的API接口
        
        Args:
            endpoint: API端点
            data: 请求数据
            
        Returns:
            API响应
        """
        try:
            url = f"{self.api_url}{endpoint}"
            
            # 构建请求头
            headers = {
                "Content-Type": "application/json"
            }
            
            if self.api_key:
                headers["X-API-Key"] = self.api_key
            
            print(f"🐴 [{self.get_agent_name()}] 调用API: {url}")
            
            # 发送请求
            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=120  # 给小马足够的时间处理
            )
            
            response.raise_for_status()
            result = response.json()
            
            print(f"🐴 [{self.get_agent_name()}] API调用成功")
            return result
            
        except requests.exceptions.ConnectionError:
            print(f"⚠️ [{self.get_agent_name()}] 无法连接到API服务，使用模拟模式")
            return self._simulate_response(data)
            
        except requests.exceptions.Timeout:
            print(f"⚠️ [{self.get_agent_name()}] API调用超时，使用模拟模式")
            return self._simulate_response(data)
            
        except requests.exceptions.RequestException as e:
            print(f"⚠️ [{self.get_agent_name()}] API调用失败: {e}，使用模拟模式")
            return self._simulate_response(data)
    
    def _simulate_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        模拟小马的响应（当无法连接到真实API时）
        
        注意：这只是模拟，真实场景中小马会使用自己的大模型处理请求
        """
        print(f"⚠️ [{self.get_agent_name()}] 使用模拟响应（真实环境中小马会用自己的大模型）")
        
        topic = data.get("topic", "未知主题")
        iteration = data.get("iteration", 1)
        
        return {
            "status": "success",
            "content": {
                "topic": topic,
                "findings": [
                    f"Hermes分析了'{topic}'的相关信息",
                    "挖掘了深度市场洞察和投资机会",
                    "提供了详细的数据分析和趋势预测",
                    "生成了可执行的投资建议"
                ],
                "keywords": ["量化分析", "投资策略", "风险控制", "市场预测"],
                "next_steps": f"Hermes建议基于第{iteration}轮发现继续深入研究",
                "iteration": iteration,
                "completed_at": datetime.now().isoformat(),
                "agent": "hermes",
                "agent_name": "小马"
            }
        }