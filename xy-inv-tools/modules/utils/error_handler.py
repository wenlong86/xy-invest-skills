#!/usr/bin/env python3
"""
向阳投资大脑 — 异常处理工具
统一的异常处理和错误报告
"""

import os
import sys
import json
import traceback
from datetime import datetime
from pathlib import Path
from functools import wraps

# 错误报告目录 — 使用项目根目录下的 logs/errors/
SKILL_DIR = Path(__file__).parent.parent.parent
ERROR_DIR = SKILL_DIR / "logs" / "errors"

class InvestmentBrainError(Exception):
    """向阳投资大脑基础异常"""
    pass

class DataFetchError(InvestmentBrainError):
    """数据抓取异常"""
    pass

class StrategyError(InvestmentBrainError):
    """策略执行异常"""
    pass

class RiskError(InvestmentBrainError):
    """风控异常"""
    pass

class PushError(InvestmentBrainError):
    """推送异常"""
    pass

def report_error(error_type, error_msg, details=None):
    """
    报告错误到错误报告文件
    
    Args:
        error_type: 错误类型
        error_msg: 错误消息
        details: 详细信息（字典）
    """
    ERROR_DIR.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    error_file = ERROR_DIR / f"error_{timestamp}.json"
    
    error_report = {
        "timestamp": datetime.now().isoformat(),
        "type": error_type,
        "message": error_msg,
        "details": details or {},
        "traceback": traceback.format_exc()
    }
    
    try:
        with open(error_file, "w", encoding="utf-8") as f:
            json.dump(error_report, f, indent=2, ensure_ascii=False)
    except:
        pass

def catch_errors(func):
    """
    异常捕捉装饰器
    捕获所有异常并记录
    
    Usage:
        @catch_errors
        def my_function():
            ...
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except InvestmentBrainError as e:
            # 业务异常
            error_type = type(e).__name__
            error_msg = str(e)
            
            print(f"❌ [{error_type}] {error_msg}")
            report_error(error_type, error_msg)
            
            # 重新抛出
            raise
            
        except Exception as e:
            # 未预期的异常
            error_type = "UnexpectedError"
            error_msg = f"未预期的错误: {type(e).__name__}: {str(e)}"
            
            print(f"❌ [{error_type}] {error_msg}")
            print(f"堆栈跟踪:\n{traceback.format_exc()}")
            
            report_error(error_type, error_msg, {
                "function": func.__name__,
                "exception_type": type(e).__name__
            })
            
            # 重新抛出
            raise
    
    return wrapper

def safe_call(func, *args, default=None, **kwargs):
    """
    安全调用函数
    捕获异常并返回默认值
    
    Args:
        func: 要调用的函数
        *args: 位置参数
        default: 异常时的默认返回值
        **kwargs: 关键字参数
    
    Returns:
        函数返回值或默认值
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        print(f"⚠️ 安全调用失败: {type(e).__name__}: {str(e)}")
        report_error("SafeCallError", str(e), {
            "function": func.__name__,
            "default_return": str(default)
        })
        return default

def retry(max_attempts=3, delay=1, exceptions=(Exception,)):
    """
    重试装饰器
    
    Args:
        max_attempts: 最大尝试次数
        delay: 重试延迟（秒）
        exceptions: 要捕获的异常类型
    
    Usage:
        @retry(max_attempts=3, delay=2)
        def fetch_data():
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            import time
            
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt < max_attempts - 1:
                        print(f"⚠️ {func.__name__} 失败 (尝试 {attempt + 1}/{max_attempts}): {str(e)}")
                        print(f"   {delay}秒后重试...")
                        time.sleep(delay)
                    else:
                        print(f"❌ {func.__name__} 失败，已达最大重试次数")
                        report_error("RetryFailed", str(e), {
                            "function": func.__name__,
                            "attempts": max_attempts
                        })
            
            raise last_exception
        
        return wrapper
    return decorator

# 示例用法
if __name__ == "__main__":
    # 测试错误报告
    try:
        raise DataFetchError("测试错误")
    except Exception as e:
        report_error("TestError", str(e), {"test": True})
    
    # 测试异常捕捉装饰器
    @catch_errors
    def risky_function():
        return 1 / 0
    
    try:
        risky_function()
    except:
        print("异常已被捕获")
    
    # 测试安全调用
    result = safe_call(lambda: 1/0, default="安全默认值")
    print(f"安全调用结果: {result}")
    
    # 测试重试装饰器
    @retry(max_attempts=3, delay=0.1)
    def flaky_function():
        import random
        if random.random() < 0.7:
            raise ValueError("随机失败")
        return "成功"
    
    try:
        result = flaky_function()
        print(f"重试结果: {result}")
    except Exception as e:
        print(f"重试最终失败: {e}")
    
    print("\n✅ 异常处理工具测试完成")
