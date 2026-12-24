"""
向阳投资大脑 — 日志工具
统一的日志记录和异常捕捉装饰器
"""

import os
import sys
import functools
import traceback
from datetime import datetime
from pathlib import Path

# 日志目录 — 使用项目根目录下的 logs/
SKILL_DIR = Path(__file__).parent.parent.parent
LOG_DIR = SKILL_DIR / "logs"

def get_logger(script_name):
    """
    获取日志记录器
    
    Args:
        script_name: 脚本名称（如 'data_fetcher'）
    
    Returns:
        logger函数
    """
    log_file = LOG_DIR / f"{script_name}.log"
    
    def log(msg, level="INFO"):
        """记录日志"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] [{level}] {msg}"
        print(log_msg, flush=True)
        
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(log_msg + "\n")
        except:
            pass
    
    return log

def log_function(log):
    """
    函数日志装饰器
    自动记录函数调用、参数、返回值、异常
    
    Args:
        log: 日志记录器
    
    Usage:
        @log_function(log)
        def my_function(arg1, arg2):
            ...
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            func_name = func.__name__
            
            # 记录函数调用
            args_str = ", ".join([repr(a) for a in args])
            kwargs_str = ", ".join([f"{k}={repr(v)}" for k, v in kwargs.items()])
            params = ", ".join(filter(None, [args_str, kwargs_str]))
            
            log(f"调用 {func_name}({params})")
            
            try:
                # 执行函数
                result = func(*args, **kwargs)
                
                # 记录返回值
                if result is not None:
                    log(f"{func_name} 返回: {repr(result)[:100]}")
                
                return result
                
            except Exception as e:
                # 记录异常
                error_msg = f"❌ {func_name} 异常: {type(e).__name__}: {str(e)}"
                log(error_msg, level="ERROR")
                
                # 记录堆栈跟踪
                tb = traceback.format_exc()
                log(f"堆栈跟踪:\n{tb}", level="ERROR")
                
                # 重新抛出异常
                raise
        
        return wrapper
    return decorator

def safe_execute(log, default_return=None):
    """
    安全执行装饰器
    捕获异常并返回默认值
    
    Args:
        log: 日志记录器
        default_return: 异常时的默认返回值
    
    Usage:
        @safe_execute(log, default_return=[])
        def get_data():
            ...
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                func_name = func.__name__
                error_msg = f"❌ {func_name} 异常: {type(e).__name__}: {str(e)}"
                log(error_msg, level="ERROR")
                return default_return
        
        return wrapper
    return decorator

class LogContext:
    """
    日志上下文管理器
    用于代码块级别的日志记录
    
    Usage:
        with LogContext(log, "数据处理"):
            # 执行代码
            ...
    """
    def __init__(self, log, operation_name):
        self.log = log
        self.operation_name = operation_name
    
    def __enter__(self):
        self.log(f"开始 {self.operation_name}")
        self.start_time = datetime.now()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            self.log(f"✅ 完成 {self.operation_name} (耗时: {elapsed:.2f}秒)")
        else:
            self.log(f"❌ 失败 {self.operation_name}: {exc_val}", level="ERROR")
        
        return False  # 不抑制异常

# 示例用法
if __name__ == "__main__":
    # 创建日志记录器
    log = get_logger("test_logger")
    
    # 测试日志
    log("这是一条测试日志")
    log("这是一条警告日志", level="WARN")
    log("这是一条错误日志", level="ERROR")
    
    # 测试函数装饰器
    @log_function(log)
    def test_function(x, y):
        """测试函数"""
        return x + y
    
    result = test_function(1, 2)
    print(f"结果: {result}")
    
    # 测试安全执行装饰器
    @safe_execute(log, default_return=0)
    def risky_function():
        """可能出错的函数"""
        return 1 / 0
    
    result = risky_function()
    print(f"安全结果: {result}")
    
    # 测试上下文管理器
    with LogContext(log, "测试操作"):
        import time
        time.sleep(0.1)
    
    print("\n✅ 日志工具测试完成")
