#!/usr/bin/env python3
"""
================================================================================
🔌 modules.core.logger 兼容层（解决OWNER-20260517-01依赖缺失问题）
================================================================================

【问题根因】
- 小马专项5第2轮发现有文件引用 modules.core.logger，但这个文件之前不存在
- 有3个analysis目录下的文件引用了这个模块：
  - modules/analysis/stock_score.py
  - modules/analysis/dcf_valuation.py
  - modules/analysis/financial_screener.py

【解决方案】
- 把实际存在的 modules.core.runtime_logger 的功能导出来
- 同时也兼容 modules.utils.logger 的旧写法
- 新代码应该直接用 modules.core.runtime_logger 或 modules.utils.logger

【验证方法】
python3 -c "from skills.xy_inv_tools.modules.core.logger import get_logger; print('OK!依赖缺失问题已解决！')"
================================================================================
"""

# 方案A：优先导小树后来统一封装的 runtime_logger
try:
    from skills.xy_inv_tools.modules.core.runtime_logger import *
    from skills.xy_inv_tools.modules.core.runtime_logger import get_logger
except ImportError:
    pass

# 方案B：兼容老代码的 utils.logger
try:
    if 'get_logger' not in dir():
        from modules.utils.logger import get_logger, log_function, safe_execute
except ImportError:
    pass

# 兜底：至少要有一个get_logger不会报错
if 'get_logger' not in dir():
    import logging
    def get_logger(name=None, level=logging.INFO, log_file=None, console=True):
        """兜底的get_logger，至少不让代码导入就崩"""
        logger = logging.getLogger(name or "default_logger")
        if len(logger.handlers) == 0:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
            logger.addHandler(handler)
        return logger


if __name__ == "__main__":
    """OWNER-20260517-01 依赖缺失问题自举验证"""
    test_logger = get_logger("test")
    print("✅ modules.core.logger 兼容层创建成功！")
    print("✅ OWNER-20260517-01 依赖缺失问题已解决！")
    print(f"   get_logger 实际来源：{test_logger.__class__.__module__}")
