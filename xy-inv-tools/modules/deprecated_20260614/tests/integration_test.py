#!/usr/bin/env python3
"""
🔄 系统集成测试 - 完整的多Agent协作系统功能测试
"""

import sys
import os
import time
import subprocess
import re

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def run_test(test_name, command):
    """运行单个测试"""
    print(f"🧪 正在运行: {test_name}")
    print("-" * 30)
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
        )
        
        # 显示输出
        if result.stdout:
            print(result.stdout.strip())
        
        if result.stderr:
            print(f"❌ 错误: {result.stderr.strip()}")
        
        if result.returncode == 0:
            print("✅ 测试通过")
        else:
            print("❌ 测试失败")
            
        print()
        return result.returncode == 0
        
    except Exception as e:
        print(f"❌ 执行失败: {e}")
        print()
        return False

def test_system_status():
    """测试系统状态检查功能"""
    print("📊 系统状态检查测试")
    command = "python3 scripts/operations/agent_collaboration_system.py --status"
    
    return run_test("系统状态检查", command)

def test_system_test():
    """测试系统测试功能"""
    print("🧪 系统测试功能测试")
    command = "python3 scripts/operations/agent_collaboration_system.py --test"
    
    return run_test("系统测试", command)

def test_simulation():
    """测试协作模拟功能"""
    print("🔄 协作模拟功能测试")
    command = "python3 scripts/operations/agent_collaboration_system.py --simulate"
    
    return run_test("协作模拟", command)

def test_task_allocation():
    """测试任务分配功能"""
    print("🚀 任务分配功能测试")
    
    # 测试策略验证任务
    print("🧪 策略验证任务")
    command1 = "python3 scripts/operations/agent_collaboration_system.py --run-task strategy_validation"
    
    result1 = run_test("策略验证任务", command1)
    
    # 测试代码优化任务
    print("🧪 代码优化任务")
    command2 = "python3 scripts/operations/agent_collaboration_system.py --run-task code_optimization"
    
    result2 = run_test("代码优化任务", command2)
    
    return result1 and result2

def test_database_operations():
    """测试数据库操作功能"""
    print("💾 数据库操作功能测试")
    command = "python3 tests/test_agent_collaboration.py"
    
    return run_test("数据库操作", command)

def main():
    """主测试函数"""
    print("="*50)
    print("🔄 多Agent协作系统集成测试")
    print("="*50)
    print(f"测试时间: {time.ctime()}")
    print()
    
    # 运行所有测试
    tests = [
        ("系统状态检查", test_system_status),
        ("系统测试", test_system_test), 
        ("协作模拟", test_simulation),
        ("任务分配", test_task_allocation),
        ("数据库操作", test_database_operations)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            start_time = time.time()
            success = test_func()
            duration = time.time() - start_time
            
            results.append((test_name, success, duration))
            
        except Exception as e:
            print(f"❌ {test_name} - 执行错误: {e}")
            results.append((test_name, False, 0))
            print()
    
    # 测试报告
    print("="*50)
    print("📊 测试报告")
    print("="*50)
    
    pass_count = 0
    fail_count = 0
    total_duration = 0
    
    for test_name, success, duration in results:
        status = "✅ 成功" if success else "❌ 失败"
        duration_str = f"{duration:.2f}秒"
        
        print(f"{status} | {test_name:<15} | 用时: {duration_str}")
        
        if success:
            pass_count += 1
        else:
            fail_count += 1
            
        total_duration += duration
        
    print()
    print(f"🔢 测试统计: {pass_count} 个成功, {fail_count} 个失败")
    print(f"⏱️  总时长: {total_duration:.2f}秒")
    
    if fail_count == 0:
        print("\n🎉 所有测试成功通过！")
        return 0
    else:
        print(f"\n⚠️  {fail_count} 个测试失败，请检查")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
