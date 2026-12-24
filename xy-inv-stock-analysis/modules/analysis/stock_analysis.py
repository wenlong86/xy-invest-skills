#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票分析自动化系统 - 实现 Buffett Skills 股票分析自动化
"""

import logging
import json
import os
from typing import Dict, Any, List
from datetime import datetime, timedelta

# 获取日志记录器
logger = logging.getLogger('investment_brain')

# 导入其他模块
from skills.xy_inv_stock_analysis.modules.analysis.industry_analysis import IndustryAnalyzer
from skills.xy_inv_market_data.modules.data.financial_analysis import FinancialAnalyzer

class StockAnalyzer:
    """股票分析自动化系统 - 实现 Buffett Skills 股票分析自动化"""
    
    def __init__(self):
        """初始化股票分析器"""
        self.industry_analyzer = IndustryAnalyzer()
        self.financial_analyzer = FinancialAnalyzer()
        logger.info("股票分析器已初始化")
    
    def analyze_stock(self, stock_name: str, financial_data: Dict[str, float]) -> Dict[str, Any]:
        """完整股票分析 - 整合 Buffett Skills 分析"""
        logger.info(f"开始分析股票: {stock_name}")
        
        analysis_result = {
            'stock_name': stock_name,
            'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # 1. 行业分析
        industry_result = self.industry_analyzer.analyze_industry(stock_name, financial_data)
        analysis_result['industry_analysis'] = industry_result
        
        # 2. 财务分析
        financial_result = self.financial_analyzer.analyze_financial_data(financial_data)
        analysis_result['financial_analysis'] = financial_result
        
        # 3. 财务分析结果解读
        financial_interpretation = self.financial_analyzer.interpret_financial_results(financial_result)
        analysis_result['financial_interpretation'] = financial_interpretation
        
        # 4. 综合股票质量评分
        stock_quality_score = self.calculate_stock_quality_score(analysis_result)
        analysis_result['stock_quality_score'] = stock_quality_score
        
        logger.info(f"股票 {stock_name} 分析完成")
        
        return analysis_result
    
    def calculate_stock_quality_score(self, analysis_result: Dict[str, Any]) -> Dict[str, float]:
        """计算股票质量评分 - 整合 Buffett Skills 分析"""
        industry_score = analysis_result['industry_analysis']['analysis_result']['total_score']
        financial_score = analysis_result['financial_analysis']['financial_health_score']
        
        # 股票质量评分公式
        quality_score = {
            'total_score': round((industry_score * 0.4 + financial_score * 0.6), 2),
            'industry_score': industry_score,
            'financial_score': financial_score,
            'business_score': round(analysis_result['industry_analysis']['analysis_result']['dimension_scores']['business_understanding']['score'], 2),
            'management_score': round(analysis_result['industry_analysis']['analysis_result']['dimension_scores']['management_evaluation']['score'], 2),
            'valuation_score': round(analysis_result['industry_analysis']['analysis_result']['dimension_scores']['valuation_analysis']['score'], 2)
        }
        
        return quality_score
    
    def generate_stock_analysis_report(self, analysis_result: Dict[str, Any]) -> str:
        """生成股票分析报告 - 实现 Buffett Skills 报告风格"""
        stock_name = analysis_result['stock_name']
        industry = analysis_result['industry_analysis']['industry']
        
        report = []
        report.append("=" * 80)
        report.append(f"📊 股票分析报告 - {stock_name} ({industry})")
        report.append(f"分析时间: {analysis_result['analysis_time']}")
        report.append("=" * 80)
        report.append("")
        
        # 1. 综合评估
        quality_score = analysis_result['stock_quality_score']
        report.append(f"🏆 综合质量评分: {quality_score['total_score']:.2f}")
        report.append(f"📍 行业评分: {quality_score['industry_score']:.2f} ({40}%)")
        report.append(f"📈 财务评分: {quality_score['financial_score']:.2f} ({60}%)")
        report.append("")
        
        # 2. 投资建议
        financial_interpretation = analysis_result['financial_interpretation']
        report.append(f"🎯 投资建议: {financial_interpretation['investment_recommendation']}")
        report.append(f"⚠️ 风险等级: {financial_interpretation['risk_level']}")
        report.append(f"📊 财务健康: {financial_interpretation['overall_health']}")
        report.append("")
        
        # 3. 核心财务指标
        financial_result = analysis_result['financial_analysis']
        report.append("📈 核心财务指标:")
        report.append(f"   股东收益: {financial_result['owner_earnings']:,}")
        report.append(f"   ROIC: {financial_result['roic']:.2%}")
        report.append(f"   ROE: {financial_result['roe']:.2%}")
        report.append(f"   债务权益比: {financial_result['debt_to_equity']:.2f}")
        report.append(f"   自由现金流: {financial_result['free_cash_flow']:,}")
        report.append(f"   盈利质量: {financial_result['earnings_quality']:.2f}")
        report.append(f"   内在价值: {financial_result['intrinsic_value']:,}")
        report.append("")
        
        # 4. 行业分析维度评分
        industry_dimensions = analysis_result['industry_analysis']['analysis_result']['dimension_scores']
        report.append("🏭 行业分析维度:")
        for dimension, data in industry_dimensions.items():
            dimension_name = self.industry_analyzer.get_dimension_name(dimension)
            report.append(f"   {dimension_name}: {data['score']:.2f} ({data['weight']:.2%})")
        
        report.append("")
        
        # 5. 优势和劣势分析
        strengths = analysis_result['financial_interpretation']['strengths'] + \
                   analysis_result['industry_analysis']['analysis_result']['strengths']
        weaknesses = analysis_result['financial_interpretation']['weaknesses'] + \
                   analysis_result['industry_analysis']['analysis_result']['weaknesses']
        
        if strengths:
            report.append("✅ 公司优势:")
            for strength in strengths:
                report.append(f"   • {strength}")
            report.append("")
        
        if weaknesses:
            report.append("⚠️ 公司劣势:")
            for weakness in weaknesses:
                report.append(f"   • {weakness}")
            report.append("")
        
        # 6. 股票质量评分详情
        report.append("🏆 股票质量评分详情:")
        report.append(f"   业务理解: {quality_score['business_score']:.2f}")
        report.append(f"   管理层质量: {quality_score['management_score']:.2f}")
        report.append(f"   估值分析: {quality_score['valuation_score']:.2f}")
        report.append(f"   综合评分: {quality_score['total_score']:.2f}")
        report.append("")
        
        # 7. 投资策略建议
        investment_strategy = self.generate_investment_strategy(analysis_result)
        report.append("💡 投资策略建议:")
        for strategy in investment_strategy:
            report.append(f"   • {strategy}")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def generate_investment_strategy(self, analysis_result: Dict[str, Any]) -> List[str]:
        """生成投资策略建议"""
        strategy_suggestions = []
        
        quality_score = analysis_result['stock_quality_score']['total_score']
        investment_recommendation = analysis_result['financial_interpretation']['investment_recommendation']
        
        if quality_score >= 0.8:
            strategy_suggestions.append("🌟 高优质股票，适合长期持有")
            strategy_suggestions.append("💼 可以考虑加大仓位配置")
            strategy_suggestions.append("⏰ 关注长期增长潜力")
        elif quality_score >= 0.6:
            strategy_suggestions.append("📈 中等质量股票，适合配置")
            strategy_suggestions.append("🔍 需要持续观察行业动态")
            strategy_suggestions.append("💡 关注管理层能力提升")
        elif quality_score >= 0.4:
            strategy_suggestions.append("⚠️ 较低质量股票，需谨慎")
            strategy_suggestions.append("📊 需要详细财务数据验证")
            strategy_suggestions.append("🎯 关注安全边际和风险控制")
        else:
            strategy_suggestions.append("🚫 低质量股票，不建议投资")
            strategy_suggestions.append("❌ 风险较高，需谨慎评估")
            strategy_suggestions.append("📉 关注财务状况恶化迹象")
        
        return strategy_suggestions
    
    def generate_stock_quality_report(self, analysis_result: Dict[str, Any]) -> str:
        """生成股票质量评分报告"""
        stock_name = analysis_result['stock_name']
        quality_score = analysis_result['stock_quality_score']
        
        report = []
        report.append("=" * 80)
        report.append(f"🏆 股票质量评分报告 - {stock_name}")
        report.append(f"分析时间: {analysis_result['analysis_time']}")
        report.append("=" * 80)
        report.append("")
        
        # 综合评分
        report.append(f"🎯 综合质量评分: {quality_score['total_score']:.2f}")
        report.append("")
        
        # 评分维度
        report.append("📊 评分维度分布:")
        report.append(f"   行业分析: {quality_score['industry_score']:.2f} (40%)")
        report.append(f"   财务分析: {quality_score['financial_score']:.2f} (60%)")
        report.append(f"   业务理解: {quality_score['business_score']:.2f}")
        report.append(f"   管理层质量: {quality_score['management_score']:.2f}")
        report.append(f"   估值分析: {quality_score['valuation_score']:.2f}")
        report.append("")
        
        # 评分等级说明
        if quality_score['total_score'] >= 0.8:
            report.append("🏆 质量等级: 优秀 (A+级)")
            report.append("📈 特点: 高盈利能力，低风险，长期增长潜力强")
        elif quality_score['total_score'] >= 0.6:
            report.append("📊 质量等级: 良好 (B级)")
            report.append("📈 特点: 中等盈利能力，中等风险，有增长潜力")
        elif quality_score['total_score'] >= 0.4:
            report.append("⚠️ 质量等级: 一般 (C级)")
            report.append("📈 特点: 较低盈利能力，较高风险，需要谨慎评估")
        else:
            report.append("🚫 质量等级: 较差 (D级)")
            report.append("📈 特点: 低盈利能力，高风险，不建议投资")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def analyze_multiple_stocks(self, stocks_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """批量分析股票 - 实现 Buffett Skills 股票筛选"""
        logger.info(f"开始批量分析 {len(stocks_data)} 只股票")
        
        analysis_results = []
        
        for stock_info in stocks_data:
            stock_name = stock_info['stock_name']
            financial_data = stock_info['financial_data']
            
            try:
                analysis_result = self.analyze_stock(stock_name, financial_data)
                analysis_results.append(analysis_result)
                logger.info(f"股票 {stock_name} 分析成功")
            except Exception as e:
                logger.error(f"股票 {stock_name} 分析失败: {e}")
                continue
        
        logger.info(f"批量分析完成，成功分析 {len(analysis_results)} 只股票")
        
        return analysis_results
    
    def generate_stock_comparison_report(self, analysis_results: List[Dict[str, Any]]) -> str:
        """生成股票比较报告"""
        report = []
        report.append("=" * 80)
        report.append("📊 股票质量比较分析报告")
        report.append(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 80)
        report.append("")
        
        # 按综合质量评分排序
        sorted_results = sorted(analysis_results, 
                             key=lambda x: x['stock_quality_score']['total_score'], 
                             reverse=True)
        
        # 生成排名表格
        report.append("🏆 股票质量排名:")
        report.append(f"{'排名':<4} {'股票名称':<10} {'综合评分':<8} {'行业评分':<8} {'财务评分':<8} {'投资建议':<8}")
        report.append("-" * 60)
        
        for i, result in enumerate(sorted_results, 1):
            quality_score = result['stock_quality_score']
            investment_recommendation = result['financial_interpretation']['investment_recommendation']
            
            report.append(f"{i:<4} {result['stock_name']:<10} {quality_score['total_score']:.2f}    {quality_score['industry_score']:.2f}    {quality_score['financial_score']:.2f}    {investment_recommendation}")
        
        report.append("")
        
        # 质量分布统计
        quality_counts = {
            '优秀': sum(1 for r in analysis_results if r['stock_quality_score']['total_score'] >= 0.8),
            '良好': sum(1 for r in analysis_results if 0.6 <= r['stock_quality_score']['total_score'] < 0.8),
            '一般': sum(1 for r in analysis_results if 0.4 <= r['stock_quality_score']['total_score'] < 0.6),
            '较差': sum(1 for r in analysis_results if r['stock_quality_score']['total_score'] < 0.4)
        }
        
        report.append("📊 质量分布统计:")
        report.append(f"   优秀股票: {quality_counts['优秀']} 只 ({quality_counts['优秀']/len(analysis_results)*100:.1f}%)")
        report.append(f"   良好股票: {quality_counts['良好']} 只 ({quality_counts['良好']/len(analysis_results)*100:.1f}%)")
        report.append(f"   一般股票: {quality_counts['一般']} 只 ({quality_counts['一般']/len(analysis_results)*100:.1f}%)")
        report.append(f"   较差股票: {quality_counts['较差']} 只 ({quality_counts['较差']/len(analysis_results)*100:.1f}%)")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def save_analysis_result(self, analysis_result: Dict[str, Any], output_dir: str = None) -> str:
        """保存分析结果到文件"""
        if output_dir is None:
            output_dir = os.path.expanduser("~/investment-brain/analysis_results")
        
        os.makedirs(output_dir, exist_ok=True)
        
        filename = f"{analysis_result['stock_name']}_{datetime.now().strftime('%Y%m%d%H%M%S')}.json"
        file_path = os.path.join(output_dir, filename)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(analysis_result, f, ensure_ascii=False, indent=2)
        
        logger.info(f"分析结果已保存到: {file_path}")
        
        return file_path
    
    def load_analysis_result(self, file_path: str) -> Dict[str, Any]:
        """加载分析结果从文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                analysis_result = json.load(f)
            
            logger.info(f"分析结果已加载: {file_path}")
            
            return analysis_result
        except Exception as e:
            logger.error(f"加载分析结果失败: {e}")
            return None


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/stock_analysis.log'),
            logging.StreamHandler()
        ]
    )
    
    analyzer = StockAnalyzer()
    
    print("=== 股票分析自动化系统测试 ===")
    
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
            file_path = analyzer.save_analysis_result(result)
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
