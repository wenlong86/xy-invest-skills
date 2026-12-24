#!/usr/bin/env python3
"""
向阳投资大脑 — 每周周报
使用新版统一风格报告引擎
加强版：异常捕捉 + 详细日志记录
"""

import sys
import os
import logging
from datetime import datetime

# 临时设置路径以便导入路径配置模块（skills/xy-inv-report/scripts → skills/ → 项目根）
SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROJECT_ROOT = os.path.dirname(SKILL_DIR)  # skills/ → 项目根
for p in [PROJECT_ROOT, SKILL_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)
# 统一路径配置
# 统一路径配置
from path_config import configure_path, PROJECT_ROOT, LOGS_PATH, REPORTS_PATH
configure_path()

# khquant-skill 借鉴：命令回显原则 + A股配色 + 指标说明
from khquant_like_utils import echo_script_start, A股配色, 指标说明
echo_script_start()

# 设置工作目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = PROJECT_ROOT

# 设置日志（分角色目录：logs/openclaw, logs/hermes...）
LOG_DIR = LOGS_PATH
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "weekly_report.log")

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 【润物细无声】启动时自动打印当前角色+规范，潜移默化自然记住
from path_config import print_path_spec_summary
print_path_spec_summary()

def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("开始生成每周周报")
    logger.info("=" * 60)
    
    try:
        # 参数解析
        import argparse
        parser = argparse.ArgumentParser(description='向阳投资大脑 - 每周周报')
        parser.add_argument("--brief", action="store_true", help="精简版（已兼容）")
        parser.add_argument("--save", action="store_true", help="保存报告到文件")
        args = parser.parse_args()
        
        logger.info(f"参数: brief={args.brief}, save={args.save}")
        
        # 检查工作目录
        if not os.path.exists(SKILL_DIR):
            logger.error(f"工作目录不存在: {SKILL_DIR}")
            return 1
        
        logger.info(f"工作目录: {SKILL_DIR}")
        
        # 导入报告引擎
        try:
            from skills.xy_inv_report.modules.report.report_engine import format_report
            logger.info("成功导入报告引擎模块")
        except ImportError as e:
            logger.error(f"导入报告引擎模块失败: {e}")
            logger.error("请检查modules/report/report_engine.py是否存在")
            return 1
        
        # 生成报告
        logger.info("开始调用format_report生成报告...")
        start_time = datetime.now()
        
        try:
            report = format_report("weekly")
            elapsed_time = (datetime.now() - start_time).total_seconds()
            logger.info(f"报告生成成功，耗时: {elapsed_time:.2f}秒")
        except Exception as e:
            elapsed_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"报告生成失败，耗时: {elapsed_time:.2f}秒")
            logger.error(f"错误类型: {type(e).__name__}")
            logger.error(f"错误信息: {e}")
            
            # 尝试输出更详细的错误信息
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            
            return 1
        
        # 检查报告内容（ISSUE-112 修复：补全"全市场休市"占位符检测，避免周末推送污染）
        if not report or not report.strip() or ("非交易日" in report) or ("全市场休市" in report):
            logger.error(f"报告内容为空或为非交易日/全市场休市占位符（{len(report)}字符）")
            logger.info("周末/节假日不推送占位符报告 → return 1")
            return 1
        
        report_length = len(report)
        report_lines = report.count('\n') + 1
        logger.info(f"报告内容: {report_length} 字符, {report_lines} 行")
        
        # 输出报告
        print(report)
        
        # 保存报告（如果指定）
        if args.save:
            try:
                out_dir = REPORTS_PATH
                os.makedirs(out_dir, exist_ok=True)
                path = os.path.join(out_dir, f"weekly_{datetime.now().strftime('%Y%m%d')}.txt")
                
                with open(path, "w", encoding="utf-8") as f:
                    f.write(report)
                
                file_size = os.path.getsize(path)
                logger.info(f"报告已保存到 {path}，文件大小: {file_size} 字节")
                print(f"\n已保存到 {path}")
            except PermissionError as e:
                logger.error(f"保存报告失败（权限不足）: {e}")
            except Exception as e:
                logger.error(f"保存报告失败: {e}")
        
        logger.info("=" * 60)
        logger.info("每周周报生成完成")
        logger.info("=" * 60)
        
        return 0
    
    except KeyboardInterrupt:
        logger.warning("用户中断操作")
        return 130
    except Exception as e:
        logger.error(f"未预期的错误: {type(e).__name__}: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        return 1

if __name__ == "__main__":
    sys.exit(main())
