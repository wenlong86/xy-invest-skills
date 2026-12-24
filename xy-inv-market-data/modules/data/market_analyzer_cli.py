#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
市场数据分析器命令行接口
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
        logging.FileHandler('logs/market_analyzer_cli.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('market_analyzer_cli')


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description='市场数据分析器命令行接口',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例用法:
  python3 market_analyzer_cli.py analyze --timeframe 1d
  python3 market_analyzer_cli.py quality-check
  python3 market_analyzer_cli.py report
  
可用命令:
  analyze        - 分析市场数据
  quality-check  - 数据质量检查
  report         - 生成分析报告
        '''
    )
    
    subparsers = parser.add_subparsers(title='命令', dest='command')
    
    # 分析命令
    analyze_parser = subparsers.add_parser('analyze', help='分析市场数据')
    analyze_parser.add_argument('--timeframe', 
                             choices=['1d', '1h', '15m', '5m'],
                             default='1d',
                             help='时间框架 (默认: 1d)')
    analyze_parser.add_argument('--symbols', 
                             nargs='+',
                             help='指定分析的标的（多个用空格分隔）')
    analyze_parser.add_argument('--output', 
                             help='分析报告输出路径')
    
    # 质量检查命令
    quality_parser = subparsers.add_parser('quality-check', help='数据质量检查')
    quality_parser.add_argument('--quick', 
                             action='store_true',
                             help='快速检查模式')
    quality_parser.add_argument('--detailed', 
                             action='store_true',
                             help='详细检查模式')
    
    # 报告命令
    report_parser = subparsers.add_parser('report', help='生成分析报告')
    report_parser.add_argument('--format', 
                           choices=['json', 'csv', 'markdown'],
                           default='json',
                           help='报告格式 (默认: json)')
    report_parser.add_argument('--output', 
                            default='data/market_analysis_report.json',
                            help='报告输出路径 (默认: data/market_analysis_report.json)')
    
    args = parser.parse_args()
    
    # 导入市场数据分析器
    try:
        from skills.xy_inv_market_data.modules.data.market_analyzer import MarketAnalyzer
    except ImportError as e:
        logger.error(f"导入模块失败: {e}")
        logger.error("请确保在项目根目录运行此脚本")
        sys.exit(1)
    
    try:
        if args.command == 'analyze':
            logger.info(f"开始分析市场数据 ({args.timeframe}时间框架)")
            
            # 初始化市场数据分析器
            analyzer = MarketAnalyzer()
            
            # 从数据库读取真实市场数据
            import pandas as pd
            from skills.xy_inv_tools.modules.core.db_helper import MarketKlinesDB

            # 默认分析宽基指数（市场整体情况，以数据库实际存在的标的为准）
            default_symbols = [
                '上证指数', '沪深300ETF', '创业板ETF',
                '科创50ETF', '中证500ETF', '中证1000ETF', '上证50ETF'
            ]

            # 用户指定标的 or 默认宽基指数
            symbols_to_analyze = args.symbols if args.symbols else default_symbols

            # 只取日线数据，limit根据timeframe定
            timeframe_map = {'1d': 100, '1h': 80, '15m': 60, '5m': 50}
            limit = timeframe_map.get(args.timeframe, 100)

            all_results = {}
            no_data_symbols = []

            for symbol in symbols_to_analyze:
                klines = MarketKlinesDB.get_klines(symbol, limit=limit)
                if not klines:
                    no_data_symbols.append(symbol)
                    continue
                # List[Dict] → DataFrame
                df = pd.DataFrame(klines)
                all_results[symbol] = df
            
            if not all_results:
                print("❌ 暂无数据：所有指定标的均无行情数据")
                return 1
            
            # 汇总输出（每个标的只分析一次）
            if no_data_symbols:
                print(f"⚠️ 暂无数据 ({len(no_data_symbols)}只): {', '.join(no_data_symbols)}")

            print(f"\n=== 📊 市场数据分析 ({args.timeframe}) ===")
            for symbol, df in all_results.items():
                result = analyzer.analyze_market_data(df, args.timeframe)
                if result.get('status') == 'success':
                    ar = result['result']
                    qa = ar.get('quality_assessment', {})
                    trend = ar.get('trend_analysis', {})
                    pattern = ar.get('pattern_analysis', {})
                    anomaly = ar.get('anomaly_detection', {})
                    print(f"\n【{symbol}】")
                    print(f"  数据质量: {qa.get('quality_grade', 'N/A')} | 数据点: {ar.get('data_points', 0)}")
                    print(f"  趋势: {trend.get('trend_direction', 'N/A')} (强度 {trend.get('trend_strength', 0):.3f})")
                    print(f"  模式: {pattern.get('count', 0)}个 | 异常: {anomaly.get('count', 0)}个")
                    logger.info(f"{symbol} 分析完成")
                else:
                    print(f"\n【{symbol}】❌ 分析失败: {result.get('error', '未知错误')}")

            print("\n✅ 市场数据分析完成")
            return 0
                
        elif args.command == 'quality-check':
            logger.info("开始数据质量检查")
            
            # 初始化市场数据分析器
            analyzer = MarketAnalyzer()
            
            # 这里可以添加具体的数据质量检查逻辑
            logger.info("数据质量检查功能正在开发中")
            print("📊 数据质量检查功能正在开发中")
            
            return 0
            
        elif args.command == 'report':
            logger.info(f"开始生成市场分析报告 (格式: {args.format})")
            
            # 初始化市场数据分析器
            analyzer = MarketAnalyzer()
            
            # 这里可以添加生成报告的具体逻辑
            logger.info("市场分析报告功能正在开发中")
            print("📊 市场分析报告功能正在开发中")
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
