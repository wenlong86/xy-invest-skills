#!/usr/bin/env python3
"""
🧪 测试多Agent协作系统基础功能
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from modules.agent.common.communication_channel import AgentCommunicationChannel
from modules.agent.common.collaboration_logger import CollaborationLogger
from modules.agent.common.db_operations import AgentCollaborationDB
from modules.agent.manager.task_allocator import TaskAllocator

def test_agent_collaboration_system():
    """测试Agent协作系统基础功能"""
    print("="*60)
    print("🧪 测试多Agent协作系统基础功能")
    print("="*60)
    
    # 测试1: 数据库初始化
    print("\n测试1: 初始化Agent协作数据库")
    try:
        db = AgentCollaborationDB()
        print("✅ 数据库初始化成功")
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        return False
    
    # 测试2: 通信通道
    print("\n测试2: 初始化通信通道")
    try:
        communication = AgentCommunicationChannel()
        print("✅ 通信通道初始化成功")
    except Exception as e:
        print(f"❌ 通信通道初始化失败: {e}")
        return False
    
    # 测试3: 协作日志
    print("\n测试3: 初始化协作日志")
    try:
        logger = CollaborationLogger()
        print("✅ 协作日志初始化成功")
    except Exception as e:
        print(f"❌ 协作日志初始化失败: {e}")
        return False
    
    # 测试4: 任务分配器
    print("\n测试4: 初始化任务分配器")
    try:
        task_allocator = TaskAllocator()
        print("✅ 任务分配器初始化成功")
    except Exception as e:
        print(f"❌ 任务分配器初始化失败: {e}")
        return False
    
    # 测试5: 数据库操作 - 保存Agent状态
    print("\n测试5: 保存Agent状态")
    try:
        db = AgentCollaborationDB()
        agent_status = {
            "id": "agent_developer_01",
            "name": "开发者Agent",
            "type": "developer",
            "status": "online",
            "current_load": 3,
            "avg_response_time": 12,
            "success_rate": 0.85,
            "specialization": "code_optimization",
            "abilities": ["code_analysis", "optimization", "testing"]
        }
        db.save_agent_status(agent_status)
        print("✅ Agent状态保存成功")
    except Exception as e:
        print(f"❌ 保存Agent状态失败: {e}")
        return False
    
    # 测试6: 数据库操作 - 获取Agent状态
    print("\n测试6: 获取Agent状态")
    try:
        db = AgentCollaborationDB()
        agent = db.get_agent_status("agent_developer_01")
        if agent:
            print(f"✅ Agent状态获取成功: {agent['name']} ({agent['status']})")
            print(f"   负载: {agent['current_load']}, 响应时间: {agent['avg_response_time']}s")
            print(f"   成功率: {agent['success_rate']:.1%}, 专业: {agent['specialization']}")
        else:
            print("❌ 未找到Agent状态")
            return False
    except Exception as e:
        print(f"❌ 获取Agent状态失败: {e}")
        return False
    
    # 测试7: 任务分配 - 获取候选Agent
    print("\n测试7: 获取候选Agent")
    try:
        available_agents = [
            {
                "id": "agent_developer_01",
                "name": "开发者Agent",
                "type": "developer",
                "status": "online",
                "current_load": 3,
                "avg_response_time": 12,
                "success_rate": 0.85,
                "specialization": "code_optimization",
                "abilities": ["code_analysis", "optimization", "testing"]
            },
            {
                "id": "agent_validator_01",
                "name": "验证者Agent",
                "type": "validator",
                "status": "online",
                "current_load": 2,
                "avg_response_time": 8,
                "success_rate": 0.9,
                "specialization": "testing",
                "abilities": ["feature_development", "code_review"]
            }
        ]
        
        test_task = {
            "id": "task_001",
            "type": "code_optimization",
            "description": "优化策略验证代码性能",
            "priority": 8,
            "requirements": ["code_analysis", "optimization"],
            "parameters": {"target_file": "strategy_validator.py", "optimization_goals": ["speed"]},
            "deadline": "2026-05-15T18:00:00"
        }
        
        assigned_agent = task_allocator.assign_task(test_task, available_agents)
        if assigned_agent:
            print(f"✅ 任务分配成功: {assigned_agent['name']} ({assigned_agent['id']})")
        else:
            print("❌ 任务分配失败")
            return False
    except Exception as e:
        print(f"❌ 任务分配失败: {e}")
        return False
    
    print("\n" + "="*60)
    print("🎉 所有基础功能测试成功！")
    print("="*60)
    return True

if __name__ == "__main__":
    success = test_agent_collaboration_system()
    sys.exit(0 if success else 1)
