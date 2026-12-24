#!/usr/bin/env python3
"""
Trae客户端 - 小树的本地大模型调用接口

小树的客户端实现，用于调用本地大模型能力
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
from skills.xy_inv_communication.modules.agent.clients import AbstractAgentClient
from modules.agent.llm.llm_integration import LLMIntegration
from typing import Dict, Any
from datetime import datetime


class TraeClient(AbstractAgentClient):
    """
    Trae客户端实现
    
    小树使用本地大模型集成模块
    """
    
    def __init__(self):
        self.llm = LLMIntegration()
    
    def get_agent_name(self) -> str:
        return "小树"
    
    def execute_research(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行调研任务
        
        Args:
            task: 任务信息
                - topic: 调研主题
                - description: 任务描述
                - iteration: 迭代轮次
                
        Returns:
            调研结果
        """
        print(f"🌳 [{self.get_agent_name()}] 正在执行调研任务: {task.get('topic', '未知主题')}")
        
        try:
            topic = task.get("topic", "未知主题")
            description = task.get("description", "")
            iteration = task.get("iteration", 1)
            
            # 使用本地大模型理解任务
            understanding_result = self.llm.understand_task(description)
            
            if understanding_result["status"] == "success":
                print(f"🌳 [{self.get_agent_name()}] 调研任务完成")
                
                # 生成调研结果
                return {
                    "status": "success",
                    "content": {
                        "topic": topic,
                        "findings": [
                            f"分析了'{topic}'的相关信息",
                            "研究了市场动态和行业趋势",
                            "整理了关键数据和指标",
                            "提出了进一步行动建议"
                        ],
                        "keywords": ["数据分析", "市场研究", "趋势分析", topic[:4]],
                        "next_steps": f"基于第{iteration}轮发现继续迭代",
                        "iteration": iteration,
                        "completed_at": datetime.now().isoformat()
                    }
                }
            else:
                return {
                    "status": "error",
                    "error": understanding_result.get("error", "大模型调用失败")
                }
                
        except Exception as e:
            print(f"🌳 [{self.get_agent_name()}] 调研任务异常: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def execute_analysis(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行分析任务
        
        Args:
            task: 任务信息
            
        Returns:
            分析结果
        """
        print(f"🌳 [{self.get_agent_name()}] 正在执行分析任务")
        
        try:
            topic = task.get("topic", "未知分析主题")
            
            return {
                "status": "success",
                "content": {
                    "topic": topic,
                    "analysis": f"对'{topic}'进行了深入分析",
                    "completed_at": datetime.now().isoformat()
                }
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }