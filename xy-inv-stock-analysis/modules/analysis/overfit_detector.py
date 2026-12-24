#!/usr/bin/env python3
"""
向阳投资大脑 — 过拟合检测器
回测"测谎仪"，检测策略是否过度拟合历史数据

核心算法：
1. 参数敏感度：最优值的收益 / 所有参数平均收益
   - > 3.0 = 高度敏感，大概率过拟合
2. 夏普衰减率：max(0, 1 - (os_sharpe / is_sharpe))
   - 衰减 > 50% = 严重过拟合信号
3. 交易次数/参数比：num_trades / max(1, num_parameters * 3)
   - < 5 = 参数太多，交易太少 = 曲线拟合

风险评分机制：
- 参数敏感度 > 3.0: +30分
- 夏普衰减 > 60%: +35分
- 交易/参数比 < 5: +20分
- 最大回撤在末尾: +15分
"""

import os
import sys
import json
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('OverfitDetector')


@dataclass
class OverfitResult:
    """过拟合检测结果数据结构"""
    overfit_risk_score: float
    risk_level: str
    parameter_sensitivity: float
    sharpe_decay: float
    trade_param_ratio: float
    is_overfit: bool
    warnings: List[str]


class OverfitDetector:
    """
    过拟合检测器
    
    功能：
    1. 检测回测是否过拟合
    2. 评估参数敏感性
    3. 提供过拟合风险评分
    """
    
    def __init__(self):
        self.risk_thresholds = {
            'parameter_sensitivity': 3.0,  # 参数敏感度阈值
            'sharpe_decay': 0.6,           # 夏普衰减率阈值
            'trade_param_ratio': 5,        # 交易/参数比阈值
        }
    
    def detect_overfit(self, backtest_result: Dict) -> Dict:
        """
        检测过拟合
        
        Args:
            backtest_result: 回测结果
            {
                'total_return': float,           # 总收益率
                'sharpe_ratio': float,           # 夏普比率
                'max_drawdown': float,           # 最大回撤
                'num_trades': int,               # 交易次数
                'win_rate': float,               # 胜率
                'avg_return': float,             # 平均收益率
                'returns': List[float],          # 收益率序列
                'max_dd_position': float,        # 最大回撤位置（0-1）
                'num_parameters': int,           # 参数数量
                'all_parameter_returns': List[float],  # 所有参数组合的收益率
                'out_sample_sharpe': float,      # 样本外夏普比率（可选）
            }
        
        Returns:
            {
                'is_overfit': bool,              # 是否过拟合
                'risk_score': float,             # 风险评分（0-100）
                'risk_level': str,               # 风险等级
                'warnings': List[str],           # 警告信息
                'details': Dict,                 # 详细指标
            }
        """
        logger.info("开始过拟合检测")
        
        risk_score = 0
        warnings = []
        details = {}
        
        # 1. 参数敏感度检测
        if 'all_parameter_returns' in backtest_result and backtest_result['all_parameter_returns']:
            best_return = backtest_result.get('total_return', 0)
            all_returns = backtest_result['all_parameter_returns']
            avg_return = np.mean(all_returns)
            
            if avg_return != 0:
                sensitivity = abs(best_return / avg_return)
            else:
                sensitivity = 0
            
            details['parameter_sensitivity'] = sensitivity
            
            if sensitivity > self.risk_thresholds['parameter_sensitivity']:
                risk_score += 30
                warnings.append(f"⚠️ 参数敏感度过高: {sensitivity:.2f} (阈值: {self.risk_thresholds['parameter_sensitivity']})")
            else:
                logger.info(f"✅ 参数敏感度正常: {sensitivity:.2f}")
        
        # 2. 夏普衰减率检测
        if 'out_sample_sharpe' in backtest_result and backtest_result['out_sample_sharpe'] is not None:
            is_sharpe = backtest_result.get('sharpe_ratio', 0)
            os_sharpe = backtest_result['out_sample_sharpe']
            
            if is_sharpe > 0:
                decay = max(0, 1 - (os_sharpe / is_sharpe))
            else:
                decay = 0
            
            details['sharpe_decay'] = decay
            
            if decay > self.risk_thresholds['sharpe_decay']:
                risk_score += 35
                warnings.append(f"⚠️ 夏普衰减率过高: {decay:.1%} (阈值: {self.risk_thresholds['sharpe_decay']:.1%})")
            else:
                logger.info(f"✅ 夏普衰减率正常: {decay:.1%}")
        
        # 3. 交易次数/参数比检测
        if 'num_trades' in backtest_result and 'num_parameters' in backtest_result:
            num_trades = backtest_result['num_trades']
            num_parameters = backtest_result['num_parameters']
            
            ratio = num_trades / max(1, num_parameters * 3)
            details['trade_param_ratio'] = ratio
            
            if ratio < self.risk_thresholds['trade_param_ratio']:
                risk_score += 20
                warnings.append(f"⚠️ 交易次数/参数比过低: {ratio:.1f} (阈值: {self.risk_thresholds['trade_param_ratio']})")
            else:
                logger.info(f"✅ 交易次数/参数比正常: {ratio:.1f}")
        
        # 4. 最大回撤位置检测
        if 'max_dd_position' in backtest_result:
            dd_position = backtest_result['max_dd_position']
            details['max_dd_position'] = dd_position
            
            # 最大回撤在末尾（接近1.0）可能表示策略失效
            if dd_position > 0.8:
                risk_score += 15
                warnings.append(f"⚠️ 最大回撤出现在回测末期: 位置{dd_position:.1%}")
        
        # 确定风险等级
        if risk_score >= 60:
            risk_level = "🔴 高风险"
            is_overfit = True
        elif risk_score >= 30:
            risk_level = "🟡 中风险"
            is_overfit = False
        else:
            risk_level = "🟢 低风险"
            is_overfit = False
        
        return {
            'is_overfit': is_overfit,
            'risk_score': risk_score,
            'risk_level': risk_level,
            'warnings': warnings,
            'details': details,
            'update_time': datetime.now().isoformat()
        }
    
    def analyze_parameter_stability(self, all_results: List[Dict]) -> Dict:
        """
        分析参数稳定性
        
        Args:
            all_results: 所有参数组合的回测结果
            [
                {'params': {...}, 'total_return': 0.5, 'sharpe_ratio': 2.1},
                ...
            ]
        
        Returns:
            {
                'stability_score': float,        # 稳定性评分（0-100）
                'return_std': float,             # 收益率标准差
                'win_rate_range': Tuple,         # 胜率范围
                'best_params': Dict,             # 最佳参数
                'recommendation': str,           # 建议
            }
        """
        if not all_results:
            return {'stability_score': 0, 'recommendation': '无数据'}
        
        # 提取关键指标
        returns = [r.get('total_return', 0) for r in all_results]
        sharpes = [r.get('sharpe_ratio', 0) for r in all_results]
        win_rates = [r.get('win_rate', 0) for r in all_results]
        
        # 计算稳定性
        return_std = np.std(returns)
        return_range = max(returns) - min(returns)
        
        # 稳定性评分：标准差越小，评分越高
        if return_std > 0:
            stability_score = max(0, 100 - return_std * 100)
        else:
            stability_score = 100
        
        # 找到最佳参数
        best_idx = np.argmax(returns)
        best_result = all_results[best_idx]
        best_params = best_result.get('params', {})
        
        # 生成建议
        if stability_score >= 80:
            recommendation = "✅ 参数稳定性优秀，策略可信度高"
        elif stability_score >= 60:
            recommendation = "⚠️ 参数稳定性一般，建议进一步验证"
        else:
            recommendation = "❌ 参数稳定性差，策略可能过拟合"
        
        return {
            'stability_score': stability_score,
            'return_std': return_std,
            'return_range': return_range,
            'win_rate_range': (min(win_rates), max(win_rates)),
            'best_params': best_params,
            'best_return': max(returns),
            'recommendation': recommendation,
            'update_time': datetime.now().isoformat()
        }
    
    def generate_report(self, backtest_result: Dict, all_results: Optional[List[Dict]] = None) -> str:
        """生成过拟合检测报告"""
        logger.info("生成过拟合检测报告")
        
        # 检测过拟合
        overfit_result = self.detect_overfit(backtest_result)
        
        # 分析参数稳定性
        stability_result = None
        if all_results:
            stability_result = self.analyze_parameter_stability(all_results)
        
        # 生成报告
        lines = []
        lines.append("=" * 60)
        lines.append("🔍 过拟合检测报告")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 60)
        
        # 回测基本信息
        lines.append(f"\n📊 回测基本信息:")
        lines.append(f"  总收益率: {backtest_result.get('total_return', 0):.2%}")
        lines.append(f"  夏普比率: {backtest_result.get('sharpe_ratio', 0):.2f}")
        lines.append(f"  最大回撤: {backtest_result.get('max_drawdown', 0):.2%}")
        lines.append(f"  交易次数: {backtest_result.get('num_trades', 0)}")
        lines.append(f"  胜率: {backtest_result.get('win_rate', 0):.1%}")
        
        # 过拟合风险
        lines.append(f"\n🎯 过拟合风险评估:")
        lines.append(f"  {overfit_result['risk_level']} (评分: {overfit_result['risk_score']}分)")
        lines.append(f"  是否过拟合: {'是' if overfit_result['is_overfit'] else '否'}")
        
        # 详细指标
        if overfit_result['details']:
            lines.append(f"\n📈 详细指标:")
            for key, value in overfit_result['details'].items():
                if isinstance(value, float):
                    lines.append(f"  {key}: {value:.2f}")
                else:
                    lines.append(f"  {key}: {value}")
        
        # 警告信息
        if overfit_result['warnings']:
            lines.append(f"\n⚠️  风险警告:")
            for warning in overfit_result['warnings']:
                lines.append(f"  {warning}")
        
        # 参数稳定性
        if stability_result:
            lines.append(f"\n🔬 参数稳定性分析:")
            lines.append(f"  稳定性评分: {stability_result['stability_score']:.1f}分")
            lines.append(f"  收益率标准差: {stability_result['return_std']:.2%}")
            lines.append(f"  最佳收益率: {stability_result['best_return']:.2%}")
            lines.append(f"  建议: {stability_result['recommendation']}")
        
        # 总结
        lines.append(f"\n💡 总结:")
        if overfit_result['is_overfit']:
            lines.append("  ❌ 策略可能过拟合历史数据，建议谨慎使用")
            lines.append("  建议: 使用样本外数据验证，或简化参数")
        elif overfit_result['risk_score'] >= 30:
            lines.append("  ⚠️  策略存在一定过拟合风险，建议进一步验证")
            lines.append("  建议: 增加样本外测试，或减少参数数量")
        else:
            lines.append("  ✅ 策略过拟合风险较低，可以谨慎使用")
            lines.append("  建议: 持续监控实盘表现，及时调整")
        
        lines.append("\n" + "=" * 60)
        
        return "\n".join(lines)


def main():
    """测试过拟合检测器"""
    print("🌻 向阳投资大脑 — 过拟合检测器测试")
    print("=" * 60)
    
    # 构造测试数据
    test_backtest = {
        'total_return': 0.45,
        'sharpe_ratio': 2.5,
        'max_drawdown': -0.15,
        'num_trades': 120,
        'win_rate': 0.65,
        'avg_return': 0.03,
        'returns': [0.02, -0.01, 0.03, 0.02, -0.02] * 24,
        'max_dd_position': 0.6,
        'num_parameters': 5,
        'all_parameter_returns': [0.45, 0.42, 0.38, 0.40, 0.43],
        'out_sample_sharpe': 2.0,
    }
    
    # 构造所有参数组合的结果
    all_results = [
        {'params': {'ma_short': 5, 'ma_long': 20}, 'total_return': 0.45, 'sharpe_ratio': 2.5, 'win_rate': 0.65},
        {'params': {'ma_short': 10, 'ma_long': 30}, 'total_return': 0.42, 'sharpe_ratio': 2.3, 'win_rate': 0.62},
        {'params': {'ma_short': 5, 'ma_long': 30}, 'total_return': 0.38, 'sharpe_ratio': 2.0, 'win_rate': 0.60},
    ]
    
    # 创建检测器
    detector = OverfitDetector()
    
    # 生成报告
    report = detector.generate_report(test_backtest, all_results)
    print(report)
    
    print("\n✅ 过拟合检测器测试完成")


if __name__ == "__main__":
    main()


# ========================================
# 兼容性别名和包装类
# ========================================

class BacktestOverfitDetector:
    """
    回测过拟合检测器（适配器类）
    
    为回测引擎V3提供兼容的接口
    """
    
    def __init__(self):
        self.detector = OverfitDetector()
    
    def analyze(self, param_grid_results: List[Dict], in_sample_returns: np.ndarray,
                out_sample_returns: np.ndarray, num_parameters: int,
                num_trades: int) -> OverfitResult:
        """
        分析过拟合风险
        
        Args:
            param_grid_results: 参数网格回测结果
            in_sample_returns: 样本内收益率序列
            out_sample_returns: 样本外收益率序列
            num_parameters: 参数数量
            num_trades: 交易次数
        
        Returns:
            OverfitResult: 过拟合检测结果
        """
        # 计算样本内夏普比率
        if len(in_sample_returns) > 0 and np.std(in_sample_returns) > 0:
            is_sharpe = np.mean(in_sample_returns) / np.std(in_sample_returns) * np.sqrt(252)
        else:
            is_sharpe = 0
        
        # 计算样本外夏普比率
        if len(out_sample_returns) > 0 and np.std(out_sample_returns) > 0:
            os_sharpe = np.mean(out_sample_returns) / np.std(out_sample_returns) * np.sqrt(252)
        else:
            os_sharpe = 0
        
        # 计算参数敏感度
        if param_grid_results and len(param_grid_results) > 1:
            returns = [r.get('return', 0) for r in param_grid_results]
            best_return = max(returns)
            avg_return = np.mean(returns)
            
            if avg_return != 0:
                parameter_sensitivity = abs(best_return / avg_return)
            else:
                parameter_sensitivity = 1.0
        else:
            parameter_sensitivity = 1.0
        
        # 计算夏普衰减率
        if is_sharpe > 0:
            sharpe_decay = max(0, 1 - (os_sharpe / is_sharpe))
        else:
            sharpe_decay = 0
        
        # 计算交易次数/参数比
        trade_param_ratio = num_trades / max(1, num_parameters * 3)
        
        # 计算风险评分
        risk_score = 0
        warnings = []
        
        if parameter_sensitivity > 3.0:
            risk_score += 30
            warnings.append(f"参数敏感度过高: {parameter_sensitivity:.2f}")
        
        if sharpe_decay > 0.6:
            risk_score += 35
            warnings.append(f"夏普衰减率过高: {sharpe_decay:.1%}")
        
        if trade_param_ratio < 5:
            risk_score += 20
            warnings.append(f"交易次数/参数比过低: {trade_param_ratio:.1f}")
        
        # 确定风险等级
        if risk_score >= 60:
            risk_level = "高风险"
            is_overfit = True
        elif risk_score >= 30:
            risk_level = "中风险"
            is_overfit = False
        else:
            risk_level = "低风险"
            is_overfit = False
        
        return OverfitResult(
            overfit_risk_score=risk_score,
            risk_level=risk_level,
            parameter_sensitivity=parameter_sensitivity,
            sharpe_decay=sharpe_decay,
            trade_param_ratio=trade_param_ratio,
            is_overfit=is_overfit,
            warnings=warnings
        )
