#!/usr/bin/env python3
"""
向阳投资大脑 — 相关性热图分析器
分析持仓相关性，评估组合风险

功能：
1. 相关性矩阵计算
2. 平均两两相关性
3. 有效独立品种数
4. 分散化评分（0-100分）
5. 高度相关的配对警示
"""

import os
import sys
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_market_data.modules.data_router import DataRouter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('CorrelationAnalyzer')


class CorrelationAnalyzer:
    """
    相关性分析器
    
    功能：
    1. 计算多只股票的相关性矩阵
    2. 分析组合分散化程度
    3. 提供相关性风险提示
    """
    
    def __init__(self):
        self.router = DataRouter()
        
    def calculate_correlation_matrix(self, symbols: List[Dict], days: int = 60) -> Optional[Dict]:
        """
        计算相关性矩阵
        
        Args:
            symbols: 标的列表 [{"name": "海尔智家", "code": "600690", "type": "astock"}, ...]
            days: 计算最近N天的相关性
            
        Returns:
            {
                "matrix": List[List[float]],  # 相关性矩阵
                "symbols": List[str],          # 标的名称
                "avg_correlation": float,      # 平均两两相关性
                "effective_n": float,          # 有效独立品种数
                "diversification_score": float, # 分散化评分（0-100）
                "high_correlation_pairs": List[Tuple]  # 高度相关的配对
            }
        """
        logger.info(f"计算相关性矩阵（{len(symbols)}只标的，最近{days}天）")
        
        # 优先使用本地数据
        price_data = self._get_local_price_data(symbols, days)
        
        if len(price_data) < 2:
            logger.error("至少需要2只标的数据才能计算相关性")
            return None
        
        # 2. 对齐数据长度
        min_length = min(len(prices) for prices in price_data.values())
        if min_length < 20:
            logger.error(f"数据不足：最少需要20天数据，当前只有{min_length}天")
            return None
        
        # 截取相同长度
        aligned_data = {}
        for name, prices in price_data.items():
            aligned_data[name] = prices[-min_length:]
        
        # 3. 计算收益率
        returns_data = {}
        for name, prices in aligned_data.items():
            returns = []
            for i in range(1, len(prices)):
                if prices[i-1] > 0:
                    ret = (prices[i] - prices[i-1]) / prices[i-1]
                    returns.append(ret)
                else:
                    returns.append(0)
            returns_data[name] = returns
        
        # 4. 计算相关性矩阵
        import numpy as np
        
        names = list(returns_data.keys())
        n = len(names)
        
        # 构建收益率矩阵
        returns_matrix = []
        for name in names:
            returns_matrix.append(returns_data[name])
        
        returns_matrix = np.array(returns_matrix).T  # 转置，每列是一个标的
        
        # 计算相关性矩阵
        correlation_matrix = np.corrcoef(returns_matrix, rowvar=False)
        
        # 5. 计算统计指标
        # 平均两两相关性（排除对角线）
        upper_triangle = correlation_matrix[np.triu_indices(n, k=1)]
        avg_correlation = np.mean(upper_triangle)
        
        # 有效独立品种数（1 / 平均相关性）
        if avg_correlation > 0:
            effective_n = 1 / avg_correlation
        else:
            effective_n = n
        
        # 分散化评分（0-100分）
        # 评分逻辑：平均相关性越低，分散化越好
        # 0相关性 = 100分，1相关性 = 0分
        diversification_score = max(0, min(100, (1 - avg_correlation) * 100))
        
        # 高度相关的配对（相关性 > 0.7）
        high_correlation_pairs = []
        for i in range(n):
            for j in range(i+1, n):
                if correlation_matrix[i, j] > 0.7:
                    high_correlation_pairs.append({
                        "symbol1": names[i],
                        "symbol2": names[j],
                        "correlation": float(correlation_matrix[i, j])
                    })
        
        return {
            "matrix": correlation_matrix.tolist(),
            "symbols": names,
            "avg_correlation": float(avg_correlation),
            "effective_n": float(effective_n),
            "diversification_score": float(diversification_score),
            "high_correlation_pairs": high_correlation_pairs,
            "data_points": min_length,
            "data_source": "local",
            "update_time": datetime.now().isoformat()
        }
    
    def _get_local_price_data(self, symbols: List[Dict], days: int) -> Dict[str, List[float]]:
        """
        从本地数据获取历史价格序列
        
        Args:
            symbols: 标的列表
            days: 需要的天数
            
        Returns:
            {"海尔智家": [21.5, 21.6, ...], ...}
        """
        import json
        
        data_dir = os.path.expanduser("~/market-data/daily")
        price_data = {}
        
        for symbol_info in symbols:
            name = symbol_info['name']
            
            # 尝试从本地文件读取
            filepath = os.path.join(data_dir, f"{name}.json")
            
            if os.path.exists(filepath):
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    # 提取收盘价序列
                    # 数据格式: {"data": [{"date": "20241015", "close": 0.964}, ...]}
                    if isinstance(data, dict) and 'data' in data:
                        # 新格式：{"data": [...], "source": "...", ...}
                        price_list = data['data']
                        prices = [item.get('close', 0) for item in price_list[-days:]]
                        if len(prices) >= 20:  # 至少需要20天数据
                            price_data[name] = prices
                            logger.info(f"✅ {name}: 从本地数据读取{len(prices)}天")
                    elif isinstance(data, list) and len(data) > 0:
                        # 旧格式：[{"date": "...", "close": ...}, ...]
                        prices = [item.get('close', item.get('收盘', 0)) for item in data[-days:]]
                        if len(prices) >= 20:
                            price_data[name] = prices
                            logger.info(f"✅ {name}: 从本地数据读取{len(prices)}天")
                except Exception as e:
                    logger.warning(f"读取本地数据失败 {name}: {str(e)[:30]}")
            else:
                logger.warning(f"本地数据文件不存在: {name}")
        
        return price_data
    
    def get_available_local_symbols(self) -> List[Dict]:
        """
        获取本地数据目录中可用的标的列表
        
        Returns:
            [{"name": "A500ETF南方", "code": "159352", "type": "etf"}, ...]
        """
        import json
        
        data_dir = os.path.expanduser("~/market-data/daily")
        symbols = []
        
        if not os.path.exists(data_dir):
            logger.warning(f"本地数据目录不存在: {data_dir}")
            return symbols
        
        for filename in os.listdir(data_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(data_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    # 提取代码信息
                    code = data.get('code', '')
                    name = filename.replace('.json', '')
                    
                    # 判断类型
                    if code.startswith('15') or code.startswith('51'):
                        symbol_type = 'etf'
                    elif code.startswith('6') or code.startswith('0') or code.startswith('3'):
                        symbol_type = 'astock'
                    elif code.startswith('hk') or 'hk' in code.lower():
                        symbol_type = 'hkstock'
                    else:
                        symbol_type = 'usstock'
                    
                    symbols.append({
                        "name": name,
                        "code": code,
                        "type": symbol_type
                    })
                except Exception as e:
                    logger.warning(f"读取文件失败 {filename}: {str(e)[:30]}")
        
        logger.info(f"发现{len(symbols)}个本地数据标的")
        return symbols
    
    def analyze_portfolio(self, symbols: List[Dict], days: int = 60) -> Optional[Dict]:
        """
        分析投资组合
        
        Args:
            symbols: 标的列表
            days: 分析周期
            
        Returns:
            {
                "correlation": Dict,      # 相关性分析结果
                "risk_assessment": Dict,  # 风险评估
                "recommendations": List[str]  # 优化建议
            }
        """
        logger.info("分析投资组合")
        
        # 计算相关性矩阵
        correlation_result = self.calculate_correlation_matrix(symbols, days)
        
        if not correlation_result:
            return None
        
        # 风险评估
        risk_assessment = {
            "diversification_level": "优秀" if correlation_result['diversification_score'] >= 70 else "良好" if correlation_result['diversification_score'] >= 50 else "一般" if correlation_result['diversification_score'] >= 30 else "较差",
            "correlation_risk": "低" if correlation_result['avg_correlation'] < 0.3 else "中" if correlation_result['avg_correlation'] < 0.6 else "高",
            "high_correlation_count": len(correlation_result['high_correlation_pairs'])
        }
        
        # 优化建议
        recommendations = []
        
        if correlation_result['diversification_score'] < 50:
            recommendations.append("💡 建议增加不同行业或市场的标的，降低整体相关性")
        
        if correlation_result['high_correlation_pairs']:
            recommendations.append(f"⚠️  发现{len(correlation_result['high_correlation_pairs'])}对高度相关的标的，建议减少同质化持仓")
        
        if correlation_result['effective_n'] < len(symbols) * 0.5:
            recommendations.append("📊 有效独立品种数较低，实际分散化效果不及预期")
        
        if not recommendations:
            recommendations.append("✅ 组合分散化良好，相关性风险可控")
        
        return {
            "correlation": correlation_result,
            "risk_assessment": risk_assessment,
            "recommendations": recommendations,
            "update_time": datetime.now().isoformat()
        }
    
    def generate_report(self, symbols: List[Dict], days: int = 60) -> str:
        """生成相关性分析报告"""
        logger.info("生成相关性分析报告")
        
        # 分析组合
        result = self.analyze_portfolio(symbols, days)
        
        if not result:
            return "❌ 无法生成报告：数据不足"
        
        # 生成报告
        lines = []
        lines.append("="*60)
        lines.append("📊 相关性分析报告")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("="*60)
        
        # 基本统计
        correlation = result['correlation']
        lines.append(f"\n📈 相关性统计:")
        lines.append(f"  分析标的数: {len(correlation['symbols'])}只")
        lines.append(f"  数据周期: {correlation['data_points']}天")
        lines.append(f"  平均相关性: {correlation['avg_correlation']:.3f}")
        lines.append(f"  有效独立品种数: {correlation['effective_n']:.1f}只")
        
        # 分散化评分
        score = correlation['diversification_score']
        score_emoji = "🟢" if score >= 70 else "🟡" if score >= 50 else "🟠" if score >= 30 else "🔴"
        lines.append(f"\n🎯 分散化评分:")
        lines.append(f"  {score_emoji} {score:.1f}分 ({result['risk_assessment']['diversification_level']})")
        
        # 风险评估
        lines.append(f"\n⚠️  风险评估:")
        lines.append(f"  相关性风险: {result['risk_assessment']['correlation_risk']}")
        lines.append(f"  高相关配对数: {result['risk_assessment']['high_correlation_count']}对")
        
        # 高度相关的配对
        if correlation['high_correlation_pairs']:
            lines.append(f"\n🔗 高度相关配对（相关性 > 0.7）:")
            for pair in correlation['high_correlation_pairs'][:5]:  # 最多显示5对
                lines.append(f"  - {pair['symbol1']} & {pair['symbol2']}: {pair['correlation']:.3f}")
        
        # 优化建议
        lines.append(f"\n💡 优化建议:")
        for rec in result['recommendations']:
            lines.append(f"  {rec}")
        
        lines.append("\n" + "="*60)
        
        return "\n".join(lines)


def main():
    """测试相关性分析模块"""
    print("🌻 向阳投资大脑 — 相关性分析模块测试")
    print("="*60)
    
    # 测试标的列表
    test_symbols = [
        {"name": "海尔智家", "code": "600690", "type": "astock"},
        {"name": "宁德时代", "code": "300750", "type": "astock"},
        {"name": "腾讯控股", "code": "hk00700", "type": "hkstock"},
        {"name": "VOO", "code": "VOO", "type": "usstock"},
    ]
    
    analyzer = CorrelationAnalyzer()
    
    # 生成报告
    report = analyzer.generate_report(test_symbols)
    print(report)
    
    print("\n✅ 相关性分析模块测试完成")


if __name__ == "__main__":
    main()
