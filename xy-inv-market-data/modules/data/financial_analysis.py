#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财务数据分析模块 - 实现 Buffett Skills 财务指标计算
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class FinancialAnalyzer:
    """财务数据分析器 - 实现 Buffett Skills 财务指标计算"""
    
    def __init__(self):
        """初始化财务数据分析器"""
        logger.info("财务数据分析器已初始化")
    
    def calculate_owner_earnings(self, net_income: float, depreciation: float, 
                               amortization: float, capex: float, working_capital_change: float) -> float:
        """
        计算股东收益 (Owner Earnings) - 巴菲特核心财务指标
        
        公式: Owner Earnings = 净利润 + 折旧 + 摊销 - 资本支出 - 营运资金变动
        
        Args:
            net_income: 净利润
            depreciation: 折旧
            amortization: 摊销
            capex: 资本支出
            working_capital_change: 营运资金变动
            
        Returns:
            股东收益
        """
        try:
            owner_earnings = net_income + depreciation + amortization - capex - working_capital_change
            logger.info(f"股东收益计算完成: {owner_earnings:.2f}")
            return max(0, owner_earnings)  # 确保为非负值
            
        except Exception as e:
            logger.error(f"股东收益计算失败: {e}")
            return 0.0
    
    def calculate_roic(self, ebit: float, invested_capital: float, tax_rate: float = 0.25) -> float:
        """
        计算投入资本回报率 (ROIC) - 衡量资本使用效率
        
        公式: ROIC = (EBIT * (1 - 税率)) / 投入资本
        
        Args:
            ebit: 息税前利润
            invested_capital: 投入资本（股权 + 债务 - 现金）
            tax_rate: 税率（默认25%）
            
        Returns:
            投入资本回报率
        """
        try:
            if invested_capital == 0:
                logger.warning("投入资本为0，无法计算ROIC")
                return 0.0
                
            roic = (ebit * (1 - tax_rate)) / invested_capital
            logger.info(f"ROIC计算完成: {roic:.2%}")
            return roic
            
        except Exception as e:
            logger.error(f"ROIC计算失败: {e}")
            return 0.0
    
    def calculate_roe(self, net_income: float, shareholders_equity: float) -> float:
        """
        计算净资产收益率 (ROE) - 衡量股东权益回报
        
        公式: ROE = 净利润 / 股东权益
        
        Args:
            net_income: 净利润
            shareholders_equity: 股东权益
            
        Returns:
            净资产收益率
        """
        try:
            if shareholders_equity == 0:
                logger.warning("股东权益为0，无法计算ROE")
                return 0.0
                
            roe = net_income / shareholders_equity
            logger.info(f"ROE计算完成: {roe:.2%}")
            return roe
            
        except Exception as e:
            logger.error(f"ROE计算失败: {e}")
            return 0.0
    
    def calculate_debt_to_equity(self, total_debt: float, shareholders_equity: float) -> float:
        """
        计算债务权益比 - 衡量财务杠杆风险
        
        公式: 债务权益比 = 总债务 / 股东权益
        
        Args:
            total_debt: 总债务
            shareholders_equity: 股东权益
            
        Returns:
            债务权益比
        """
        try:
            if shareholders_equity == 0:
                logger.warning("股东权益为0，无法计算债务权益比")
                return 0.0
                
            debt_to_equity = total_debt / shareholders_equity
            logger.info(f"债务权益比计算完成: {debt_to_equity:.2f}")
            return debt_to_equity
            
        except Exception as e:
            logger.error(f"债务权益比计算失败: {e}")
            return 0.0
    
    def calculate_free_cash_flow(self, operating_cash_flow: float, capex: float) -> float:
        """
        计算自由现金流 - 衡量公司产生现金的能力
        
        公式: 自由现金流 = 经营现金流 - 资本支出
        
        Args:
            operating_cash_flow: 经营现金流
            capex: 资本支出
            
        Returns:
            自由现金流
        """
        try:
            free_cash_flow = operating_cash_flow - capex
            logger.info(f"自由现金流计算完成: {free_cash_flow:.2f}")
            return free_cash_flow
            
        except Exception as e:
            logger.error(f"自由现金流计算失败: {e}")
            return 0.0
    
    def calculate_earnings_quality(self, net_income: float, operating_cash_flow: float) -> float:
        """
        计算盈利质量指标 - 衡量净利润的现金支撑
        
        公式: 盈利质量 = 经营现金流 / 净利润
        
        Args:
            net_income: 净利润
            operating_cash_flow: 经营现金流
            
        Returns:
            盈利质量指标 (0-1)
        """
        try:
            if net_income == 0:
                logger.warning("净利润为0，无法计算盈利质量")
                return 0.0
                
            earnings_quality = operating_cash_flow / net_income
            logger.info(f"盈利质量计算完成: {earnings_quality:.2f}")
            return min(max(0, earnings_quality), 2)  # 限制在0-2范围内
            
        except Exception as e:
            logger.error(f"盈利质量计算失败: {e}")
            return 0.0
    
    def calculate_working_capital_ratio(self, current_assets: float, current_liabilities: float) -> float:
        """
        计算流动比率 - 衡量短期偿债能力
        
        公式: 流动比率 = 流动资产 / 流动负债
        
        Args:
            current_assets: 流动资产
            current_liabilities: 流动负债
            
        Returns:
            流动比率
        """
        try:
            if current_liabilities == 0:
                logger.warning("流动负债为0，无法计算流动比率")
                return 0.0
                
            working_capital_ratio = current_assets / current_liabilities
            logger.info(f"流动比率计算完成: {working_capital_ratio:.2f}")
            return working_capital_ratio
            
        except Exception as e:
            logger.error(f"流动比率计算失败: {e}")
            return 0.0
    
    def calculate_intrinsic_value(self, owner_earnings: float, growth_rate: float, discount_rate: float) -> float:
        """
        计算内在价值 - 巴菲特估值方法
        
        公式: 内在价值 = 股东收益 * (8.5 + 2 * 增长率) / 折现率
        
        Args:
            owner_earnings: 股东收益
            growth_rate: 增长率 (0-1)
            discount_rate: 折现率 (0-1)
            
        Returns:
            内在价值
        """
        try:
            if discount_rate == 0:
                logger.warning("折现率为0，无法计算内在价值")
                return 0.0
                
            intrinsic_value = owner_earnings * (8.5 + 2 * growth_rate) / discount_rate
            logger.info(f"内在价值计算完成: {intrinsic_value:.2f}")
            return max(0, intrinsic_value)
            
        except Exception as e:
            logger.error(f"内在价值计算失败: {e}")
            return 0.0
    
    def calculate_financial_health_score(self, financial_data: Dict[str, float]) -> float:
        """
        计算财务健康评分 - 综合评估公司财务状况
        
        评分维度:
        1. 盈利能力 (30%)
        2. 财务杠杆 (25%)
        3. 现金流状况 (25%)
        4. 盈利能力质量 (20%)
        
        Args:
            financial_data: 财务数据字典
            
        Returns:
            财务健康评分 (0-1)
        """
        try:
            score = 0
            
            # 1. 盈利能力 (30%)
            roic = financial_data.get('roic', 0)
            roe = financial_data.get('roe', 0)
            profitability_score = (min(roic, 0.20) / 0.20 * 0.5 + min(roe, 0.15) / 0.15 * 0.5) * 0.3
            
            # 2. 财务杠杆 (25%)
            debt_to_equity = financial_data.get('debt_to_equity', 0)
            leverage_score = (1 - min(debt_to_equity, 2.0) / 2.0) * 0.25
            
            # 3. 现金流状况 (25%)
            free_cash_flow = financial_data.get('free_cash_flow', 0)
            operating_cash_flow = financial_data.get('operating_cash_flow', 0)
            cash_flow_score = (min(free_cash_flow / max(operating_cash_flow, 1), 1) * 0.7 + 
                            min(operating_cash_flow / max(abs(financial_data.get('net_income', 0)), 1), 1.5) * 0.3) * 0.25
            
            # 4. 盈利能力质量 (20%)
            earnings_quality = financial_data.get('earnings_quality', 0)
            quality_score = min(earnings_quality, 1.0) * 0.2
            
            total_score = profitability_score + leverage_score + cash_flow_score + quality_score
            
            logger.info(f"财务健康评分计算完成: {total_score:.2f}")
            return max(0, min(total_score, 1))  # 限制在0-1范围内
            
        except Exception as e:
            logger.error(f"财务健康评分计算失败: {e}")
            return 0.0
    
    def analyze_financial_data(self, financial_data: Dict[str, float]) -> Dict[str, Any]:
        """
        综合财务数据分析 - 计算所有 Buffett Skills 财务指标
        
        Args:
            financial_data: 财务数据字典
            
        Returns:
            综合财务分析结果
        """
        try:
            logger.info("开始综合财务数据分析")
            
            # 计算核心财务指标
            owner_earnings = self.calculate_owner_earnings(
                financial_data.get('net_income', 0),
                financial_data.get('depreciation', 0),
                financial_data.get('amortization', 0),
                financial_data.get('capex', 0),
                financial_data.get('working_capital_change', 0)
            )
            
            roic = self.calculate_roic(
                financial_data.get('ebit', 0),
                financial_data.get('invested_capital', 0),
                financial_data.get('tax_rate', 0.25)
            )
            
            roe = self.calculate_roe(
                financial_data.get('net_income', 0),
                financial_data.get('shareholders_equity', 0)
            )
            
            debt_to_equity = self.calculate_debt_to_equity(
                financial_data.get('total_debt', 0),
                financial_data.get('shareholders_equity', 0)
            )
            
            free_cash_flow = self.calculate_free_cash_flow(
                financial_data.get('operating_cash_flow', 0),
                financial_data.get('capex', 0)
            )
            
            earnings_quality = self.calculate_earnings_quality(
                financial_data.get('net_income', 0),
                financial_data.get('operating_cash_flow', 0)
            )
            
            working_capital_ratio = self.calculate_working_capital_ratio(
                financial_data.get('current_assets', 0),
                financial_data.get('current_liabilities', 0)
            )
            
            intrinsic_value = self.calculate_intrinsic_value(
                owner_earnings,
                financial_data.get('growth_rate', 0.05),
                financial_data.get('discount_rate', 0.10)
            )
            
            financial_health_score = self.calculate_financial_health_score({
                'roic': roic,
                'roe': roe,
                'debt_to_equity': debt_to_equity,
                'free_cash_flow': free_cash_flow,
                'operating_cash_flow': financial_data.get('operating_cash_flow', 0),
                'net_income': financial_data.get('net_income', 0),
                'earnings_quality': earnings_quality
            })
            
            # 生成综合分析报告
            analysis_report = {
                'timestamp': datetime.now().isoformat(),
                'owner_earnings': round(owner_earnings, 2),
                'roic': round(roic, 4),
                'roe': round(roe, 4),
                'debt_to_equity': round(debt_to_equity, 2),
                'free_cash_flow': round(free_cash_flow, 2),
                'earnings_quality': round(earnings_quality, 2),
                'working_capital_ratio': round(working_capital_ratio, 2),
                'intrinsic_value': round(intrinsic_value, 2),
                'financial_health_score': round(financial_health_score, 2),
                'growth_rate': financial_data.get('growth_rate', 0.05),
                'discount_rate': financial_data.get('discount_rate', 0.10)
            }
            
            logger.info("综合财务数据分析完成")
            return analysis_report
            
        except Exception as e:
            logger.error(f"综合财务数据分析失败: {e}")
            return {}
    
    def interpret_financial_results(self, analysis_report: Dict[str, Any]) -> Dict[str, Any]:
        """
        解读财务分析结果 - 基于 Buffett Skills 标准
        
        Args:
            analysis_report: 财务分析报告
            
        Returns:
            财务状况解读
        """
        try:
            interpretation = {
                'overall_health': '',
                'strengths': [],
                'weaknesses': [],
                'investment_recommendation': '',
                'risk_level': ''
            }
            
            # 整体财务状况评估
            health_score = analysis_report.get('financial_health_score', 0)
            
            if health_score >= 0.8:
                interpretation['overall_health'] = '优秀'
                interpretation['investment_recommendation'] = '强烈推荐'
                interpretation['risk_level'] = '低风险'
            elif health_score >= 0.6:
                interpretation['overall_health'] = '良好'
                interpretation['investment_recommendation'] = '推荐'
                interpretation['risk_level'] = '中等风险'
            elif health_score >= 0.4:
                interpretation['overall_health'] = '一般'
                interpretation['investment_recommendation'] = '谨慎推荐'
                interpretation['risk_level'] = '较高风险'
            else:
                interpretation['overall_health'] = '较差'
                interpretation['investment_recommendation'] = '不推荐'
                interpretation['risk_level'] = '高风险'
            
            # 优势分析
            roic = analysis_report.get('roic', 0)
            roe = analysis_report.get('roe', 0)
            debt_to_equity = analysis_report.get('debt_to_equity', 0)
            
            if roic >= 0.15:
                interpretation['strengths'].append('高ROIC（≥15%）')
            if roe >= 0.10:
                interpretation['strengths'].append('高ROE（≥10%）')
            if debt_to_equity <= 1.0:
                interpretation['strengths'].append('低债务水平')
            
            # 劣势分析
            if roic < 0.08:
                interpretation['weaknesses'].append('低ROIC（<8%）')
            if roe < 0.05:
                interpretation['weaknesses'].append('低ROE（<5%）')
            if debt_to_equity > 2.0:
                interpretation['weaknesses'].append('高债务水平')
            
            return interpretation
            
        except Exception as e:
            logger.error(f"财务分析结果解读失败: {e}")
            return {
                'overall_health': '无法评估',
                'strengths': [],
                'weaknesses': [],
                'investment_recommendation': '无法推荐',
                'risk_level': '无法评估'
            }


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/financial_analysis.log'),
            logging.StreamHandler()
        ]
    )
    
    # 创建财务分析器实例
    analyzer = FinancialAnalyzer()
    
    # 模拟财务数据
    financial_data = {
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
    
    print("=== 财务数据分析测试 ===")
    print("财务数据:", financial_data)
    
    # 综合财务分析
    analysis_report = analyzer.analyze_financial_data(financial_data)
    print("\n综合财务分析报告:")
    for key, value in analysis_report.items():
        if key in ['roic', 'roe']:
            print(f"  {key}: {value:.2%}")
        else:
            print(f"  {key}: {value}")
    
    # 财务状况解读
    interpretation = analyzer.interpret_financial_results(analysis_report)
    print("\n财务状况解读:")
    print(f"  整体健康状况: {interpretation['overall_health']}")
    print(f"  投资建议: {interpretation['investment_recommendation']}")
    print(f"  风险水平: {interpretation['risk_level']}")
    
    if interpretation['strengths']:
        print(f"  优势: {', '.join(interpretation['strengths'])}")
    if interpretation['weaknesses']:
        print(f"  劣势: {', '.join(interpretation['weaknesses'])}")
    
    print("\n✅ 财务数据分析测试完成")
