#!/usr/bin/env python3
"""
向阳投资大脑 — 影子账户定期更新脚本

功能：
1. 每日收盘后自动更新影子账户
2. 处理当日的系统信号
3. 更新持仓价格
4. 生成对比报告
加强版：异常捕捉 + 详细日志记录
"""

import os
import sys
import logging
from datetime import datetime

# 添加模块路径
# 1) skills/xy-inv-tools/ — 供 `from modules.xxx import ...` 使用
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 2) 项目根目录 — 供 `from modules.xxx import ...` 解析 `skills` 顶层包
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# 设置日志（子技能规范路径）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
LOG_DIR = os.path.join(SKILL_DIR, "logs", "openclaw")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "update_shadow_account.log")

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from modules.shadow_account_manager_v2 import ShadowAccountManagerV2
from modules.core.db_helper import MarketKlinesDB

# 可选依赖：报告中按标的循环内的分析函数，如果本地不存在会按标的跳过
try:
    from modules.report_engine import load_etf_data, analyze_individual_stock, generate_strategy_signals
    _REPORT_ENGINE_AVAILABLE = True
except Exception as _e:
    logger.warning(f"report_engine 模块不可用，将跳过单标的评分分析：{_e}")
    _REPORT_ENGINE_AVAILABLE = False


def update_shadow_account_daily():
    """
    每日更新影子账户
    
    流程：
    1. 获取所有标的的评分
    2. 处理系统信号
    3. 更新持仓价格
    4. 保存更新记录
    """
    logger.info("=" * 60)
    logger.info("开始更新影子账户")
    logger.info("=" * 60)
    
    start_time = datetime.now()
    
    print("=" * 60)
    print("📊 影子账户每日更新")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    
    try:
        # 创建影子账户管理器
        logger.info("创建影子账户管理器...")
        try:
            manager = ShadowAccountManagerV2()
            logger.info("影子账户管理器创建成功")
        except Exception as e:
            logger.error(f"创建影子账户管理器失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            return False
        
        # 获取所有标的
        logger.info("获取所有标的...")
        try:
            symbols = MarketKlinesDB.get_symbols()
            logger.info(f"获取到 {len(symbols)} 只标的")
            print(f"\n📊 获取到 {len(symbols)} 只标的")
        except Exception as e:
            logger.error(f"获取标的失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            manager.close()
            return False
        
        # 准备报告数据
        logger.info("开始处理所有标的...")
        report_analyses = []
        success_count = 0
        failure_count = 0
        
        for symbol in symbols:
            try:
                if not _REPORT_ENGINE_AVAILABLE:
                    # 无报告引擎时，仅保留标的用于价格更新，不生成评分信号
                    logger.debug(f"标的 {symbol}：report_engine 不可用，跳过评分")
                    success_count += 1
                    continue

                # 获取数据
                data = load_etf_data(symbol)

                if not data or len(data) < 5:
                    logger.warning(f"标的 {symbol} 数据不足，跳过")
                    continue

                # 自选股评判
                analysis = analyze_individual_stock(symbol, data)

                # 策略信号
                strategy = generate_strategy_signals(symbol)

                # 综合评分（取平均）
                score1 = analysis.get('score', 50)
                score2 = strategy.get('综合评分', 50)
                avg_score = round((score1 + score2) / 2, 1)

                # 操作建议
                suggestion = analysis.get('suggestion', '观望')

                report_analyses.append({
                    'symbol': symbol,
                    'score': avg_score,
                    'suggestion': suggestion
                })

                success_count += 1

            except Exception as e:
                logger.error(f"处理标的 {symbol} 失败: {e}")
                failure_count += 1
        
        logger.info(f"标的处理完成：成功 {success_count} 只，失败 {failure_count} 只")
        print(f"\n📊 成功处理 {len(report_analyses)} 只标的")
        
        # 处理信号
        if report_analyses:
            logger.info("开始处理系统信号...")
            try:
                manager.process_report_scores(report_analyses)
                logger.info("系统信号处理完成")
            except Exception as e:
                logger.error(f"处理系统信号失败: {e}")
                import traceback
                logger.error("详细堆栈信息:")
                for line in traceback.format_exc().split('\n'):
                    logger.error(line)
        
        # 更新持仓价格
        logger.info("更新持仓价格...")
        try:
            manager.update_prices()
            logger.info("持仓价格更新完成")
        except Exception as e:
            logger.error(f"更新持仓价格失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
        
        # 生成报告
        logger.info("生成影子账户报告...")
        try:
            report = manager.generate_report()
            logger.info("报告生成完成")
        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
            report = "报告生成失败"
        
        # 保存报告
        logger.info("保存报告...")
        try:
            report_dir = os.path.join(SKILL_DIR, 'reports', 'shadow_account')
            os.makedirs(report_dir, exist_ok=True)
            
            report_path = os.path.join(report_dir, f"shadow_account_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")
            
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report)
            
            logger.info(f"报告已保存: {report_path}")
            print(f"\n✅ 影子账户报告已保存: {report_path}")
        except Exception as e:
            logger.error(f"保存报告失败: {e}")
            import traceback
            logger.error("详细堆栈信息:")
            for line in traceback.format_exc().split('\n'):
                logger.error(line)
        
        # 关闭资源
        logger.info("关闭资源...")
        try:
            manager.close()
            logger.info("资源关闭完成")
        except Exception as e:
            logger.warning(f"关闭资源失败: {e}")
        
        elapsed_time = (datetime.now() - start_time).total_seconds()
        
        logger.info("=" * 60)
        logger.info(f"影子账户更新完成，总耗时: {elapsed_time:.2f}秒")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print(f"✅ 影子账户更新完成 (耗时: {elapsed_time:.2f}秒)")
        print("=" * 60)
        
        return True
    
    except Exception as e:
        elapsed_time = (datetime.now() - start_time).total_seconds()
        logger.error(f"影子账户更新失败，总耗时: {elapsed_time:.2f}秒")
        logger.error(f"错误类型: {type(e).__name__}")
        logger.error(f"错误信息: {e}")
        import traceback
        logger.error("详细堆栈信息:")
        for line in traceback.format_exc().split('\n'):
            logger.error(line)
        return False


def main():
    """主函数"""
    success = update_shadow_account_daily()
    return 0 if success else 1


if __name__ == '__main__':
    exit(main())
