#!/usr/bin/env python3
"""
Agent客户端接口层
为不同的Agent提供统一的调用接口
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class AbstractAgentClient(ABC):
    """
    Agent客户端抽象基类
    定义Agent必须实现的接口方法
    """
    
    @abstractmethod
    def get_agent_name(self) -> str:
        """返回Agent名称"""
        pass
    
    @abstractmethod
    def execute_research(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行调研任务
        
        Args:
            task: 任务信息，包含topic、description、iteration等字段
            
        Returns:
            调研结果，格式如下：
            {
                "status": "success" | "error",
                "content": {
                    "topic": str,
                    "findings": List[str],
                    "keywords": List[str],
                    "next_steps": str,
                    "iteration": int
                },
                "error": str (仅当status为error时)
            }
        """
        pass
    
    @abstractmethod
    def execute_analysis(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行分析任务
        
        Args:
            task: 任务信息
            
        Returns:
            分析结果
        """
        pass


class AgentClientFactory:
    """
    Agent客户端工厂
    根据角色名称创建对应的Agent客户端
    """
    
    @staticmethod
    def create_client(role: str) -> Optional[AbstractAgentClient]:
        """
        创建Agent客户端
        
        Args:
            role: Agent角色名称 (openclaw/hermes/trae)
            
        Returns:
            对应的Agent客户端实例
        """
        role = role.lower().strip()
        
        if role == "openclaw":
            from .openclaw_client import OpenClawClient
            return OpenClawClient()
        elif role == "hermes":
            from .hermes_client import HermesClient
            return HermesClient()
        elif role == "trae":
            from .trae_client import TraeClient
            return TraeClient()
        else:
            return None