#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析自动化系统测试脚本
"""

import sys
import os

# 设置项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

import logging
from datetime import datetime

# 创建日志目录（子技能规范路径）
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
log_dir = os.path.join(SKILL_DIR, 'logs', 'openclaw')
os.makedirs(log_dir, exist_ok=True)

# 获取日志记录器
logger = logging.getLogger('investment_brain')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(log_dir, 'stock_analysis.log')),
        logging.StreamHandler()
    ]
)

from skills.xy_inv_stock_analysis.modules.analysis.stock_analysis import StockAnalyzer

def test_stock_analysis_system():
    """测试股票分析自动化系统"""
    print("=== 股票分析自动化系统测试 ===")
    
    analyzer = StockAnalyzer()
    
    # 测试股票数据
    test_stocks = [
        {
            'stock_name': '腾讯控股',
            'financial_data': {
                'roic': 0.14,
                'roe': 0.20,
                'net_income_growth': 0.15,
                'gross_margin': 0.35,
                'free_cash_flow': 0.12,
                'margin_of_safety': 0.3,
                'net_income': 100000000,
                'depreciation': 20000000,
                'amortization': 5000000,
                'capex': 30000000,
                'working_capital_change': 10000000,
                'ebit': 150000000,
                'invested_capital': 800000000,
                'shareholders_equity': 500000000,
                'total_debt': 300000000,
                'operating_cash_flow': 120000000,
                'current_assets': 400000000,
                'current_liabilities': 200000000,
                'growth_rate': 0.08,
                'discount_rate': 0.10
            }
        },
        {
            'stock_name': '宁德时代',
            'financial_data': {
                'roic': 0.18,
                'roe': 0.25,
                'net_income_growth': 0.20,
                'gross_margin': 0.40,
                'free_cash_flow': 0.15,
                'margin_of_safety': 0.35,
                'net_income': 120000000,
                'depreciation': 25000000,
                'amortization': 8000000,
                'capex': 40000000,
                'working_capital_change': 15000000,
                'ebit': 180000000,
                'invested_capital': 900000000,
                'shareholders_equity': 600000000,
                'total_debt': 350000000,
                'operating_cash_flow': 140000000,
                'current_assets': 500000000,
                'current_liabilities': 250000000,
                'growth_rate': 0.10,
                'discount_rate': 0.10
            }
        },
        {
            'stock_name': '恒瑞医药',
            'financial_data': {
                'roic': 0.16,
                'roe': 0.18,
                'net_income_growth': 0.12,
                'gross_margin': 0.38,
                'free_cash_flow': 0.10,
                'margin_of_safety': 0.28,
                'net_income': 110000000,
                'depreciation': 22000000,
                'amortization': 6000000,
                'capex': 35000000,
                'working_capital_change': 12000000,
                'ebit': 160000000,
                'invested_capital': 850000000,
                'shareholders_equity': 550000000,
                'total_debt': 280000000,
                'operating_cash_flow': 130000000,
                'current_assets': 450000000,
                'current_liabilities': 220000000,
                'growth_rate': 0.09,
                'discount_rate': 0.10
            }
        }
    ]
    
    # 测试单只股票分析
    print("\n=== 单只股票分析测试 ===")
    for stock_info in test_stocks:
        stock_name = stock_info['stock_name']
        financial_data = stock_info['financial_data']
        
        try:
            result = analyzer.analyze_stock(stock_name, financial_data)
            
            print("\n" + "=" * 80)
            print(f"📊 {stock_name} - 股票分析结果")
            print("=" * 80)
            
            quality_score = result['stock_quality_score']
            print(f"综合质量评分: {quality_score['total_score']:.2f}")
            print(f"行业评分: {quality_score['industry_score']:.2f}")
            print(f"财务评分: {quality_score['financial_score']:.2f}")
            print(f"投资建议: {result['financial_interpretation']['investment_recommendation']}")
            print(f"风险等级: {result['financial_interpretation']['risk_level']}")
            
            # 保存分析结果
            output_dir = '/root/.openclaw/workspace/skills/xy-investment-brain/analysis_results'
            os.makedirs(output_dir, exist_ok=True)
            file_path = analyzer.save_analysis_result(result, output_dir)
            print(f"分析结果已保存到: {file_path}")
            
        except Exception as e:
            print(f"分析 {stock_name} 失败: {e}")
    
    # 测试批量分析
    print("\n=== 批量股票分析测试 ===")
    analysis_results = analyzer.analyze_multiple_stocks(test_stocks)
    
    # 生成比较报告
    comparison_report = analyzer.generate_stock_comparison_report(analysis_results)
    print("\n" + comparison_report)
    
    print("\n✅ 股票分析自动化系统测试完成！")

if __name__ == "__main__":
    test_stock_analysis_system()
