#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
回测数据质量控制系统
负责确保回测数据的质量和一致性
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta
import sqlite3
from pathlib import Path

from skills.xy_inv_tools.modules.core.path_config import DATA_PATH

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class BacktestDataQualityController:
    """回测数据质量控制器"""
    
    def __init__(self):
        """初始化回测数据质量控制器"""
        self.db_path = Path(DATA_PATH) / 'investment_brain.db'
        logger.info("回测数据质量控制器已初始化")
    
    def check_backtest_data_quality(self, strategy_name: str = None) -> Dict[str, Any]:
        """
        检查回测数据质量
        
        Args:
            strategy_name: 策略名称（可选）
            
        Returns:
            数据质量检查结果
        """
        try:
            logger.info("开始检查回测数据质量")
            
            # 获取回测数据
            backtest_data = self._get_backtest_data(strategy_name)
            
            if not backtest_data:
                return {
                    "status": "warning",
                    "message": "无回测数据可检查"
                }
            
            logger.info(f"检查{len(backtest_data)}条回测数据")
            
            # 数据质量检查
            quality_metrics = self._calculate_quality_metrics(backtest_data)
            
            # 检测数据质量问题
            quality_issues = self._detect_quality_issues(backtest_data)
            
            # 生成数据质量报告
            quality_report = {
                "timestamp": datetime.now().isoformat(),
                "strategy_name": strategy_name,
                "data_count": len(backtest_data),
                "quality_metrics": quality_metrics,
                "quality_issues": quality_issues,
                "recommendations": self._generate_recommendations(quality_metrics, quality_issues)
            }
            
            logger.info("回测数据质量检查完成")
            
            return {
                "status": "success",
                "report": quality_report
            }
            
        except Exception as e:
            logger.error(f"回测数据质量检查失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _get_backtest_data(self, strategy_name: str) -> List[Dict[str, Any]]:
        """获取回测数据"""
        try:
            if not self.db_path.exists():
                return []
                
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = 'SELECT * FROM backtest_results WHERE 1=1'
            params = []
            
            if strategy_name and strategy_name != 'all':
                query += ' AND strategy = ?'
                params.append(strategy_name)
                
            query += ' ORDER BY backtest_date DESC'
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            conn.close()
            
            column_names = [desc[0] for desc in cursor.description]
            backtest_data = []
            for row in results:
                backtest_data.append(dict(zip(column_names, row)))
                
            return backtest_data
            
        except Exception as e:
            logger.error(f"获取回测数据失败: {e}")
            return []
    
    def _calculate_quality_metrics(self, backtest_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """计算数据质量指标"""
        try:
            if not backtest_data:
                return self._default_quality_metrics()
                
            df = pd.DataFrame(backtest_data)
            
            metrics = {
                "data_count": len(backtest_data),
                "completeness_score": self._calculate_completeness_score(df),
                "accuracy_score": self._calculate_accuracy_score(df),
                "consistency_score": self._calculate_consistency_score(df),
                "timeliness_score": self._calculate_timeliness_score(df),
                "total_quality_score": 0.0
            }
            
            # 综合质量评分
            metrics['total_quality_score'] = (
                metrics['completeness_score'] * 0.3 +
                metrics['accuracy_score'] * 0.4 +
                metrics['consistency_score'] * 0.2 +
                metrics['timeliness_score'] * 0.1
            )
            
            return metrics
            
        except Exception as e:
            logger.error(f"数据质量指标计算失败: {e}")
            return self._default_quality_metrics()
    
    def _default_quality_metrics(self) -> Dict[str, Any]:
        """返回默认质量指标"""
        return {
            "data_count": 0,
            "completeness_score": 0.0,
            "accuracy_score": 0.0,
            "consistency_score": 0.0,
            "timeliness_score": 0.0,
            "total_quality_score": 0.0
        }
    
    def _calculate_completeness_score(self, df: pd.DataFrame) -> float:
        """计算数据完整性评分（0-100）"""
        # 检查必填字段的完整性
        required_fields = ['total_return', 'max_drawdown', 'win_rate']
        available_fields = [col for col in required_fields if col in df.columns]
        
        completeness_score = (len(available_fields) / len(required_fields)) * 100
        
        # 检查每条记录的字段完整性
        field_completeness = []
        for field in required_fields:
            if field in df.columns:
                non_null_count = df[field].count()
                field_completeness.append(non_null_count / len(df))
        
        field_score = np.mean(field_completeness) if field_completeness else 0
        completeness_score *= field_score
        
        return min(max(completeness_score, 0), 100)
    
    def _calculate_accuracy_score(self, df: pd.DataFrame) -> float:
        """计算数据准确性评分（0-100）"""
        accuracy_score = 100
        
        # 检查数值范围的合理性
        if 'total_return' in df.columns:
            # 收益应在合理范围内
            invalid_returns = df[(df['total_return'] < -1) | (df['total_return'] > 2)]
            if len(invalid_returns) > 0:
                accuracy_score -= (len(invalid_returns) / len(df)) * 50
        
        if 'max_drawdown' in df.columns:
            # 最大回撤应在合理范围内
            invalid_drawdowns = df[(df['max_drawdown'] < 0) | (df['max_drawdown'] > 1)]
            if len(invalid_drawdowns) > 0:
                accuracy_score -= (len(invalid_drawdowns) / len(df)) * 30
        
        if 'win_rate' in df.columns:
            # 胜率应在合理范围内
            invalid_win_rates = df[(df['win_rate'] < 0) | (df['win_rate'] > 1)]
            if len(invalid_win_rates) > 0:
                accuracy_score -= (len(invalid_win_rates) / len(df)) * 20
        
        return max(accuracy_score, 0)
    
    def _calculate_consistency_score(self, df: pd.DataFrame) -> float:
        """计算数据一致性评分（0-100）"""
        consistency_score = 100
        
        # 检查数据分布的一致性
        if 'total_return' in df.columns and len(df) > 1:
            return_std = df['total_return'].std()
            if return_std > 0.2:
                consistency_score -= 30
        
        if 'max_drawdown' in df.columns and len(df) > 1:
            drawdown_std = df['max_drawdown'].std()
            if drawdown_std > 0.1:
                consistency_score -= 20
        
        return max(consistency_score, 0)
    
    def _calculate_timeliness_score(self, df: pd.DataFrame) -> float:
        """计算数据时效性评分（0-100）"""
        timeliness_score = 100
        
        if 'backtest_date' in df.columns:
            # 检查回测日期的新鲜度
            latest_date = pd.to_datetime(df['backtest_date']).max()
            days_old = (datetime.now() - latest_date).days
            
            if days_old > 30:
                timeliness_score -= min(days_old / 30 * 50, 50)
            elif days_old > 7:
                timeliness_score -= min(days_old / 7 * 20, 20)
        
        return max(timeliness_score, 0)
    
    def _detect_quality_issues(self, backtest_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检测数据质量问题"""
        quality_issues = []
        
        df = pd.DataFrame(backtest_data)
        
        # 检查数据量
        if len(df) < 100:
            quality_issues.append({
                "type": "数据量不足",
                "severity": "警告",
                "count": len(df),
                "description": f"回测数据量太少，仅{len(df)}条（建议≥100条）"
            })
        
        # 检查数值异常
        if 'total_return' in df.columns:
            invalid_returns = df[(df['total_return'] < -1) | (df['total_return'] > 2)]
            if len(invalid_returns) > 0:
                quality_issues.append({
                    "type": "异常收益",
                    "severity": "严重",
                    "count": len(invalid_returns),
                    "description": f"发现{len(invalid_returns)}条异常收益记录"
                })
        
        if 'max_drawdown' in df.columns:
            invalid_drawdowns = df[(df['max_drawdown'] < 0) | (df['max_drawdown'] > 1)]
            if len(invalid_drawdowns) > 0:
                quality_issues.append({
                    "type": "异常回撤",
                    "severity": "严重",
                    "count": len(invalid_drawdowns),
                    "description": f"发现{len(invalid_drawdowns)}条异常最大回撤记录"
                })
        
        return quality_issues
    
    def _generate_recommendations(self, quality_metrics: Dict[str, Any], 
                                quality_issues: List[Dict[str, Any]]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if quality_metrics['total_quality_score'] < 60:
            recommendations.append("数据质量较差，建议重新生成回测数据")
        
        if quality_metrics['completeness_score'] < 80:
            recommendations.append("数据完整性较差，检查回测数据生成过程")
        
        if quality_metrics['accuracy_score'] < 80:
            recommendations.append("数据准确性较低，检查回测参数配置")
        
        if quality_metrics['consistency_score'] < 80:
            recommendations.append("数据一致性较差，检查回测环境稳定性")
        
        if quality_metrics['timeliness_score'] < 80:
            recommendations.append("数据时效性较差，建议重新运行回测")
        
        for issue in quality_issues:
            if issue['severity'] == "严重":
                recommendations.append(f"{issue['type']}: 发现{issue['count']}条异常记录")
        
        return recommendations
    
    def tag_backtest_data_quality(self, strategy_name: str = None):
        """
        为回测数据添加质量标识
        
        Args:
            strategy_name: 策略名称（可选）
        """
        try:
            logger.info("开始为回测数据添加质量标识")
            
            quality_result = self.check_backtest_data_quality(strategy_name)
            
            if quality_result['status'] == 'success':
                report = quality_result['report']
                
                # 根据质量评分添加质量标识
                quality_tag = self._determine_quality_tag(report['quality_metrics'])
                
                logger.info(f"回测数据质量标识: {quality_tag}")
                
                # 更新回测数据的质量标识
                self._update_backtest_quality_tags(quality_tag, strategy_name)
                
                logger.info("回测数据质量标识添加完成")
                
                return {
                    "status": "success",
                    "quality_tag": quality_tag,
                    "report": report
                }
            
            return quality_result
            
        except Exception as e:
            logger.error(f"添加质量标识失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _determine_quality_tag(self, quality_metrics: Dict[str, Any]) -> str:
        """根据质量指标确定质量标识"""
        total_score = quality_metrics['total_quality_score']
        
        if total_score >= 90:
            return "AAA"  # 优秀
        elif total_score >= 80:
            return "AA"   # 良好
        elif total_score >= 70:
            return "A"    # 中等
        elif total_score >= 60:
            return "B"    # 合格
        else:
            return "C"    # 不合格
    
    def _update_backtest_quality_tags(self, quality_tag: str, strategy_name: str):
        """更新回测数据的质量标识"""
        try:
            if not self.db_path.exists():
                return
                
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 检查是否有质量标识字段
            cursor.execute('PRAGMA table_info(backtest_results)')
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'quality_tag' not in columns:
                cursor.execute('''
                    ALTER TABLE backtest_results ADD COLUMN quality_tag TEXT
                ''')
            
            # 更新回测数据的质量标识
            if strategy_name and strategy_name != 'all':
                cursor.execute('''
                    UPDATE backtest_results SET quality_tag = ?
                    WHERE strategy = ?
                ''', (quality_tag, strategy_name))
            else:
                cursor.execute('''
                    UPDATE backtest_results SET quality_tag = ?
                ''', (quality_tag,))
            
            conn.commit()
            conn.close()
            
            logger.info("回测数据质量标识已更新")
            
        except Exception as e:
            logger.error(f"更新质量标识失败: {e}")
    
    def generate_quality_report(self, strategy_name: str = None) -> str:
        """
        生成数据质量报告
        
        Args:
            strategy_name: 策略名称
            
        Returns:
            格式化的质量报告
        """
        try:
            quality_result = self.check_backtest_data_quality(strategy_name)
            
            if quality_result['status'] != 'success':
                return f"❌ 数据质量检查失败: {quality_result['message']}"
            
            report = quality_result['report']
            
            lines = []
            lines.append("=" * 60)
            lines.append("回测数据质量检查报告")
            lines.append("=" * 60)
            lines.append(f"策略名称: {report['strategy_name']}")
            lines.append(f"检查时间: {report['timestamp']}")
            lines.append(f"数据条数: {report['data_count']}")
            lines.append("")
            
            # 质量指标
            lines.append("## 数据质量指标")
            lines.append(f"完整性: {report['quality_metrics']['completeness_score']:.1f}")
            lines.append(f"准确性: {report['quality_metrics']['accuracy_score']:.1f}")
            lines.append(f"一致性: {report['quality_metrics']['consistency_score']:.1f}")
            lines.append(f"时效性: {report['quality_metrics']['timeliness_score']:.1f}")
            lines.append(f"综合质量: {report['quality_metrics']['total_quality_score']:.1f}")
            lines.append("")
            
            # 质量问题
            if report['quality_issues']:
                lines.append("## 质量问题")
                for issue in report['quality_issues']:
                    lines.append(f"### {issue['severity']}: {issue['type']}")
                    lines.append(f"数量: {issue['count']}条")
                    lines.append(f"描述: {issue['description']}")
                    lines.append("")
            
            # 改进建议
            if report['recommendations']:
                lines.append("## 改进建议")
                for recommendation in report['recommendations']:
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
            logging.FileHandler('logs/backtest_data_quality.log'),
            logging.StreamHandler()
        ]
    )
    
    quality_controller = BacktestDataQualityController()
    
    print(quality_controller.generate_quality_report())
