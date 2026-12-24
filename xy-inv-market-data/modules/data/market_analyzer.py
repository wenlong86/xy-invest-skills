#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
市场数据分析模块 - MarketAnalyzer

负责分析市场数据，识别趋势、模式和异常，为策略学习系统提供支持。
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta
import json
from pathlib import Path
from scipy import stats

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class MarketAnalyzer:
    """市场数据分析器"""
    
    def __init__(self):
        """初始化市场分析器"""
        self.data_path = Path('data/')
        self.analysis_history = []
        logger.info("市场数据分析器已初始化")
    
    def analyze_market_data(self, market_data: pd.DataFrame, timeframe: str = '1d') -> Dict[str, Any]:
        """
        分析市场数据
        
        Args:
            market_data: 市场数据DataFrame
            timeframe: 时间框架（'1d' - 日线，'1h' - 小时线，'15m' - 15分钟线）
            
        Returns:
            分析结果
        """
        try:
            logger.info(f"开始分析{timeframe}级别的市场数据")
            
            if market_data.empty:
                return {"status": "error", "error": "市场数据为空"}
                
            # 基本统计分析
            basic_stats = self._calculate_basic_statistics(market_data)
            
            # 趋势分析
            trend_analysis = self._analyze_trend(market_data)
            
            # 模式识别
            pattern_analysis = self._detect_patterns(market_data)
            
            # 波动率分析
            volatility_analysis = self._analyze_volatility(market_data)
            
            # 异常检测
            anomaly_detection = self._detect_anomalies(market_data)
            
            # 数据质量评估
            quality_assessment = self._assess_data_quality(market_data)
            
            # 合成分析结果
            analysis_result = {
                "timestamp": datetime.now().isoformat(),
                "timeframe": timeframe,
                "basic_stats": basic_stats,
                "trend_analysis": trend_analysis,
                "pattern_analysis": pattern_analysis,
                "volatility_analysis": volatility_analysis,
                "anomaly_detection": anomaly_detection,
                "quality_assessment": quality_assessment,
                "data_points": len(market_data)
            }
            
            self.analysis_history.append(analysis_result)
            
            logger.info(f"市场数据分析完成，分析了{len(market_data)}个数据点")
            
            return {"status": "success", "result": analysis_result}
            
        except Exception as e:
            logger.error(f"市场数据分析失败: {e}")
            return {"status": "error", "error": str(e)}
    
    def _calculate_basic_statistics(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """计算基本统计指标"""
        try:
            close_prices = market_data['close']
            volumes = market_data['volume']
            
            # 价格统计
            price_stats = {
                'min': float(close_prices.min()),
                'max': float(close_prices.max()),
                'mean': float(close_prices.mean()),
                'median': float(close_prices.median()),
                'std': float(close_prices.std()),
                'range': float(close_prices.max() - close_prices.min())
            }
            
            # 成交量统计
            volume_stats = {
                'min': float(volumes.min()),
                'max': float(volumes.max()),
                'mean': float(volumes.mean()),
                'median': float(volumes.median()),
                'std': float(volumes.std())
            }
            
            # 价格变化统计
            price_changes = close_prices.pct_change()
            change_stats = {
                'max_gain': float(price_changes.max()),
                'max_loss': float(price_changes.min()),
                'avg_change': float(price_changes.mean()),
                'change_std': float(price_changes.std())
            }
            
            return {
                'price': price_stats,
                'volume': volume_stats,
                'changes': change_stats
            }
            
        except Exception as e:
            logger.error(f"基本统计指标计算失败: {e}")
            return {}
    
    def _analyze_trend(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """分析市场趋势"""
        try:
            close_prices = market_data['close']
            
            # 计算移动平均线
            ma5 = close_prices.rolling(window=5).mean()
            ma20 = close_prices.rolling(window=20).mean()
            ma60 = close_prices.rolling(window=60).mean()
            
            # 趋势强度计算
            trend_strength = self._calculate_trend_strength(close_prices)
            
            # 趋势方向判断
            trend_direction = self._determine_trend_direction(ma5, ma20, ma60)
            
            # 支撑阻力位
            support_resistance = self._identify_support_resistance(close_prices)
            
            return {
                'trend_strength': trend_strength,
                'trend_direction': trend_direction,
                'moving_averages': {
                    'ma5': float(ma5.iloc[-1]) if len(ma5) > 0 else 0,
                    'ma20': float(ma20.iloc[-1]) if len(ma20) > 0 else 0,
                    'ma60': float(ma60.iloc[-1]) if len(ma60) > 0 else 0
                },
                'support_resistance': support_resistance
            }
            
        except Exception as e:
            logger.error(f"趋势分析失败: {e}")
            return {}
    
    def _calculate_trend_strength(self, prices: pd.Series) -> float:
        """计算趋势强度（0-1之间）"""
        try:
            # 使用线性回归计算趋势强度
            x = np.arange(len(prices))
            y = prices.values
            
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            
            # 趋势强度基于R-squared值
            trend_strength = r_value ** 2
            
            return float(trend_strength)
            
        except Exception as e:
            logger.error(f"趋势强度计算失败: {e}")
            return 0.0
    
    def _determine_trend_direction(self, ma5: pd.Series, ma20: pd.Series, ma60: pd.Series) -> str:
        """判断趋势方向"""
        try:
            # 获取最新值
            current_ma5 = ma5.iloc[-1] if len(ma5) > 0 else 0
            current_ma20 = ma20.iloc[-1] if len(ma20) > 0 else 0
            current_ma60 = ma60.iloc[-1] if len(ma60) > 0 else 0
            
            # 趋势判断逻辑
            if current_ma5 > current_ma20 and current_ma20 > current_ma60:
                return "上升趋势"
            elif current_ma5 < current_ma20 and current_ma20 < current_ma60:
                return "下降趋势"
            else:
                return "震荡趋势"
                
        except Exception as e:
            logger.error(f"趋势方向判断失败: {e}")
            return "震荡趋势"
    
    def _identify_support_resistance(self, prices: pd.Series) -> Dict[str, List[float]]:
        """识别支撑阻力位"""
        try:
            support_levels = []
            resistance_levels = []
            
            # 简单的支撑阻力识别方法（价格聚集区域）
            price_range = prices.max() - prices.min()
            bin_size = price_range / 10
            
            histogram, bin_edges = np.histogram(prices, bins=10)
            
            # 找出价格聚集的区域
            for i, count in enumerate(histogram):
                if count > len(prices) * 0.15:  # 价格聚集区域
                    support_levels.append(float(bin_edges[i]))
                    resistance_levels.append(float(bin_edges[i+1]))
            
            return {
                'support': support_levels,
                'resistance': resistance_levels
            }
            
        except Exception as e:
            logger.error(f"支撑阻力位识别失败: {e}")
            return {'support': [], 'resistance': []}
    
    def _detect_patterns(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """检测市场模式"""
        try:
            patterns = []
            
            # 检测简单的价格模式
            patterns.extend(self._detect_price_patterns(market_data))
            
            # 检测成交量模式
            patterns.extend(self._detect_volume_patterns(market_data))
            
            # 检测趋势反转模式
            patterns.extend(self._detect_reversal_patterns(market_data))
            
            return {
                'patterns': patterns,
                'count': len(patterns),
                'significant_patterns': [p for p in patterns if p['significance'] >= 0.7]
            }
            
        except Exception as e:
            logger.error(f"市场模式检测失败: {e}")
            return {'patterns': [], 'count': 0, 'significant_patterns': []}
    
    def _detect_price_patterns(self, market_data: pd.DataFrame) -> List[Dict[str, Any]]:
        """检测价格模式"""
        try:
            patterns = []
            close_prices = market_data['close']
            
            # 检测连续上涨/下跌模式
            consecutive_ups = self._count_consecutive_days(close_prices, True)
            consecutive_downs = self._count_consecutive_days(close_prices, False)
            
            if consecutive_ups >= 3:
                patterns.append({
                    'type': '连续上涨',
                    'description': f'连续{consecutive_ups}天上涨',
                    'significance': 0.6 + min(consecutive_ups - 3, 4) * 0.1
                })
                
            if consecutive_downs >= 3:
                patterns.append({
                    'type': '连续下跌',
                    'description': f'连续{consecutive_downs}天下跌',
                    'significance': 0.6 + min(consecutive_downs - 3, 4) * 0.1
                })
                
            return patterns
            
        except Exception as e:
            logger.error(f"价格模式检测失败: {e}")
            return []
    
    def _detect_volume_patterns(self, market_data: pd.DataFrame) -> List[Dict[str, Any]]:
        """检测成交量模式"""
        try:
            patterns = []
            volumes = market_data['volume']
            
            # 检测成交量放量/缩量模式
            avg_volume = volumes.mean()
            last_volume = volumes.iloc[-1]
            
            if last_volume > avg_volume * 2:
                patterns.append({
                    'type': '成交量放量',
                    'description': f'成交量放大到平均的{last_volume/avg_volume:.1f}倍',
                    'significance': 0.7
                })
                
            if last_volume < avg_volume * 0.5:
                patterns.append({
                    'type': '成交量缩量',
                    'description': f'成交量缩小到平均的{last_volume/avg_volume:.1f}倍',
                    'significance': 0.6
                })
                
            return patterns
            
        except Exception as e:
            logger.error(f"成交量模式检测失败: {e}")
            return []
    
    def _detect_reversal_patterns(self, market_data: pd.DataFrame) -> List[Dict[str, Any]]:
        """检测趋势反转模式"""
        try:
            patterns = []
            close_prices = market_data['close']
            
            # 检测简单的反转模式（如锤子线、上吊线等）
            if len(close_prices) >= 5:
                recent_prices = close_prices.tail(5)
                price_change = recent_prices.pct_change()
                
                # 检测价格波动模式
                if abs(price_change.iloc[-1]) > 0.02 and abs(price_change.iloc[-2]) < 0.01:
                    patterns.append({
                        'type': '价格反转',
                        'description': '价格波动加剧，可能出现反转',
                        'significance': 0.5
                    })
                    
            return patterns
            
        except Exception as e:
            logger.error(f"反转模式检测失败: {e}")
            return []
    
    def _count_consecutive_days(self, prices: pd.Series, is_up: bool) -> int:
        """计算连续上涨/下跌天数"""
        try:
            price_changes = prices.pct_change().dropna()
            consecutive_count = 0
            
            for change in price_changes[::-1]:  # 倒序遍历
                if is_up and change > 0:
                    consecutive_count += 1
                elif not is_up and change < 0:
                    consecutive_count += 1
                else:
                    break
                    
            return consecutive_count
            
        except Exception as e:
            logger.error(f"连续天数计算失败: {e}")
            return 0
    
    def _analyze_volatility(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """分析市场波动率"""
        try:
            close_prices = market_data['close']
            
            # 计算价格变化率
            returns = close_prices.pct_change().dropna()
            
            # 波动率指标
            daily_volatility = returns.std()
            monthly_volatility = daily_volatility * np.sqrt(21)
            annual_volatility = daily_volatility * np.sqrt(252)
            
            # 波动率变化分析
            volatility_trend = self._analyze_volatility_trend(returns)
            
            # 波动率聚集检测
            volatility_clustering = self._detect_volatility_clustering(returns)
            
            return {
                'daily': float(daily_volatility),
                'monthly': float(monthly_volatility),
                'annual': float(annual_volatility),
                'trend': volatility_trend,
                'clustering': volatility_clustering
            }
            
        except Exception as e:
            logger.error(f"波动率分析失败: {e}")
            return {'daily': 0, 'monthly': 0, 'annual': 0, 'trend': '稳定', 'clustering': False}
    
    def _analyze_volatility_trend(self, returns: pd.Series) -> str:
        """分析波动率趋势"""
        try:
            if len(returns) < 10:
                return '稳定'
                
            # 计算波动率趋势
            volatility = returns.rolling(window=5).std()
            
            recent_volatility = volatility.tail(5)
            volatility_change = recent_volatility.pct_change()
            
            avg_change = volatility_change.mean()
            
            if avg_change > 0.05:
                return '上升趋势'
            elif avg_change < -0.05:
                return '下降趋势'
            else:
                return '稳定'
                
        except Exception as e:
            logger.error(f"波动率趋势分析失败: {e}")
            return '稳定'
    
    def _detect_volatility_clustering(self, returns: pd.Series) -> bool:
        """检测波动率聚集"""
        try:
            if len(returns) < 20:
                return False
                
            # 简单的波动率聚集检测
            volatility = returns.rolling(window=5).std()
            volatility_returns = volatility.pct_change()
            
            high_volatility_count = len(volatility[volatility > volatility.mean() * 1.5])
            
            return high_volatility_count > len(volatility) * 0.2
            
        except Exception as e:
            logger.error(f"波动率聚集检测失败: {e}")
            return False
    
    def _detect_anomalies(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """检测市场异常"""
        try:
            anomalies = []
            
            # 价格异常检测
            price_anomalies = self._detect_price_anomalies(market_data['close'])
            anomalies.extend(price_anomalies)
            
            # 成交量异常检测
            volume_anomalies = self._detect_volume_anomalies(market_data['volume'])
            anomalies.extend(volume_anomalies)
            
            return {
                'anomalies': anomalies,
                'count': len(anomalies),
                'severity': self._calculate_anomaly_severity(anomalies)
            }
            
        except Exception as e:
            logger.error(f"市场异常检测失败: {e}")
            return {'anomalies': [], 'count': 0, 'severity': '低'}
    
    def _detect_price_anomalies(self, prices: pd.Series) -> List[Dict[str, Any]]:
        """检测价格异常"""
        try:
            anomalies = []
            price_changes = prices.pct_change().dropna()
            
            # 检测异常价格波动
            for i, change in enumerate(price_changes):
                if abs(change) > 0.05:  # 超过5%的价格波动
                    anomalies.append({
                        'type': '价格异常波动',
                        'index': i,
                        'change': float(change),
                        'severity': min(abs(change) / 0.05, 5)
                    })
                    
            return anomalies
            
        except Exception as e:
            logger.error(f"价格异常检测失败: {e}")
            return []
    
    def _detect_volume_anomalies(self, volumes: pd.Series) -> List[Dict[str, Any]]:
        """检测成交量异常"""
        try:
            anomalies = []
            avg_volume = volumes.mean()
            
            for i, volume in enumerate(volumes):
                if volume > avg_volume * 3 or volume < avg_volume * 0.2:
                    anomalies.append({
                        'type': '成交量异常',
                        'index': i,
                        'volume': float(volume),
                        'severity': min(abs(volume / avg_volume - 1), 5)
                    })
                    
            return anomalies
            
        except Exception as e:
            logger.error(f"成交量异常检测失败: {e}")
            return []
    
    def _calculate_anomaly_severity(self, anomalies: List[Dict[str, Any]]) -> str:
        """计算异常严重程度"""
        if not anomalies:
            return '低'
            
        total_severity = sum(anomaly['severity'] for anomaly in anomalies)
        avg_severity = total_severity / len(anomalies)
        
        if avg_severity < 1.0:
            return '低'
        elif avg_severity < 2.0:
            return '中'
        elif avg_severity < 3.0:
            return '高'
        else:
            return '严重'
    
    def _assess_data_quality(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """评估数据质量"""
        try:
            # 检查数据完整性
            missing_values = market_data.isnull().sum()
            total_cells = market_data.size
            completeness_score = (1 - missing_values.sum() / total_cells)
            
            # 检查数据一致性
            consistency_score = self._check_data_consistency(market_data)
            
            # 检查数据真实性
            validity_score = self._check_data_validity(market_data)
            
            # 综合质量评分
            quality_score = (completeness_score + consistency_score + validity_score) / 3
            
            # 数据质量等级
            quality_grade = self._determine_quality_grade(quality_score)
            
            return {
                'completeness': float(completeness_score),
                'consistency': float(consistency_score),
                'validity': float(validity_score),
                'quality_score': float(quality_score),
                'quality_grade': quality_grade,
                'missing_values': int(missing_values.sum())
            }
            
        except Exception as e:
            logger.error(f"数据质量评估失败: {e}")
            return {'quality_score': 0, 'quality_grade': '低', 'missing_values': 0}
    
    def _check_data_consistency(self, market_data: pd.DataFrame) -> float:
        """检查数据一致性"""
        try:
            consistency_score = 0.0
            
            # 简单的数据一致性检查
            # 价格应该符合逻辑（开盘价 <= 最高价 >= 收盘价，最低价 <= 收盘价等）
            valid_price_data = (
                (market_data['open'] <= market_data['high']) &
                (market_data['high'] >= market_data['close']) &
                (market_data['low'] <= market_data['close']) &
                (market_data['low'] <= market_data['high'])
            )
            
            consistency_score = valid_price_data.sum() / len(market_data)
            
            return consistency_score
            
        except Exception as e:
            logger.error(f"数据一致性检查失败: {e}")
            return 0.0
    
    def _check_data_validity(self, market_data: pd.DataFrame) -> float:
        """检查数据真实性"""
        try:
            validity_score = 0.0
            
            # 简单的数据真实性检查
            # 价格应该在合理范围内，成交量应该为正
            valid_price_range = (market_data['close'] > 0) & (market_data['close'] < 100000)
            valid_volume = (market_data['volume'] > 0) & (market_data['volume'] < 1e10)
            
            validity_score = (valid_price_range & valid_volume).sum() / len(market_data)
            
            return validity_score
            
        except Exception as e:
            logger.error(f"数据真实性检查失败: {e}")
            return 0.0
    
    def _determine_quality_grade(self, quality_score: float) -> str:
        """确定数据质量等级"""
        if quality_score >= 0.95:
            return '优'
        elif quality_score >= 0.85:
            return '良'
        elif quality_score >= 0.70:
            return '中'
        elif quality_score >= 0.50:
            return '差'
        else:
            return '极差'
    
    def get_analysis_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取分析历史"""
        try:
            return self.analysis_history[-limit:]
        except Exception as e:
            logger.error(f"获取分析历史失败: {e}")
            return []
    
    def save_analysis_report(self, analysis_result: Dict[str, Any], filename: str = None) -> bool:
        """保存分析报告"""
        try:
            if filename is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f'analysis_report_{timestamp}.json'
                
            with open(self.data_path / filename, 'w', encoding='utf-8') as f:
                json.dump(analysis_result, f, ensure_ascii=False, indent=2, default=str)
                
            logger.info(f"分析报告已保存: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"分析报告保存失败: {e}")
            return False
    
    def load_analysis_report(self, filename: str) -> Dict[str, Any]:
        """加载分析报告"""
        try:
            file_path = self.data_path / filename
            
            if not file_path.exists():
                logger.warning(f"分析报告文件不存在: {filename}")
                return {}
                
            with open(file_path, 'r', encoding='utf-8') as f:
                report_data = json.load(f)
                
            logger.info(f"分析报告已加载: {filename}")
            return report_data
            
        except Exception as e:
            logger.error(f"分析报告加载失败: {e}")
            return {}


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/market_analyzer.log'),
            logging.StreamHandler()
        ]
    )
    
    # 创建测试数据
    test_data = pd.DataFrame({
        'open': np.random.uniform(100, 110, 100),
        'high': np.random.uniform(110, 120, 100),
        'low': np.random.uniform(90, 100, 100),
        'close': np.random.uniform(100, 110, 100),
        'volume': np.random.uniform(1000000, 5000000, 100)
    })
    
    # 初始化市场分析器
    analyzer = MarketAnalyzer()
    
    # 分析市场数据
    print("分析市场数据...")
    analysis_result = analyzer.analyze_market_data(test_data, '1d')
    
    if analysis_result['status'] == 'success':
        result = analysis_result['result']
        print(f"\n分析完成 - 数据质量: {result['quality_assessment']['quality_grade']}")
        print(f"数据点数量: {result['data_points']}")
        print(f"趋势强度: {result['trend_analysis']['trend_strength']:.2f}")
        print(f"趋势方向: {result['trend_analysis']['trend_direction']}")
        print(f"模式数量: {result['pattern_analysis']['count']}")
        print(f"异常数量: {result['anomaly_detection']['count']}")
        
        # 保存分析报告
        analyzer.save_analysis_report(result)
    else:
        print("分析失败:", analysis_result['error'])
