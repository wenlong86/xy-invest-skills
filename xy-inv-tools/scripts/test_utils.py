#!/usr/bin/env python3
"""
向阳投资大脑 — 工具模块测试
"""

import sys
import os
from pathlib import Path

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "modules"))

def test_logger():
    """测试日志工具"""
    from utils.logger import get_logger, log_function, LogContext
    
    print("\n📋 测试日志工具...")
    
    # 创建日志记录器
    log = get_logger("test")
    
    # 测试基本日志
    log("基本日志测试")
    log("警告日志", level="WARN")
    log("错误日志", level="ERROR")
    
    # 测试函数装饰器
    @log_function(log)
    def add(a, b):
        return a + b
    
    result = add(1, 2)
    assert result == 3, "函数装饰器测试失败"
    
    # 测试上下文管理器
    with LogContext(log, "测试操作"):
        pass
    
    print("✅ 日志工具测试通过")

def test_error_handler():
    """测试异常处理工具"""
    from utils.error_handler import (
        DataFetchError,
        StrategyError,
        catch_errors,
        safe_call,
        retry
    )
    
    print("\n📋 测试异常处理工具...")
    
    # 测试自定义异常
    try:
        raise DataFetchError("测试数据抓取错误")
    except InvestmentBrainError as e:
        assert isinstance(e, DataFetchError)
        print(f"✅ 自定义异常测试通过: {e}")
    
    # 测试安全调用
    result = safe_call(lambda: 1/0, default="默认值")
    assert result == "默认值", "安全调用测试失败"
    print("✅ 安全调用测试通过")
    
    # 测试重试装饰器
    call_count = [0]
    
    @retry(max_attempts=3, delay=0.1, exceptions=(ValueError,))
    def flaky_func():
        call_count[0] += 1
        if call_count[0] < 3:
            raise ValueError("失败")
        return "成功"
    
    result = flaky_func()
    assert result == "成功", "重试装饰器测试失败"
    assert call_count[0] == 3, "重试次数不对"
    print("✅ 重试装饰器测试通过")

def test_backup_manager():
    """测试备份管理器"""
    import subprocess
    
    print("\n📋 测试备份管理器...")
    
    # 测试备份脚本是否存在
    backup_script = PROJECT_ROOT / "scripts" / "backup_manager.py"
    assert backup_script.exists(), "备份管理脚本不存在"
    
    # 测试备份目录是否存在
    backup_dir = PROJECT_ROOT / "backup"
    assert backup_dir.exists(), "备份目录不存在"
    
    print("✅ 备份管理器测试通过")

def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("向阳投资大脑 — 工具模块测试")
    print("="*60)
    
    try:
        test_logger()
        test_error_handler()
        test_backup_manager()
        
        print("\n" + "="*60)
        print("✅ 所有测试通过！")
        print("="*60)
        return 0
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(run_all_tests())
