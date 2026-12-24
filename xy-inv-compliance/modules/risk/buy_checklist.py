#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
买入检查清单
用于判断是否符合买入条件的检查项目
"""

import logging
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class BuyChecklist:
    """买入检查清单"""
    
    # 买入检查配置
    BUY_CHECK_CONFIG = {
        "single_position_limit": 0.15,       # 单一持仓限制（15%）
        "industry_position_limit": 0.25,     # 行业持仓限制（25%）
        "us_stock_limit": 0.20,              # 美股持仓限制（20%）
        "cash_reserve": 0.05,                # 现金储备要求（5%）
        "stop_loss_ratio": 0.08,             # 止损设置比例（8%）
        "cooling_period": 1,                 # 冷静期（小时）
        "emotion_threshold": 0.85,           # 情绪阈值（0.85）
        "volatility_check": True,            # 波动检查
        # Buffett Skills 配置
        "margin_of_safety": 0.30,            # 安全边际（30%）
        "return_on_capital": 0.15,           # 资本回报率（15%）
        "earnings_stability": 0.70,          # 盈利稳定性（70分）
        "moat_depth": 0.60,                  # 护城河深度（60分）
        "management_quality": 0.75,          # 管理层质量（75分）
        "debt_level": 0.50,                  # 负债水平（50%）
        "valuation_ratio": 15,               # 估值倍数（15倍）
        "business_understanding": 0.70       # 商业理解程度（70分）
    }
    
    def __init__(self):
        """初始化买入检查清单"""
        logger.info("买入检查清单已初始化 - 集成 Buffett Skills 筛选问题")
        logger.info("包含8个巴菲特核心筛选问题")
    
    def check_single_position_limit(self, position: Dict[str, Any], total_capital: float) -> Dict[str, Any]:
        """
        检查单一持仓限制
        
        Args:
            position: 持仓信息
            total_capital: 总资金
            
        Returns:
            检查结果
        """
        try:
            position_value = position['quantity'] * position['price']
            position_ratio = position_value / total_capital
            
            if position_ratio > self.BUY_CHECK_CONFIG['single_position_limit']:
                return {
                    "status": "fail",
                    "type": "单一持仓限制",
                    "message": (
                        f"单一持仓超过限制: {position_ratio:.1%} > "
                        f"{self.BUY_CHECK_CONFIG['single_position_limit']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "单一持仓限制",
                "message": f"单一持仓比例: {position_ratio:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"单一持仓限制检查失败: {e}")
            return {
                "status": "error",
                "type": "单一持仓限制",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_industry_position_limit(self, industry_holdings: Dict[str, float], 
                                     total_capital: float) -> List[Dict[str, Any]]:
        """
        检查行业持仓限制
        
        Args:
            industry_holdings: 行业持仓信息
            total_capital: 总资金
            
        Returns:
            检查结果列表
        """
        industry_checks = []
        
        for industry, value in industry_holdings.items():
            try:
                industry_ratio = value / total_capital
                
                if industry_ratio > self.BUY_CHECK_CONFIG['industry_position_limit']:
                    industry_checks.append({
                        "status": "fail",
                        "type": "行业持仓限制",
                        "message": (
                            f"{industry}行业持仓超过限制: {industry_ratio:.1%} > "
                            f"{self.BUY_CHECK_CONFIG['industry_position_limit']:.0%}"
                        ),
                        "severity": "警告"
                    })
                else:
                    industry_checks.append({
                        "status": "pass",
                        "type": "行业持仓限制",
                        "message": f"{industry}行业持仓比例: {industry_ratio:.1%}",
                        "severity": "正常"
                    })
                    
            except Exception as e:
                logger.error(f"行业持仓限制检查失败: {e}")
                industry_checks.append({
                    "status": "error",
                    "type": "行业持仓限制",
                    "message": f"检查失败: {e}",
                    "severity": "错误"
                })
        
        return industry_checks
    
    def check_us_stock_limit(self, us_stock_value: float, total_capital: float) -> Dict[str, Any]:
        """
        检查美股持仓限制
        
        Args:
            us_stock_value: 美股持仓总值
            total_capital: 总资金
            
        Returns:
            检查结果
        """
        try:
            us_stock_ratio = us_stock_value / total_capital
            
            if us_stock_ratio > self.BUY_CHECK_CONFIG['us_stock_limit']:
                return {
                    "status": "fail",
                    "type": "美股持仓限制",
                    "message": (
                        f"美股持仓超过限制: {us_stock_ratio:.1%} > "
                        f"{self.BUY_CHECK_CONFIG['us_stock_limit']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "美股持仓限制",
                "message": f"美股持仓比例: {us_stock_ratio:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"美股持仓限制检查失败: {e}")
            return {
                "status": "error",
                "type": "美股持仓限制",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_cash_reserve(self, cash_amount: float, total_capital: float) -> Dict[str, Any]:
        """
        检查现金储备
        
        Args:
            cash_amount: 现金数量
            total_capital: 总资金
            
        Returns:
            检查结果
        """
        try:
            cash_ratio = cash_amount / total_capital
            
            if cash_ratio < self.BUY_CHECK_CONFIG['cash_reserve']:
                return {
                    "status": "fail",
                    "type": "现金储备",
                    "message": (
                        f"现金储备不足: {cash_ratio:.1%} < "
                        f"{self.BUY_CHECK_CONFIG['cash_reserve']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "现金储备",
                "message": f"现金储备比例: {cash_ratio:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"现金储备检查失败: {e}")
            return {
                "status": "error",
                "type": "现金储备",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_stop_loss_settings(self, position: Dict[str, Any], cost_price: float) -> Dict[str, Any]:
        """
        检查止损设置
        
        Args:
            position: 持仓信息
            cost_price: 成本价
            
        Returns:
            检查结果
        """
        try:
            current_price = position['price']
            stop_loss_ratio = (current_price - position['stop_loss_price']) / cost_price
            
            if stop_loss_ratio > self.BUY_CHECK_CONFIG['stop_loss_ratio']:
                return {
                    "status": "fail",
                    "type": "止损设置",
                    "message": (
                        f"止损设置过严: {stop_loss_ratio:.1%} > "
                        f"{self.BUY_CHECK_CONFIG['stop_loss_ratio']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            if stop_loss_ratio <= 0:
                return {
                    "status": "fail",
                    "type": "止损设置",
                    "message": "未设置止损或止损价无效",
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "止损设置",
                "message": f"止损比例: {stop_loss_ratio:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"止损设置检查失败: {e}")
            return {
                "status": "error",
                "type": "止损设置",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_cooling_period(self, last_trade_time: datetime) -> Dict[str, Any]:
        """
        检查冷静期
        
        Args:
            last_trade_time: 上次交易时间
            
        Returns:
            检查结果
        """
        try:
            time_since_last_trade = (datetime.now() - last_trade_time).total_seconds() / 3600
            
            if time_since_last_trade < self.BUY_CHECK_CONFIG['cooling_period']:
                return {
                    "status": "fail",
                    "type": "冷静期",
                    "message": (
                        f"冷静期未过: {time_since_last_trade:.1f}小时 < "
                        f"{self.BUY_CHECK_CONFIG['cooling_period']}小时"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "冷静期",
                "message": f"上次交易后经过时间: {time_since_last_trade:.1f}小时",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"冷静期检查失败: {e}")
            return {
                "status": "error",
                "type": "冷静期",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_emotion_level(self, emotion_score: float) -> Dict[str, Any]:
        """
        检查情绪水平
        
        Args:
            emotion_score: 情绪分数
            
        Returns:
            检查结果
        """
        try:
            if emotion_score > self.BUY_CHECK_CONFIG['emotion_threshold']:
                return {
                    "status": "fail",
                    "type": "情绪检查",
                    "message": (
                        f"情绪过于兴奋: {emotion_score:.1%} > "
                        f"{self.BUY_CHECK_CONFIG['emotion_threshold']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "情绪检查",
                "message": f"情绪分数: {emotion_score:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"情绪检查失败: {e}")
            return {
                "status": "error",
                "type": "情绪检查",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    # Buffett Skills 筛选问题方法
    def check_business_understanding(self, business_score: float = 0.0) -> Dict[str, Any]:
        """
        检查业务理解程度（巴菲特能力圈原则）
        
        Args:
            business_score: 业务理解分数
            
        Returns:
            检查结果
        """
        try:
            if business_score < self.BUY_CHECK_CONFIG['business_understanding']:
                return {
                    "status": "fail",
                    "type": "业务理解",
                    "message": (
                        f"业务理解程度不足: {business_score:.1%} < "
                        f"{self.BUY_CHECK_CONFIG['business_understanding']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "业务理解",
                "message": f"业务理解程度: {business_score:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"业务理解检查失败: {e}")
            return {
                "status": "error",
                "type": "业务理解",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_moat_depth(self, moat_score: float = 0.0) -> Dict[str, Any]:
        """
        检查护城河深度
        
        Args:
            moat_score: 护城河深度分数
            
        Returns:
            检查结果
        """
        try:
            if moat_score < self.BUY_CHECK_CONFIG['moat_depth']:
                return {
                    "status": "fail",
                    "type": "护城河深度",
                    "message": (
                        f"护城河深度不足: {moat_score:.1%} < "
                        f"{self.BUY_CHECK_CONFIG['moat_depth']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "护城河深度",
                "message": f"护城河深度: {moat_score:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"护城河深度检查失败: {e}")
            return {
                "status": "error",
                "type": "护城河深度",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_management_quality(self, management_score: float = 0.0) -> Dict[str, Any]:
        """
        检查管理层质量（巴菲特诚信原则）
        
        Args:
            management_score: 管理层质量分数
            
        Returns:
            检查结果
        """
        try:
            if management_score < self.BUY_CHECK_CONFIG['management_quality']:
                return {
                    "status": "fail",
                    "type": "管理层质量",
                    "message": (
                        f"管理层质量不足: {management_score:.1%} < "
                        f"{self.BUY_CHECK_CONFIG['management_quality']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "管理层质量",
                "message": f"管理层质量: {management_score:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"管理层质量检查失败: {e}")
            return {
                "status": "error",
                "type": "管理层质量",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_earnings_quality(self, earnings_score: float = 0.0) -> Dict[str, Any]:
        """
        检查盈利质量
        
        Args:
            earnings_score: 盈利质量分数
            
        Returns:
            检查结果
        """
        try:
            if earnings_score < self.BUY_CHECK_CONFIG['earnings_stability']:
                return {
                    "status": "fail",
                    "type": "盈利质量",
                    "message": (
                        f"盈利质量不足: {earnings_score:.1%} < "
                        f"{self.BUY_CHECK_CONFIG['earnings_stability']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "盈利质量",
                "message": f"盈利质量: {earnings_score:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"盈利质量检查失败: {e}")
            return {
                "status": "error",
                "type": "盈利质量",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def check_margin_of_safety(self, margin_score: float = 0.0) -> Dict[str, Any]:
        """
        检查安全边际（巴菲特核心原则）
        
        Args:
            margin_score: 安全边际分数
            
        Returns:
            检查结果
        """
        try:
            if margin_score < self.BUY_CHECK_CONFIG['margin_of_safety']:
                return {
                    "status": "fail",
                    "type": "安全边际",
                    "message": (
                        f"安全边际不足: {margin_score:.1%} < "
                        f"{self.BUY_CHECK_CONFIG['margin_of_safety']:.0%}"
                    ),
                    "severity": "警告"
                }
            
            return {
                "status": "pass",
                "type": "安全边际",
                "message": f"安全边际: {margin_score:.1%}",
                "severity": "正常"
            }
            
        except Exception as e:
            logger.error(f"安全边际检查失败: {e}")
            return {
                "status": "error",
                "type": "安全边际",
                "message": f"检查失败: {e}",
                "severity": "错误"
            }
    
    def run_all_checks(self, position: Dict[str, Any], 
                      total_capital: float, 
                      industry_holdings: Dict[str, float], 
                      us_stock_value: float,
                      cash_amount: float,
                      last_trade_time: datetime = None,
                      emotion_score: float = None,
                      business_score: float = 0.7,
                      moat_score: float = 0.6,
                      management_score: float = 0.75,
                      earnings_score: float = 0.7,
                      margin_score: float = 0.3) -> Dict[str, Any]:
        """
        运行所有买入检查
        
        Args:
            position: 持仓信息
            total_capital: 总资金
            industry_holdings: 行业持仓信息
            us_stock_value: 美股持仓总值
            cash_amount: 现金数量
            last_trade_time: 上次交易时间（可选）
            emotion_score: 情绪分数（可选）
            
        Returns:
            完整检查结果
        """
        all_checks = []
        
        # Buffett Skills 核心筛选问题（新增）
        all_checks.append(self.check_business_understanding(business_score))
        all_checks.append(self.check_moat_depth(moat_score))
        all_checks.append(self.check_management_quality(management_score))
        all_checks.append(self.check_earnings_quality(earnings_score))
        all_checks.append(self.check_margin_of_safety(margin_score))
        
        # 原有的风险控制检查
        # 检查单一持仓限制
        all_checks.append(self.check_single_position_limit(position, total_capital))
        
        # 检查行业持仓限制
        industry_checks = self.check_industry_position_limit(industry_holdings, total_capital)
        all_checks.extend(industry_checks)
        
        # 检查美股持仓限制
        all_checks.append(self.check_us_stock_limit(us_stock_value, total_capital))
        
        # 检查现金储备
        all_checks.append(self.check_cash_reserve(cash_amount, total_capital))
        
        # 检查止损设置
        if 'stop_loss_price' in position:
            all_checks.append(self.check_stop_loss_settings(position, position['cost_price']))
        
        # 可选检查项目
        if last_trade_time:
            all_checks.append(self.check_cooling_period(last_trade_time))
        
        if emotion_score is not None:
            all_checks.append(self.check_emotion_level(emotion_score))
        
        # 计算检查结果统计
        pass_count = sum(1 for check in all_checks if check['status'] == 'pass')
        fail_count = sum(1 for check in all_checks if check['status'] == 'fail')
        error_count = sum(1 for check in all_checks if check['status'] == 'error')
        
        overall_status = "pass"
        if fail_count > 0:
            overall_status = "warning"
        if error_count > 0:
            overall_status = "error"
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": overall_status,
            "check_count": len(all_checks),
            "pass_count": pass_count,
            "fail_count": fail_count,
            "error_count": error_count,
            "checks": all_checks,
            "recommendations": self._generate_recommendations(all_checks)
        }
    
    def _generate_recommendations(self, checks: List[Dict[str, Any]]) -> List[str]:
        """根据检查结果生成建议"""
        recommendations = []
        
        for check in checks:
            if check['status'] == 'fail':
                recommendations.append(check['message'])
        
        if not recommendations and len(checks) > 0:
            recommendations.append("所有买入条件检查通过")
        
        return recommendations
    
    def generate_checklist_report(self, position: Dict[str, Any], 
                                  total_capital: float, 
                                  industry_holdings: Dict[str, float], 
                                  us_stock_value: float,
                                  cash_amount: float,
                                  last_trade_time: datetime = None,
                                  emotion_score: float = None,
                                  business_score: float = 0.7,
                                  moat_score: float = 0.6,
                                  management_score: float = 0.75,
                                  earnings_score: float = 0.7,
                                  margin_score: float = 0.3) -> str:
        """
        生成买入检查清单报告
        
        Args:
            position: 持仓信息
            total_capital: 总资金
            industry_holdings: 行业持仓信息
            us_stock_value: 美股持仓总值
            cash_amount: 现金数量
            last_trade_time: 上次交易时间（可选）
            emotion_score: 情绪分数（可选）
            
        Returns:
            格式化的报告字符串
        """
        try:
            check_result = self.run_all_checks(
                position, total_capital, industry_holdings, us_stock_value,
                cash_amount, last_trade_time, emotion_score,
                business_score, moat_score, management_score,
                earnings_score, margin_score
            )
            
            lines = []
            lines.append("=" * 60)
            lines.append("买入检查清单报告")
            lines.append("=" * 60)
            lines.append(f"检查时间: {check_result['timestamp']}")
            lines.append(f"检查总数: {check_result['check_count']}")
            lines.append(f"通过: {check_result['pass_count']}")
            lines.append(f"警告: {check_result['fail_count']}")
            lines.append(f"错误: {check_result['error_count']}")
            lines.append("")
            
            lines.append("## 详细检查结果")
            for check in check_result['checks']:
                status_icon = {
                    "pass": "✅",
                    "fail": "⚠️", 
                    "error": "❌"
                }.get(check['status'], "❓")
                
                lines.append(f"### {status_icon} {check['type']}")
                lines.append(f"状态: {check['status']}")
                lines.append(f"严重程度: {check['severity']}")
                lines.append(f"信息: {check['message']}")
                lines.append("")
            
            if check_result['recommendations']:
                lines.append("## 建议")
                for recommendation in check_result['recommendations']:
                    lines.append(f"- {recommendation}")
            
            lines.append("")
            lines.append("=" * 60)
            lines.append("检查完成")
            lines.append("=" * 60)
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"报告生成失败: {e}")
            return f"❌ 报告生成失败: {e}"


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/buy_checklist.log'),
            logging.StreamHandler()
        ]
    )
    
    checklist = BuyChecklist()
    
    # 模拟测试数据
    position = {
        "quantity": 100,
        "price": 100,
        "cost_price": 95,
        "stop_loss_price": 88,
        "name": "腾讯控股",
        "code": "00700"
    }
    
    total_capital = 100000
    
    industry_holdings = {
        "科技": 30000,
        "金融": 25000,
        "医药": 20000
    }
    
    us_stock_value = 15000
    
    cash_amount = 10000
    
    last_trade_time = datetime.now() - timedelta(hours=2)
    
    emotion_score = 0.8
    
    # Buffett Skills 筛选问题分数
    business_score = 0.75    # 业务理解程度
    moat_score = 0.65       # 护城河深度
    management_score = 0.8  # 管理层质量
    earnings_score = 0.75   # 盈利质量
    margin_score = 0.35     # 安全边际
    
    print(checklist.generate_checklist_report(
        position, total_capital, industry_holdings,
        us_stock_value, cash_amount, last_trade_time, emotion_score,
        business_score, moat_score, management_score,
        earnings_score, margin_score
    ))
