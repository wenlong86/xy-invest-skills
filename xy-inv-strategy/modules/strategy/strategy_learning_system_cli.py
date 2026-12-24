#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略学习系统命令行接口
提供简单的命令行接口，以便定时任务直接调用
"""

import argparse
import logging
import sys
from pathlib import Path

# 添加项目根目录到Python路径
import os
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/strategy_learning_system_cli.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('strategy_learning_system_cli')


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description='策略持续学习系统命令行接口',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例用法:
  python3 strategy_learning_system_cli.py run --cycle daily
  python3 strategy_learning_system_cli.py report
  python3 strategy_learning_system_cli.py maintain
  
可用命令:
  run     - 运行策略学习系统
  report  - 生成学习报告
  maintain - 维护技能架构
        '''
    )
    
    subparsers = parser.add_subparsers(title='命令', dest='command')
    
    # 运行命令
    run_parser = subparsers.add_parser('run', help='运行策略学习系统')
    run_parser.add_argument('--cycle', 
                         choices=['daily', 'weekly', 'monthly'],
                         default='daily',
                         help='学习周期 (默认: daily)')
    
    # 报告命令
    report_parser = subparsers.add_parser('report', help='生成学习报告')
    report_parser.add_argument('--format', 
                           choices=['json', 'csv', 'markdown'],
                           default='json',
                           help='报告格式 (默认: json)')
    report_parser.add_argument('--output', 
                            default='data/hermes/strategy_learning_report.json',
                            help='报告输出路径 (默认: data/hermes/strategy_learning_report.json)')
    
    # 维护命令
    maintain_parser = subparsers.add_parser('maintain', help='维护技能架构')
    maintain_parser.add_argument('--force', 
                              action='store_true',
                              help='强制运行维护操作')
    
    args = parser.parse_args()
    
    # 导入策略学习系统
    try:
        from skills.xy_inv_strategy.modules.strategy.strategy_learning_system import StrategyLearningSystem
        from skills.xy_inv_market_data.modules.data.market_analyzer import MarketAnalyzer
        from skills.xy_inv_strategy.modules.strategy.strategy_validator import StrategyValidator
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        logger.error("请确保在项目根目录运行此脚本")
        sys.exit(1)
    
    try:
        if args.command == 'run':
            logger.info(f"开始运行策略学习系统 ({args.cycle}周期)")
            
            # 初始化策略学习系统
            learning_system = StrategyLearningSystem()
            
            # 运行学习周期
            result = learning_system.run_learning_cycle()
            
            if result.get('status') == 'success':
                logger.info("策略学习系统运行成功")
                print("✅ 策略学习系统运行成功")
                return 0
            else:
                logger.error(f"策略学习系统运行失败: {result.get('error', '未知错误')}")
                print("❌ 策略学习系统运行失败")
                return 1
                
        elif args.command == 'report':
            logger.info(f"开始生成学习报告 (格式: {args.format})")
            
            # 初始化策略学习系统
            learning_system = StrategyLearningSystem()
            
            # 这里可以添加生成报告的具体逻辑
            logger.info("学习报告功能正在开发中")
            print("📊 学习报告功能正在开发中")
            return 0
            
        elif args.command == 'maintain':
            logger.info(f"开始维护技能架构 (强制模式: {args.force})")
            
            # 初始化策略学习系统
            learning_system = StrategyLearningSystem()
            
            # 运行架构维护
            result = learning_system.maintain_skill_architecture()
            
            if result.get('status') == 'success':
                logger.info("技能架构维护成功")
                print("✅ 技能架构维护成功")
                return 0
            else:
                logger.error(f"技能架构维护失败: {result.get('error', '未知错误')}")
                print("❌ 技能架构维护失败")
                return 1
                
        else:
            parser.print_help()
            return 0
            
    except Exception as e:
        logger.error(f"执行命令时出错: {e}")
        logger.exception("详细错误信息")
        print(f"❌ 执行命令时出错: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
