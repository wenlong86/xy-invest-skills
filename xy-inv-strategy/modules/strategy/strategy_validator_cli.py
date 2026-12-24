#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略验证器命令行接口
提供简单的命令行接口，以便定时任务直接调用
"""

import argparse
import logging
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
import os
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/strategy_validator_cli.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('strategy_validator_cli')


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description='策略验证器命令行接口',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例用法:
  python3 strategy_validator_cli.py validate --strategy all --period 7d
  python3 strategy_validator_cli.py compare --strategies strategy1 strategy2
  python3 strategy_validator_cli.py report
  
可用命令:
  validate  - 验证策略效果
  compare   - 比较策略性能
  report    - 生成验证报告
        '''
    )
    
    subparsers = parser.add_subparsers(title='命令', dest='command')
    
    # 验证命令
    validate_parser = subparsers.add_parser('validate', help='验证策略效果')
    validate_parser.add_argument('--strategy', 
                              default='all',
                              help='策略名称或 all (默认: all)')
    validate_parser.add_argument('--period', 
                              default='7d',
                              help='验证周期 (格式: 7d, 30d, etc. 默认: 7d)')
    validate_parser.add_argument('--output', 
                              default='data/hermes/strategy_validation_report.json',
                              help='报告输出路径 (默认: data/hermes/strategy_validation_report.json)')
    
    # 比较命令
    compare_parser = subparsers.add_parser('compare', help='比较策略性能')
    compare_parser.add_argument('--strategies', 
                             nargs='+',
                             required=True,
                             help='要比较的策略名称列表')
    compare_parser.add_argument('--period', 
                             default='30d',
                             help='比较周期 (格式: 30d, 90d, etc. 默认: 30d)')
    compare_parser.add_argument('--format', 
                             choices=['json', 'csv', 'markdown'],
                             default='json',
                             help='报告格式 (默认: json)')
    compare_parser.add_argument('--output', 
                             default='data/strategy_comparison_report.json',
                             help='报告输出路径 (默认: data/strategy_comparison_report.json)')
    
    # 报告命令
    report_parser = subparsers.add_parser('report', help='生成验证报告')
    report_parser.add_argument('--format', 
                           choices=['json', 'csv', 'markdown'],
                           default='json',
                           help='报告格式 (默认: json)')
    report_parser.add_argument('--output', 
                            default='data/strategy_validation_summary.json',
                            help='报告输出路径 (默认: data/strategy_validation_summary.json)')
    
    args = parser.parse_args()
    
    # 导入策略验证器
    try:
        from skills.xy_inv_strategy.modules.strategy.strategy_validator import StrategyValidator
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        logger.error("请确保在项目根目录运行此脚本")
        sys.exit(1)
    
    try:
        if args.command == 'validate':
            logger.info(f"开始验证策略: {args.strategy} (周期: {args.period})")
            
            # 初始化策略验证器
            validator = StrategyValidator()
            
            # 解析验证周期（不限制日期范围，使用所有可用数据）
            # period_days = int(args.period.strip('d'))
            # end_date = datetime.now()
            # start_date = end_date - timedelta(days=period_days)
            
            # 执行验证（不限制日期范围）
            result = validator.validate_strategy(args.strategy, None, None)
            
            if result.get('status') == 'success':
                logger.info("策略验证成功")
                print("✅ 策略验证成功")
                
                validation_data = result['result']
                metrics = validation_data['performance_metrics']
                evaluation = validation_data['effectiveness_evaluation']
                
                print(f"\n策略表现:")
                print(f"胜率: {metrics['win_rate']:.1%}")
                print(f"平均收益: {metrics['average_return']:.2%}")
                print(f"最大回撤: {metrics['maximum_drawdown']:.1%}")
                print(f"风险收益比: {metrics['risk_reward_ratio']:.1f}")
                print(f"综合评分: {evaluation['overall_rating']:.0f}/100")
                
                # 打印优势和劣势
                if evaluation['strengths']:
                    print(f"\n优势:")
                    for strength in evaluation['strengths']:
                        print(f"  - {strength}")
                        
                if evaluation['weaknesses']:
                    print(f"\n劣势:")
                    for weakness in evaluation['weaknesses']:
                        print(f"  - {weakness}")
                        
                # 保存验证报告
                validator.save_validation_report(validation_data)
                return 0
            else:
                logger.error(f"策略验证失败: {result.get('error', '未知错误')}")
                print("❌ 策略验证失败")
                return 1
                
        elif args.command == 'compare':
            logger.info(f"开始比较策略: {', '.join(args.strategies)}")
            
            # 初始化策略验证器
            validator = StrategyValidator()
            
            # 解析比较周期
            period_days = int(args.period.strip('d'))
            end_date = datetime.now()
            start_date = end_date - timedelta(days=period_days)
            
            # 执行策略比较
            comparison_result = validator.generate_performance_comparison(args.strategies)
            
            if comparison_result.get('strategies'):
                logger.info("策略比较成功")
                print("✅ 策略比较成功")
                
                print("\n策略性能对比:")
                print("-" * 60)
                print(f"{'策略名称':<15} {'最新胜率':<10} {'最高胜率':<10} {'最小回撤':<10} {'验证次数':<10}")
                print("-" * 60)
                
                for strategy_name, stats in comparison_result['strategies'].items():
                    print(f"{strategy_name:<15} {stats['latest_win_rate']:.1%}     {stats['max_win_rate']:.1%}     {stats['min_drawdown']:.1%}     {stats['validation_count']:<10}")
                
                return 0
            else:
                logger.error("策略比较失败，无有效数据")
                print("❌ 策略比较失败，无有效数据")
                return 1
                
        elif args.command == 'report':
            logger.info(f"开始生成策略验证报告 (格式: {args.format})")
            
            # 初始化策略验证器
            validator = StrategyValidator()
            
            # 这里可以添加具体的报告生成逻辑
            logger.info("验证报告功能正在开发中")
            print("📊 验证报告功能正在开发中")
            
            return 0
            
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
