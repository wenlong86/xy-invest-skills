#!/usr/bin/env python3
"""
向阳投资大脑 — 影子账户独立报告

功能：
1. 生成影子账户独立报告
2. 保存到推送队列
3. 由推送守护进程自动推送到各渠道

定时任务：每天 17:35 运行（影子账户更新后5分钟）
加强版：异常捕捉 + 详细日志记录
"""

import os
import sys
import logging
from datetime import datetime

# 添加模块路径
# 1) xy-inv-tools/scripts/ -> xy-inv-tools/  (本地 modules.* 导入)
XY_INV_TOOLS_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, XY_INV_TOOLS_ROOT)
# 2) xy-inv-tools/ -> xy-inv-tools/modules  (from modules.account.portfolio_config_reader)
sys.path.insert(0, os.path.join(XY_INV_TOOLS_ROOT, 'modules'))
# 3) workspace/skills  根目录  (skills.xy_inv_tools.* 跨技能导入)
sys.path.insert(0, os.path.dirname(XY_INV_TOOLS_ROOT))

# 设置日志（子技能规范路径）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
LOG_DIR = os.path.join(SKILL_DIR, "logs", "openclaw")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "shadow_account_report.log")

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from modules.account.shadow_account_reporter import ShadowAccountReporter


def generate_shadow_account_report():
    """
    生成影子账户独立报告
    
    Returns:
        报告文本
    """
    logger.info("=" * 60)
    logger.info("开始生成影子账户独立报告")
    logger.info("=" * 60)
    
    start_time = datetime.now()
    
    print("=" * 60)
    print("🎭 影子账户独立报告生成")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    
    try:
        # 创建影子账户报告生成器
        logger.info("创建影子账户报告生成器...")
        try:
            reporter = ShadowAccountReporter()
            logger.info("影子账户报告生成器创建成功")
        except Exception as e:
            logger.error(f"创建影子账户报告生成器失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            return None
        
        # 生成报告
        logger.info("开始生成报告...")
        try:
            report = reporter.generate_report()
            logger.info("报告生成成功")
        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            return None
        
        # 添加标题
        title = "🎭 向阳影子账户日报"
        full_report = f"{title}\n\n{report}"
        
        elapsed_time = (datetime.now() - start_time).total_seconds()
        report_length = len(full_report)
        
        logger.info(f"报告长度: {report_length} 字符")
        logger.info(f"报告生成耗时: {elapsed_time:.2f}秒")
        
        print(f"\n✅ 报告生成成功")
        print(f"📊 报告长度: {report_length} 字符")
        
        return full_report
    
    except Exception as e:
        elapsed_time = (datetime.now() - start_time).total_seconds()
        logger.error(f"生成影子账户报告失败，总耗时: {elapsed_time:.2f}秒")
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        print(f"❌ 生成影子账户报告失败: {e}")
        return None


def save_to_push_queue(report: str):
    """
    保存报告到推送队列
    
    Args:
        report: 报告文本
    """
    if not report:
        logger.warning("报告为空，跳过保存")
        print("❌ 报告为空，跳过保存")
        return False
    
    logger.info("保存报告到推送队列...")
    
    try:
        # 推送队列目录
        # 修改原因：ISSUE-032 v2推送规范——子技能内禁止独立push_queue，改为data/openclaw/_push/queue
        # 问题现象：skills/xy-inv-tools/push_queue/路径不符合PROJ-007规范，且workspace已无此目录
        # 解决方案：迁移到data/openclaw/_push/queue/
        # 修改时间：2026-06-20
        # 修改人：[xl]小龙
        queue_dir = os.path.join(SKILL_DIR, 'data/openclaw/_push/queue')
        os.makedirs(queue_dir, exist_ok=True)
        
        # 报告文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        filename = f"shadow_account_{timestamp}.txt"
        filepath = os.path.join(queue_dir, filename)
        
        # 保存报告
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        file_size = os.path.getsize(filepath)
        
        logger.info(f"报告已保存到推送队列: {filename}")
        logger.info(f"文件大小: {file_size} 字节")
        
        print(f"✅ 报告已加入推送队列: {filename}")
        
        return True
    
    except Exception as e:
        logger.error(f"保存报告失败: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        print(f"❌ 保存报告失败: {e}")
        return False


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("影子账户独立报告脚本启动")
    logger.info("=" * 60)
    
    start_time = datetime.now()
    
    try:
        # 生成报告
        report = generate_shadow_account_report()
        
        # 保存到推送队列
        if report:
            save_to_push_queue(report)
        
        elapsed_time = (datetime.now() - start_time).total_seconds()
        
        logger.info("=" * 60)
        logger.info(f"影子账户独立报告任务完成，总耗时: {elapsed_time:.2f}秒")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print(f"✅ 影子账户独立报告任务完成 (耗时: {elapsed_time:.2f}秒)")
        print("=" * 60)
        
        return 0
    
    except Exception as e:
        elapsed_time = (datetime.now() - start_time).total_seconds()
        logger.error(f"影子账户独立报告脚本失败，总耗时: {elapsed_time:.2f}秒")
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        return 1


if __name__ == '__main__':
    exit(main())
