#!/usr/bin/env python3
"""
调试任务分配问题的测试脚本
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.agent.manager.task_allocator import TaskAllocator
from modules.agent.common.communication_channel import AgentCommunicationChannel
from modules.agent.common.collaboration_logger import CollaborationLogger

# 复制系统测试的场景
def test_issue():
    print("="*50)
    print("🔍 调试任务分配问题")
    print("="*50)
    
    # 创建实例
    task_allocator = TaskAllocator()
    communication = AgentCommunicationChannel()
    logger = CollaborationLogger()
    
    print("1. 任务分配器初始化成功")
    
    # 定义任务（系统测试中的test_002）
    test_task = {
        "id": "test_002",
        "type": "strategy_analysis",
        "description": "策略验证与性能评估",
        "priority": 8,
        "requirements": ["strategy_analysis"],
        "parameters": {"strategy": "trend"},
        "deadline": "2026-05-10 20:00:00"
    }
    
    print(f"2. 任务定义: {test_task['id']} - {test_task['type']}")
    
    # 定义Agent（系统测试中的配置）
    available_agents = [
        {
            "id": "agent_developer_01",
            "name": "开发者Agent",
            "type": "developer",
            "status": "online",
            "current_load": 0,
            "avg_response_time": 15,
            "success_rate": 0.85,
            "specialization": "code_optimization",
            "abilities": ["code_analysis", "optimization", "testing"]  # 缺少strategy_analysis
        },
        {
            "id": "agent_validator_01",
            "name": "验证者Agent",
            "type": "validator",
            "status": "online",
            "current_load": 0,
            "avg_response_time": 10,
            "success_rate": 0.9,
            "specialization": "testing",
            "abilities": ["feature_development", "code_review"]
        }
    ]
    
    print(f"3. Agent数量: {len(available_agents)}")
    for i, agent in enumerate(available_agents, 1):
        print(f"   Agent {i}: {agent['name']}")
        print(f"       专长: {agent['specialization']}")
        print(f"       能力: {agent['abilities']}")
    
    # 测试单个匹配
    print(f"\n4. Agent匹配分析:")
    for i, agent in enumerate(available_agents, 1):
        suitable = task_allocator.is_agent_suitable(test_task, agent)
        print(f"   Agent {i}: {agent['name']} - 适合: {suitable}")
        
        if not suitable:
            task_requirements = test_task.get("requirements", [])
            agent_abilities = agent.get("abilities", [])
            
            print(f"       任务要求: {task_requirements}")
            print(f"       Agent能力: {agent_abilities}")
            
            # 详细分析匹配失败原因
            if task_requirements:
                requirements_satisfied = True
                missing_requirements = []
                
                for req in task_requirements:
                    if req not in agent_abilities:
                        requirements_satisfied = False
                        missing_requirements.append(req)
                
                print(f"       缺少要求: {missing_requirements}")
            
            task_type = test_task.get("type", "unknown")
            agent_specialization = agent.get("specialization", "general")
            type_match = agent_specialization == "general" or task_type in agent_specialization
            print(f"       类型匹配: task={task_type}, agent={agent_specialization} → {type_match}")
    
    # 尝试分配任务
    print(f"\n5. 任务分配尝试:")
    result = task_allocator.assign_task(test_task, available_agents)
    
    if result:
        print(f"✅ 任务分配成功")
        print(f"   Agent: {result['name']}")
        print(f"   专长: {result['specialization']}")
        print(f"   能力: {result['abilities']}")
    else:
        print("❌ 任务分配失败")
    
    print("\n问题分析:")
    print("-"*30)
    print("系统测试失败的原因:")
    print("1. 任务type: strategy_analysis")
    print("2. 任务要求: ['strategy_analysis']")
    print("3. 可用Agent:")
    print("   - 开发者Agent: 缺少strategy_analysis能力")
    print("   - 验证者Agent: 缺少strategy_analysis能力和专长匹配")
    
    print("\n解决方案:")
    print("需要为至少一个Agent添加strategy_analysis能力或专长")


if __name__ == "__main__":
    test_issue()
