#!/usr/bin/env python3
"""
智能任务分配器
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import time
from typing import Any, Dict, List, Optional
from datetime import datetime
from modules.agent.common.communication_channel import AgentCommunicationChannel
from modules.agent.common.collaboration_logger import CollaborationLogger
from modules.agent.intelligence.intelligent_executor import IntelligentTaskExecutor


class TaskAllocator:
    """智能任务分配器"""
    
    def __init__(self):
        self.communication = AgentCommunicationChannel()
        self.logger = CollaborationLogger()
        self.intelligent_executor = IntelligentTaskExecutor()
        self.task_priorities = {
            "data_quality": 10,  # 最高优先级
            "strategy_validation": 8,
            "risk_monitoring": 7,
            "report_generation": 6,
            "performance_analysis": 5,
            "code_optimization": 4,
            "documentation": 3  # 最低优先级
        }
    
    def assign_task(self, task: Dict, available_agents: List[Dict]) -> Optional[Dict]:
        """为任务分配最合适的Agent"""
        task_type = task.get("type", "unknown")
        task_priority = self.task_priorities.get(task_type, 5)
        
        # 根据任务类型和Agent能力匹配
        suitable_agents = []
        
        for agent in available_agents:
            if self.is_agent_suitable(task, agent):
                suitable_agents.append(agent)
        
        if not suitable_agents:
            self.logger.log_error(task["id"], "manager", "无合适的Agent可分配任务")
            return None
        
        # 根据Agent负载和专业度排序
        sorted_agents = self.rank_agents(suitable_agents, task)
        
        # 分配给最佳匹配的Agent
        selected_agent = sorted_agents[0]
        
        # 使用智能任务执行器执行任务
        task_execution_result = self.execute_task_intelligently(task)
        
        if task_execution_result['status'] == 'success':
            task_message = {
                "task_id": task["id"],
                "task_type": task_type,
                "priority": task_priority,
                "description": task.get("description", ""),
                "parameters": task.get("parameters", {}),
                "deadline": task.get("deadline"),
                "assigned_time": datetime.now().isoformat(),
                "execution_result": task_execution_result
            }
            
            if self.communication.send_message("manager", selected_agent["id"], task_message):
                self.logger.log_task_start(task["id"], selected_agent["id"], task.get("description", ""))
                print(f"✅ 任务 {task['id']} 已分配给 {selected_agent['name']}")
                return selected_agent
        
        return None
    
    def execute_task_intelligently(self, task: Dict) -> Dict[str, Any]:
        """智能执行任务"""
        try:
            task_description = task.get("description", "未知任务")
            
            print(f"🧠 开始智能理解任务: {task_description}")
            
            # 使用智能任务执行器
            execution_result = self.intelligent_executor.understand_and_execute_task(task_description)
            
            if execution_result['status'] == 'success':
                print(f"✅ 任务智能执行成功！")
                print(f"代码质量: {execution_result['quality_check']['quality_score']}/100")
                print(f"审查评分: {execution_result['review']['rating']}/100")
                print(f"代码保存到: {execution_result['save_result']['code_path']}")
            else:
                print(f"❌ 任务智能执行失败: {execution_result['error']}")
            
            return execution_result
            
        except Exception as e:
            print(f"❌ 任务执行过程出错: {e}")
            return {"status": "error", "error": str(e)}
    
    def is_agent_suitable(self, task: Dict, agent: Dict) -> bool:
        """判断Agent是否适合该任务"""
        agent_abilities = agent.get("abilities", [])
        task_requirements = task.get("requirements", [])
        
        # 检查Agent是否具备任务要求的能力（至少满足一个要求）
        if task_requirements:
            has_required_ability = False
            for requirement in task_requirements:
                if requirement in agent_abilities:
                    has_required_ability = True
                    break
            if not has_required_ability:
                return False
        
        # 检查任务类型匹配
        task_type = task.get("type", "unknown")
        agent_specialization = agent.get("specialization", "general")
        
        # 对于策略验证任务，如果任务类型包含"strategy"或"validation"，且Agent专长包含"strategy"，则匹配
        if task_type == "strategy_validation" and agent_specialization == "strategy_analysis":
            return True
            
        # 对于性能分析任务，如果任务类型包含"performance"，且Agent专长包含"strategy_analysis"，则匹配
        if task_type == "performance_analysis" and agent_specialization == "strategy_analysis":
            return True
            
        return agent_specialization == "general" or task_type in agent_specialization or agent_specialization in task_type
    
    def rank_agents(self, agents: List[Dict], task: Dict) -> List[Dict]:
        """对Agent进行排名"""
        ranked_agents = []
        
        for agent in agents:
            score = 0
            
            # 专业度匹配得分
            agent_specialization = agent.get("specialization", "general")
            task_type = task.get("type", "unknown")
            
            if agent_specialization == "general":
                score += 0
            elif task_type in agent_specialization or agent_specialization in task_type:
                score += 30
            else:
                score += 0
            
            # 能力匹配得分（任务要求的能力与Agent能力的匹配度）
            task_requirements = task.get("requirements", [])
            agent_abilities = agent.get("abilities", [])
            
            if task_requirements:
                matched_abilities = set(task_requirements) & set(agent_abilities)
                score += len(matched_abilities) * 10
            
            # 成功率得分
            success_rate = agent.get("success_rate", 0.85)
            score += success_rate * 20
            
            # 响应时间得分
            avg_response_time = agent.get("avg_response_time", 15)
            if avg_response_time <= 5:
                score += 20
            elif avg_response_time <= 10:
                score += 15
            elif avg_response_time <= 15:
                score += 10
            elif avg_response_time <= 30:
                score += 5
            
            # 负载得分（负载越低得分越高）
            current_load = agent.get("current_load", 0)
            if current_load == 0:
                score += 30
            elif current_load == 1:
                score += 20
            elif current_load == 2:
                score += 10
            elif current_load == 3:
                score += 5
            
            ranked_agents.append({"agent": agent, "score": score})
        
        # 按得分排序（得分高的优先）
        ranked_agents.sort(key=lambda x: x["score"], reverse=True)
        
        return [x["agent"] for x in ranked_agents]


def auto_commit_code():
    """
    自动代码提交函数 - 在任务执行完成后自动提交代码到远程仓库
    """
    import os
    import subprocess
    from datetime import datetime
    
    try:
        print("🚀 检查代码变更...")
        
        # 检查是否在Git仓库中
        if not os.path.exists(".git"):
            print("❌ 不在Git仓库中")
            return False
            
        # 检查是否有未提交的代码
        result = subprocess.run(["git", "status"], 
                            capture_output=True, text=True, check=True)
        
        if "nothing to commit" in result.stdout:
            print("ℹ️  没有代码需要提交")
            return True
            
        # 检查Git状态
        result = subprocess.run(["git", "add", "."], 
                            capture_output=True, text=True, check=True)
        
        # 获取提交消息
        commit_message = f"自动提交: 任务执行完成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        # 提交代码
        print(f"✅ 提交代码: {commit_message}")
        result = subprocess.run(["git", "commit", "-m", commit_message],
                            capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ 提交失败: {result.stderr}")
            return False
            
        # 推送到远程仓库
        print("🚀 推送到远程仓库...")
        result = subprocess.run(["git", "push", "origin", "openclaw"],
                            capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"❌ 推送失败: {result.stderr}")
            return False
            
        print("✅ 代码提交成功！")
        return True
        
    except Exception as e:
        print(f"❌ 代码提交过程出错: {e}")
        import traceback
        print(traceback.format_exc())
        return False


# 测试功能
if __name__ == "__main__":
    print("🧪 测试TaskAllocator类")
    
    allocator = TaskAllocator()
    
    # 测试TaskAllocator类是否包含所需方法
    print("🎯 测试TaskAllocator类方法:")
    print(f"assign_task: {hasattr(allocator, 'assign_task')}")
    print(f"is_agent_suitable: {hasattr(allocator, 'is_agent_suitable')}")
    print(f"rank_agents: {hasattr(allocator, 'rank_agents')}")
    print(f"execute_task_intelligently: {hasattr(allocator, 'execute_task_intelligently')}")
    
    if all([
        hasattr(allocator, 'assign_task'),
        hasattr(allocator, 'is_agent_suitable'), 
        hasattr(allocator, 'rank_agents'),
        hasattr(allocator, 'execute_task_intelligently')
    ]):
        print("✅ TaskAllocator类方法测试成功！")
    else:
        print("❌ TaskAllocator类方法测试失败！")
    
    # 测试智能执行功能
    print("\n🧠 测试智能任务执行功能:")
    test_task = {
        "id": "task_test_001",
        "description": "开发策略验证系统的鲁棒性增强功能",
        "type": "strategy_validation"
    }
    
    result = allocator.execute_task_intelligently(test_task)
    print(f"\n执行结果: {result['status']}")
    
    if result['status'] == 'success':
        print(f"质量评分: {result['quality_check']['quality_score']}")
        print(f"审查评分: {result['review']['rating']}")
        print(f"文件路径: {result['save_result']['code_path']}")
