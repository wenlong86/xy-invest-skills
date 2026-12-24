#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略鲁棒性评估器
负责评估策略在各种市场条件下的鲁棒性
"""

import logging
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta
from skills.xy_inv_strategy.modules.strategy.strategy_validator import StrategyValidator

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class RobustnessEvaluator:
    """策略鲁棒性评估器"""
    
    def __init__(self):
        """初始化鲁棒性评估器"""
        self.strategy_validator = StrategyValidator()
        logger.info("策略鲁棒性评估器已初始化")
    
    def evaluate_strategy_robustness(self, strategy_name: str = None) -> Dict[str, Any]:
        """
        评估策略的鲁棒性
        
        Args:
            strategy_name: 策略名称
            
        Returns:
            鲁棒性评估结果
        """
        try:
            logger.info(f"开始评估策略鲁棒性: {strategy_name or '所有策略'}")
            
            # 使用策略验证器获取验证结果
            validation_result = self.strategy_validator.validate_strategy(strategy_name)
            
            if validation_result['status'] != 'success':
                return {
                    "status": "error",
                    "message": "策略验证失败，无法评估鲁棒性"
                }
            
            validation_data = validation_result['result']
            
            # 计算鲁棒性指标
            robustness_metrics = self._calculate_robustness_metrics(validation_data)
            
            # 生成鲁棒性评估报告
            robustness_report = {
                "timestamp": datetime.now().isoformat(),
                "strategy_name": strategy_name,
                "robustness_metrics": robustness_metrics,
                "performance_metrics": validation_data['performance_metrics'],
                "effectiveness_evaluation": validation_data['effectiveness_evaluation'],
                "failure_patterns": validation_data['failure_detection']['patterns'],
                "improvement_suggestions": validation_data['improvement_suggestions']
            }
            
            logger.info(f"策略鲁棒性评估完成")
            
            return {
                "status": "success",
                "report": robustness_report
            }
            
        except Exception as e:
            logger.error(f"策略鲁棒性评估失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _calculate_robustness_metrics(self, validation_data: Dict[str, Any]) -> Dict[str, Any]:
        """计算鲁棒性指标"""
        try:
            performance = validation_data['performance_metrics']
            
            robustness_metrics = {
                # 稳定性指标
                "stability_score": self._calculate_stability_score(performance),
                "consistency_score": self._calculate_consistency_score(performance),
                
                # 适应性指标
                "market_adaptability": self._calculate_market_adaptability(performance),
                "volatility_tolerance": self._calculate_volatility_tolerance(performance),
                
                # 风险控制指标
                "risk_control_effectiveness": self._calculate_risk_control_effectiveness(performance),
                "drawdown_resilience": self._calculate_drawdown_resilience(performance),
                
                # 综合评分
                "overall_robustness": 0.0
            }
            
            # 计算综合鲁棒性评分
            robustness_metrics['overall_robustness'] = self._calculate_overall_robustness(
                robustness_metrics
            )
            
            return robustness_metrics
            
        except Exception as e:
            logger.error(f"鲁棒性指标计算失败: {e}")
            return self._default_robustness_metrics()
    
    def _calculate_stability_score(self, performance: Dict[str, Any]) -> float:
        """计算稳定性评分（0-100）"""
        win_rate = performance.get('win_rate', 0)
        average_return = performance.get('average_return', 0)
        
        # 胜率和平均收益的稳定性综合评分
        score = (win_rate * 0.6 + max(average_return, 0) * 0.4) * 100
        
        return min(max(score, 0), 100)
    
    def _calculate_consistency_score(self, performance: Dict[str, Any]) -> float:
        """计算一致性评分（0-100）"""
        # 基于收益波动率的一致性评分
        max_drawdown = performance.get('maximum_drawdown', 0)
        
        # 最大回撤越小，一致性越高
        score = max(0, 100 - max_drawdown * 100)
        
        return min(max(score, 0), 100)
    
    def _calculate_market_adaptability(self, performance: Dict[str, Any]) -> float:
        """计算市场适应性评分（0-100）"""
        win_rate = performance.get('win_rate', 0)
        average_return = performance.get('average_return', 0)
        
        # 综合胜率和平均收益的市场适应性评分
        score = (win_rate * 0.5 + max(average_return, 0) * 0.5) * 100
        
        return min(max(score, 0), 100)
    
    def _calculate_volatility_tolerance(self, performance: Dict[str, Any]) -> float:
        """计算波动容忍度评分（0-100）"""
        max_drawdown = performance.get('maximum_drawdown', 0)
        
        # 波动容忍度与最大回撤成反比
        score = max(0, 100 - max_drawdown * 100)
        
        return min(max(score, 0), 100)
    
    def _calculate_risk_control_effectiveness(self, performance: Dict[str, Any]) -> float:
        """计算风险控制效果评分（0-100）"""
        risk_reward_ratio = performance.get('risk_reward_ratio', 0)
        
        # 风险收益比越高，风险控制效果越好
        score = min(risk_reward_ratio * 50, 100)
        
        return min(max(score, 0), 100)
    
    def _calculate_drawdown_resilience(self, performance: Dict[str, Any]) -> float:
        """计算回撤恢复力评分（0-100）"""
        max_drawdown = performance.get('maximum_drawdown', 0)
        
        # 最大回撤越小，恢复力越强
        score = max(0, 100 - max_drawdown * 100)
        
        return min(max(score, 0), 100)
    
    def _calculate_overall_robustness(self, metrics: Dict[str, Any]) -> float:
        """计算综合鲁棒性评分（0-100）"""
        # 所有鲁棒性指标的平均得分
        scores = [
            metrics['stability_score'],
            metrics['consistency_score'],
            metrics['market_adaptability'],
            metrics['volatility_tolerance'],
            metrics['risk_control_effectiveness'],
            metrics['drawdown_resilience']
        ]
        
        return sum(scores) / len(scores)
    
    def _default_robustness_metrics(self) -> Dict[str, Any]:
        """返回默认的鲁棒性指标"""
        return {
            "stability_score": 50.0,
            "consistency_score": 50.0,
            "market_adaptability": 50.0,
            "volatility_tolerance": 50.0,
            "risk_control_effectiveness": 50.0,
            "drawdown_resilience": 50.0,
            "overall_robustness": 50.0
        }
    
    def generate_robustness_report(self, strategy_name: str = None) -> str:
        """
        生成鲁棒性评估报告
        
        Args:
            strategy_name: 策略名称
            
        Returns:
            格式化的报告字符串
        """
        try:
            evaluation_result = self.evaluate_strategy_robustness(strategy_name)
            
            if evaluation_result['status'] != 'success':
                return f"❌ 策略鲁棒性评估失败: {evaluation_result['message']}"
            
            report = evaluation_result['report']
            
            # 格式化报告
            lines = []
            lines.append("=" * 60)
            lines.append("策略鲁棒性评估报告")
            lines.append("=" * 60)
            lines.append(f"策略名称: {report['strategy_name']}")
            lines.append(f"评估时间: {report['timestamp']}")
            lines.append("")
            
            # 鲁棒性指标
            lines.append("## 鲁棒性指标")
            lines.append(f"稳定性评分: {report['robustness_metrics']['stability_score']:.1f}/100")
            lines.append(f"一致性评分: {report['robustness_metrics']['consistency_score']:.1f}/100")
            lines.append(f"市场适应性: {report['robustness_metrics']['market_adaptability']:.1f}/100")
            lines.append(f"波动容忍度: {report['robustness_metrics']['volatility_tolerance']:.1f}/100")
            lines.append(f"风险控制效果: {report['robustness_metrics']['risk_control_effectiveness']:.1f}/100")
            lines.append(f"回撤恢复力: {report['robustness_metrics']['drawdown_resilience']:.1f}/100")
            lines.append(f"综合鲁棒性: {report['robustness_metrics']['overall_robustness']:.1f}/100")
            lines.append("")
            
            # 策略表现
            lines.append("## 策略表现")
            lines.append(f"胜率: {report['performance_metrics']['win_rate']:.1%}")
            lines.append(f"平均收益: {report['performance_metrics']['average_return']:.2%}")
            lines.append(f"最大回撤: {report['performance_metrics']['maximum_drawdown']:.1%}")
            lines.append(f"风险收益比: {report['performance_metrics']['risk_reward_ratio']:.1f}")
            lines.append("")
            
            # 效果评估
            lines.append("## 效果评估")
            if report['effectiveness_evaluation']['strengths']:
                lines.append("### 优势:")
                for strength in report['effectiveness_evaluation']['strengths']:
                    lines.append(f"  - {strength}")
            
            if report['effectiveness_evaluation']['weaknesses']:
                lines.append("### 劣势:")
                for weakness in report['effectiveness_evaluation']['weaknesses']:
                    lines.append(f"  - {weakness}")
            lines.append("")
            
            # 改进建议
            if report['improvement_suggestions']:
                lines.append("## 改进建议")
                for suggestion in report['improvement_suggestions']:
                    lines.append(f"### {suggestion['priority']}优先级: {suggestion['description']}")
                    if 'action_items' in suggestion:
                        for item in suggestion['action_items']:
                            lines.append(f"  - {item}")
            
            lines.append("")
            lines.append("=" * 60)
            lines.append("评估完成")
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
            logging.FileHandler('logs/robustness_evaluator.log'),
            logging.StreamHandler()
        ]
    )
    
    evaluator = RobustnessEvaluator()
    
    print(evaluator.generate_robustness_report())
