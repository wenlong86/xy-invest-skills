#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略验证系统 - StrategyValidator

负责验证策略的效果，统计胜率、收益分析，检测失效模式，并提供改进建议。
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta
import sqlite3
from pathlib import Path
import json

from skills.xy_inv_tools.modules.core.path_config import DATA_PATH

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class StrategyValidator:
    """策略验证器"""
    
    def __init__(self):
        """初始化策略验证器"""
        self.db_path = Path(DATA_PATH) / 'investment_brain.db'
        self.validation_history = []
        logger.info("策略验证器已初始化")
    
    def validate_strategy(self, strategy_name: str = None, 
                        start_date: datetime = None, 
                        end_date: datetime = None) -> Dict[str, Any]:
        """
        验证策略效果
        
        Args:
            strategy_name: 策略名称（可选）
            start_date: 开始日期（可选）
            end_date: 结束日期（可选）
            
        Returns:
            验证结果
        """
        try:
            logger.info(f"开始验证策略: {strategy_name or '所有策略'}")
            
            # 获取策略回测数据
            backtest_data = self._get_backtest_data(strategy_name, start_date, end_date)
            
            if not backtest_data:
                return {"status": "warning", "message": "无回测数据可用"}
                
            # 计算策略表现指标
            performance_metrics = self._calculate_performance_metrics(backtest_data)
            
            # 评估策略效果
            effectiveness_evaluation = self._evaluate_strategy_effectiveness(performance_metrics)
            
            # 检查策略失效模式
            failure_detection = self._detect_failure_patterns(backtest_data)
            
            # 生成改进建议
            improvement_suggestions = self._generate_improvement_suggestions(
                performance_metrics, failure_detection
            )
            
            # 记录验证结果
            validation_result = {
                "timestamp": datetime.now().isoformat(),
                "strategy_name": strategy_name,
                "date_range": {
                    "start": start_date.isoformat() if start_date else "无限制",
                    "end": end_date.isoformat() if end_date else "无限制"
                },
                "performance_metrics": performance_metrics,
                "effectiveness_evaluation": effectiveness_evaluation,
                "failure_detection": failure_detection,
                "improvement_suggestions": improvement_suggestions,
                "data_points": len(backtest_data)
            }
            
            self.validation_history.append(validation_result)
            
            # 保存到数据库
            self._save_validation_result(validation_result)
            
            logger.info(f"策略验证完成，分析了{len(backtest_data)}个数据点")
            
            return {"status": "success", "result": validation_result}
            
        except Exception as e:
            logger.error(f"策略验证失败: {e}")
            return {"status": "error", "error": str(e)}
    
    def _get_backtest_data(self, strategy_name: str, start_date: datetime, 
                         end_date: datetime) -> List[Dict[str, Any]]:
        """获取策略回测数据"""
        try:
            if not self.db_path.exists():
                logger.warning("数据库文件不存在")
                return []
                
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 构建查询条件
            query = 'SELECT * FROM backtest_results WHERE 1=1'
            params = []
            
            if strategy_name and strategy_name != 'all':
                query += ' AND strategy = ?'
                params.append(strategy_name)
                
            if start_date:
                query += ' AND backtest_date >= ?'
                params.append(start_date.isoformat())
                
            if end_date:
                query += ' AND backtest_date <= ?'
                params.append(end_date.isoformat())
                
            query += ' ORDER BY backtest_date DESC'
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            conn.close()
            
            # 转换为字典格式
            column_names = [desc[0] for desc in cursor.description]
            backtest_data = []
            for row in results:
                backtest_data.append(dict(zip(column_names, row)))
                
            return backtest_data
            
        except Exception as e:
            logger.error(f"获取回测数据失败: {e}")
            return []
    
    def _calculate_performance_metrics(self, backtest_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """计算策略表现指标"""
        try:
            if not backtest_data:
                return {}
                
            # 转换为DataFrame以便计算
            df = pd.DataFrame(backtest_data)
            
            # 基本统计指标
            win_rate = self._calculate_win_rate(df)
            average_return = self._calculate_average_return(df)
            maximum_drawdown = self._calculate_maximum_drawdown(df)
            risk_reward_ratio = self._calculate_risk_reward_ratio(df)
            sharpe_ratio = self._calculate_sharpe_ratio(df)
            sortino_ratio = self._calculate_sortino_ratio(df)
            
            return {
                'win_rate': win_rate,
                'average_return': average_return,
                'maximum_drawdown': maximum_drawdown,
                'risk_reward_ratio': risk_reward_ratio,
                'sharpe_ratio': sharpe_ratio,
                'sortino_ratio': sortino_ratio,
                'total_trades': len(df)
            }
            
        except Exception as e:
            logger.error(f"策略表现指标计算失败: {e}")
            return {}
    
    def _calculate_win_rate(self, df: pd.DataFrame) -> float:
        """计算胜率"""
        try:
            win_trades = df[df['total_return'] > 0]
            return len(win_trades) / len(df) if len(df) > 0 else 0
            
        except Exception as e:
            logger.error(f"胜率计算失败: {e}")
            return 0.0
    
    def _calculate_average_return(self, df: pd.DataFrame) -> float:
        """计算平均收益"""
        try:
            return df['total_return'].mean() if len(df) > 0 else 0.0
            
        except Exception as e:
            logger.error(f"平均收益计算失败: {e}")
            return 0.0
    
    def _calculate_maximum_drawdown(self, df: pd.DataFrame) -> float:
        """计算最大回撤"""
        try:
            # 最大回撤应该从回测数据的 max_drawdown 列获取
            if 'max_drawdown' in df.columns:
                # 取所有回测记录中的最大回撤值
                max_drawdown = df['max_drawdown'].max()
                # 确保值在合理范围内 (0-100%)
                return min(max_drawdown, 1.0)  # 转换为小数形式
            else:
                logger.warning("回测数据中没有最大回撤列，使用替代计算方法")
                
                # 如果没有单独的最大回撤列，使用累计利润方法（但这可能不准确）
                if 'cumulative_profit' in df.columns:
                    cumulative_profit = df['cumulative_profit']
                else:
                    # 计算累计利润
                    cumulative_profit = df['total_return'].cumsum()
                    
                peak = cumulative_profit.expanding().max()
                drawdown = (peak - cumulative_profit) / peak
                result = drawdown.max() if len(drawdown) > 0 else 0.0
                # 确保结果在合理范围内
                return min(result, 1.0)
                
        except Exception as e:
            logger.error(f"最大回撤计算失败: {e}")
            return 0.0
    
    def _calculate_risk_reward_ratio(self, df: pd.DataFrame) -> float:
        """计算风险收益比"""
        try:
            win_profits = df[df['total_return'] > 0]['total_return']
            loss_profits = df[df['total_return'] < 0]['total_return'].abs()
            
            average_win = win_profits.mean() if len(win_profits) > 0 else 0
            average_loss = loss_profits.mean() if len(loss_profits) > 0 else 0
            
            return average_win / average_loss if average_loss > 0 else 0.0
            
        except Exception as e:
            logger.error(f"风险收益比计算失败: {e}")
            return 0.0
    
    def _calculate_sharpe_ratio(self, df: pd.DataFrame) -> float:
        """计算夏普比率"""
        try:
            returns = df['total_return']
            average_return = returns.mean()
            return_std = returns.std()
            
            return average_return / return_std if return_std > 0 else 0.0
            
        except Exception as e:
            logger.error(f"夏普比率计算失败: {e}")
            return 0.0
    
    def _calculate_sortino_ratio(self, df: pd.DataFrame) -> float:
        """计算索提诺比率"""
        try:
            returns = df['total_return']
            average_return = returns.mean()
            negative_returns = returns[returns < 0]
            negative_std = negative_returns.std()
            
            return average_return / negative_std if negative_std > 0 else 0.0
            
        except Exception as e:
            logger.error(f"索提诺比率计算失败: {e}")
            return 0.0
    
    def _evaluate_strategy_effectiveness(self, performance_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """评估策略效果"""
        try:
            evaluation = {
                "overall_rating": self._calculate_overall_rating(performance_metrics),
                "strengths": [],
                "weaknesses": []
            }
            
            # 检查各个指标
            if performance_metrics.get('win_rate', 0) > 0.6:
                evaluation['strengths'].append("胜率较高，达到{:.1%}".format(performance_metrics['win_rate']))
            elif performance_metrics.get('win_rate', 0) < 0.5:
                evaluation['weaknesses'].append("胜率较低，仅为{:.1%}".format(performance_metrics['win_rate']))
                
            if performance_metrics.get('average_return', 0) > 0.01:
                evaluation['strengths'].append("平均收益较高，达到{:.1%}".format(performance_metrics['average_return']))
            elif performance_metrics.get('average_return', 0) < 0:
                evaluation['weaknesses'].append("平均收益为负，策略亏损")
                
            if performance_metrics.get('maximum_drawdown', 0) < 0.15:
                evaluation['strengths'].append("最大回撤控制良好，为{:.1%}".format(performance_metrics['maximum_drawdown']))
            elif performance_metrics.get('maximum_drawdown', 0) > 0.25:
                evaluation['weaknesses'].append("最大回撤较大，达到{:.1%}".format(performance_metrics['maximum_drawdown']))
                
            if performance_metrics.get('risk_reward_ratio', 0) > 2.0:
                evaluation['strengths'].append("风险收益比良好，达到{:.1f}".format(performance_metrics['risk_reward_ratio']))
            elif performance_metrics.get('risk_reward_ratio', 0) < 1.0:
                evaluation['weaknesses'].append("风险收益比不佳，仅为{:.1f}".format(performance_metrics['risk_reward_ratio']))
                
            return evaluation
            
        except Exception as e:
            logger.error(f"策略效果评估失败: {e}")
            return {"overall_rating": 0.0, "strengths": [], "weaknesses": []}
    
    def _calculate_overall_rating(self, performance_metrics: Dict[str, Any]) -> float:
        """计算综合评分（0-100分）"""
        try:
            score = 0.0
            
            # 胜率 (30%)
            win_rate = performance_metrics.get('win_rate', 0)
            score += max(0, min(win_rate * 30, 30))
            
            # 平均收益 (20%)
            average_return = performance_metrics.get('average_return', 0)
            score += max(0, min(average_return * 100 * 20, 20))
            
            # 最大回撤 (25%)
            max_drawdown = performance_metrics.get('maximum_drawdown', 0)
            drawdown_score = max(0, 25 - (max_drawdown * 100))
            score += min(drawdown_score, 25)
            
            # 风险收益比 (25%)
            risk_reward = performance_metrics.get('risk_reward_ratio', 0)
            score += max(0, min(risk_reward * 12.5, 25))
            
            return min(score, 100)
            
        except Exception as e:
            logger.error(f"综合评分计算失败: {e}")
            return 0.0
    
    def _detect_failure_patterns(self, backtest_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """检测策略失效模式"""
        try:
            failure_patterns = []
            
            # 检测连续亏损模式
            consecutive_loss_patterns = self._detect_consecutive_losses(backtest_data)
            failure_patterns.extend(consecutive_loss_patterns)
            
            # 检测收益下降模式
            return_decline_patterns = self._detect_return_decline(backtest_data)
            failure_patterns.extend(return_decline_patterns)
            
            # 检测波动率异常
            volatility_anomaly_patterns = self._detect_volatility_anomalies(backtest_data)
            failure_patterns.extend(volatility_anomaly_patterns)
            
            return {
                'patterns': failure_patterns,
                'count': len(failure_patterns),
                'severity': self._calculate_pattern_severity(failure_patterns)
            }
            
        except Exception as e:
            logger.error(f"失效模式检测失败: {e}")
            return {'patterns': [], 'count': 0, 'severity': '低'}
    
    def _detect_consecutive_losses(self, backtest_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测连续亏损模式"""
        try:
            patterns = []
            consecutive_loss_count = 0
            max_consecutive_losses = 0
            
            for trade in backtest_data:
                if trade['total_return'] < 0:
                    consecutive_loss_count += 1
                    if consecutive_loss_count > max_consecutive_losses:
                        max_consecutive_losses = consecutive_loss_count
                else:
                    consecutive_loss_count = 0
                    
            if max_consecutive_losses >= 4:
                patterns.append({
                    'type': '连续亏损',
                    'description': f'连续{max_consecutive_losses}次亏损',
                    'severity': min(max_consecutive_losses / 4, 1)
                })
                
            return patterns
            
        except Exception as e:
            logger.error(f"连续亏损模式检测失败: {e}")
            return []
    
    def _detect_return_decline(self, backtest_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测收益下降模式"""
        try:
            patterns = []
            
            # 按时间分组计算平均收益
            if len(backtest_data) >= 20:
                # 简单的收益下降检测
                recent_profits = [trade['total_return'] for trade in backtest_data[-10:]]
                older_profits = [trade['total_return'] for trade in backtest_data[-20:-10]]
                
                recent_avg = np.mean(recent_profits)
                older_avg = np.mean(older_profits)
                
                if recent_avg < older_avg * 0.5:
                    patterns.append({
                        'type': '收益下降',
                        'description': f'最近收益下降{100 - (recent_avg / older_avg) * 100:.0f}%',
                        'severity': 0.7
                    })
                    
            return patterns
            
        except Exception as e:
            logger.error(f"收益下降模式检测失败: {e}")
            return []
    
    def _detect_volatility_anomalies(self, backtest_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测波动率异常"""
        try:
            patterns = []
            
            if len(backtest_data) >= 10:
                profits = [trade['total_return'] for trade in backtest_data]
                profit_std = np.std(profits)
                
                # 检测异常高的波动率
                if profit_std > 0.02:
                    patterns.append({
                        'type': '波动率异常',
                        'description': f'收益波动率异常高，标准差为{profit_std:.2%}',
                        'severity': min(profit_std / 0.02, 1)
                    })
                    
            return patterns
            
        except Exception as e:
            logger.error(f"波动率异常检测失败: {e}")
            return []
    
    def _calculate_pattern_severity(self, patterns: List[Dict[str, Any]]) -> str:
        """计算模式严重程度"""
        if not patterns:
            return '低'
            
        average_severity = np.mean([pattern['severity'] for pattern in patterns])
        
        if average_severity < 0.3:
            return '低'
        elif average_severity < 0.6:
            return '中'
        elif average_severity < 0.8:
            return '高'
        else:
            return '严重'
    
    def _generate_improvement_suggestions(self, performance_metrics: Dict[str, Any], 
                                       failure_detection: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成改进建议"""
        try:
            suggestions = []
            
            # 基于策略表现的建议
            if performance_metrics.get('win_rate', 0) < 0.5:
                suggestions.append({
                    'priority': '高',
                    'type': '策略优化',
                    'description': '策略胜率较低，建议优化入场条件，提高选股标准',
                    'action_items': [
                        '优化技术指标参数',
                        '改进入场时机判断',
                        '增强趋势确认条件'
                    ]
                })
                
            if performance_metrics.get('average_return', 0) < 0:
                suggestions.append({
                    'priority': '高',
                    'type': '风险控制',
                    'description': '策略平均收益为负，建议加强风险控制，调整止盈止损条件',
                    'action_items': [
                        '优化止损比例',
                        '调整止盈目标',
                        '加强仓位管理'
                    ]
                })
                
            if performance_metrics.get('maximum_drawdown', 0) > 0.25:
                suggestions.append({
                    'priority': '中',
                    'type': '风险控制',
                    'description': '最大回撤较大，建议优化风险控制策略',
                    'action_items': [
                        '降低单一持仓比例',
                        '优化止损策略',
                        '加强资金管理'
                    ]
                })
                
            if performance_metrics.get('risk_reward_ratio', 0) < 1.0:
                suggestions.append({
                    'priority': '中',
                    'type': '风险收益优化',
                    'description': '风险收益比不佳，建议优化收益与风险的平衡',
                    'action_items': [
                        '调整止盈目标',
                        '优化止损策略',
                        '改善仓位分配'
                    ]
                })
                
            # 基于失效模式的建议
            for pattern in failure_detection.get('patterns', []):
                if pattern['type'] == '连续亏损':
                    suggestions.append({
                        'priority': '高',
                        'type': '风险管理',
                        'description': pattern['description'] + '，建议加强风险管理',
                        'action_items': [
                            '添加连续亏损停止机制',
                            '优化策略参数',
                            '加强市场环境判断'
                        ]
                    })
                    
                elif pattern['type'] == '收益下降':
                    suggestions.append({
                        'priority': '中',
                        'type': '策略优化',
                        'description': pattern['description'] + '，建议优化策略参数',
                        'action_items': [
                            '重新评估策略参数',
                            '检查市场环境变化',
                            '优化策略逻辑'
                        ]
                    })
                    
            return suggestions
            
        except Exception as e:
            logger.error(f"改进建议生成失败: {e}")
            return []
    
    def _save_validation_result(self, validation_result: Dict[str, Any]):
        """保存验证结果到数据库"""
        try:
            if not self.db_path.exists():
                logger.warning("数据库文件不存在，无法保存验证结果")
                return
                
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 检查策略验证结果表是否存在
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS strategy_validation_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_name TEXT,
                    win_rate REAL,
                    average_return REAL,
                    maximum_drawdown REAL,
                    risk_reward_ratio REAL,
                    overall_rating REAL,
                    validation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    details TEXT
                )
            ''')
            
            # 插入验证结果
            cursor.execute('''
                INSERT INTO strategy_validation_results 
                (strategy_name, win_rate, average_return, maximum_drawdown, 
                 risk_reward_ratio, overall_rating, details)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                validation_result['strategy_name'],
                validation_result['performance_metrics'].get('win_rate', 0),
                validation_result['performance_metrics'].get('average_return', 0),
                validation_result['performance_metrics'].get('maximum_drawdown', 0),
                validation_result['performance_metrics'].get('risk_reward_ratio', 0),
                validation_result['effectiveness_evaluation']['overall_rating'],
                json.dumps(validation_result, ensure_ascii=False, default=str)
            ))
            
            conn.commit()
            conn.close()
            
            logger.info("策略验证结果已保存到数据库")
            
        except Exception as e:
            logger.error(f"保存验证结果失败: {e}")
    
    def get_validation_history(self, strategy_name: str = None, 
                             start_date: datetime = None, 
                             end_date: datetime = None) -> List[Dict[str, Any]]:
        """获取验证历史记录"""
        try:
            history = self.validation_history
            
            # 根据策略名称过滤
            if strategy_name:
                history = [h for h in history if h['strategy_name'] == strategy_name]
                
            # 根据日期范围过滤
            if start_date:
                history = [h for h in history if datetime.fromisoformat(h['timestamp']) >= start_date]
                
            if end_date:
                history = [h for h in history if datetime.fromisoformat(h['timestamp']) <= end_date]
                
            return history
            
        except Exception as e:
            logger.error(f"获取验证历史失败: {e}")
            return []
    
    def run_batch_validation(self, strategy_names: List[str] = None, 
                           start_date: datetime = None, 
                           end_date: datetime = None) -> List[Dict[str, Any]]:
        """批量验证策略"""
        try:
            results = []
            
            # 获取需要验证的策略列表
            if strategy_names is None:
                strategy_names = self._get_available_strategies()
                
            for strategy_name in strategy_names:
                logger.info(f"验证策略: {strategy_name}")
                
                result = self.validate_strategy(
                    strategy_name, start_date, end_date
                )
                
                results.append(result)
                
                # 避免频繁操作，短暂延迟
                import time
                time.sleep(0.1)
                
            logger.info(f"批量验证完成，共验证了{len(results)}个策略")
            
            return results
            
        except Exception as e:
            logger.error(f"批量验证失败: {e}")
            return []
    
    def _get_available_strategies(self) -> List[str]:
        """获取可用策略列表"""
        try:
            if not self.db_path.exists():
                return []
                
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT DISTINCT strategy FROM backtest_results
            ''')
            
            results = cursor.fetchall()
            
            conn.close()
            
            return [row[0] for row in results]
            
        except Exception as e:
            logger.error(f"获取策略列表失败: {e}")
            return []
    
    def save_validation_report(self, validation_result: Dict[str, Any], filename: str = None) -> bool:
        """保存验证报告"""
        try:
            if filename is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                strategy_name = validation_result['strategy_name'] or 'all'
                filename = f'validation_report_{strategy_name}_{timestamp}.json'
                
            data_path = Path('data/')
            if not data_path.exists():
                data_path.mkdir()
                
            with open(data_path / filename, 'w', encoding='utf-8') as f:
                json.dump(validation_result, f, ensure_ascii=False, indent=2, default=str)
                
            logger.info(f"策略验证报告已保存: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"验证报告保存失败: {e}")
            return False
    
    def load_validation_report(self, filename: str) -> Dict[str, Any]:
        """加载验证报告"""
        try:
            file_path = Path('data/') / filename
            
            if not file_path.exists():
                logger.warning(f"验证报告文件不存在: {filename}")
                return {}
                
            with open(file_path, 'r', encoding='utf-8') as f:
                report_data = json.load(f)
                
            logger.info(f"策略验证报告已加载: {filename}")
            return report_data
            
        except Exception as e:
            logger.error(f"验证报告加载失败: {e}")
            return {}
    
    def generate_performance_comparison(self, strategy_names: List[str]) -> Dict[str, Any]:
        """生成策略性能对比"""
        try:
            comparisons = {}
            
            for strategy_name in strategy_names:
                strategy_results = []
                
                # 获取策略的所有验证结果
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM strategy_validation_results 
                    WHERE strategy_name = ? 
                    ORDER BY validation_date DESC
                ''', (strategy_name,))
                
                strategy_results = cursor.fetchall()
                conn.close()
                
                if strategy_results:
                    comparisons[strategy_name] = {
                        'latest_win_rate': strategy_results[0][2],
                        'latest_return': strategy_results[0][3],
                        'max_win_rate': max(row[2] for row in strategy_results),
                        'min_drawdown': min(row[4] for row in strategy_results),
                        'validation_count': len(strategy_results)
                    }
                    
            return {
                'strategies': comparisons,
                'comparison_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"性能对比生成失败: {e}")
            return {'strategies': {}, 'comparison_date': datetime.now().isoformat()}


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/strategy_validator.log'),
            logging.StreamHandler()
        ]
    )
    
    # 初始化策略验证器
    validator = StrategyValidator()
    
    # 获取可用策略列表
    strategies = validator._get_available_strategies()
    print(f"可用策略: {strategies}")
    
    if strategies:
        # 验证第一个策略
        print(f"\n验证策略: {strategies[0]}")
        result = validator.validate_strategy(strategies[0])
        
        if result['status'] == 'success':
            validation_data = result['result']
            
            # 打印主要指标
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
    else:
        print("无策略数据可验证")
