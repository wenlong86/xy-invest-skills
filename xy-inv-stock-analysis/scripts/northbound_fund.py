#!/usr/bin/env python3
"""
向阳投资大脑 — 北向资金分析模块
分析北向资金（港股通）流入流出情况

功能：
1. 当日流入/流出
2. 3日/5日/10日累计
3. 历史分位（Z-score）
4. 行业资金流向排名
5. 个股净流入前10/净流出前10
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_market_data.modules.data_router import DataRouter, DataSource

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('NorthboundFund')


class NorthboundFundAnalyzer:
    """
    北向资金分析器
    
    数据源优先级：
    1. AKShare - 免费但可能不稳定
    2. 东方财富 - 备用
    """
    
    def __init__(self):
        self.router = DataRouter()
        self.cache = {}
        self.cache_time = {}
        
    def get_northbound_flow(self, days: int = 30) -> Optional[Dict]:
        """
        获取北向资金流向数据
        
        Args:
            days: 获取最近N天的数据
            
        Returns:
            {
                "data": List[Dict],  # 每日数据
                "summary": Dict,      # 汇总统计
                "zscore": float,      # Z-score
                "percentile": float   # 历史分位
            }
        """
        logger.info(f"获取北向资金流向数据（最近{days}天）")
        
        try:
            import akshare as ak
            
            # 获取北向资金数据（使用正确的API）
            df = ak.stock_hsgt_hist_em(symbol="沪股通")
            
            if df is None or df.empty:
                logger.warning("AKShare获取北向资金数据失败，尝试备用数据源")
                return self._get_northbound_flow_eastmoney(days)
            
            # 处理数据（使用正确的列名）
            data = []
            for _, row in df.tail(days).iterrows():
                # 当日成交净买额
                net_inflow = row['当日成交净买额']
                if isinstance(net_inflow, str):
                    net_inflow = float(net_inflow.replace(',', ''))
                else:
                    net_inflow = float(net_inflow)
                
                data.append({
                    "date": row['日期'],
                    "net_inflow": net_inflow,
                    "source": "akshare"
                })
            
            # 计算统计指标
            summary = self._calculate_summary(data)
            zscore = self._calculate_zscore(data)
            percentile = self._calculate_percentile(data)
            
            return {
                "data": data,
                "summary": summary,
                "zscore": zscore,
                "percentile": percentile,
                "update_time": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取北向资金数据失败: {e}")
            return self._get_northbound_flow_eastmoney(days)
    
    def _get_northbound_flow_eastmoney(self, days: int) -> Optional[Dict]:
        """从东方财富获取北向资金数据"""
        try:
            import requests
            
            # 东方财富北向资金API
            url = "http://push2.eastmoney.com/api/qt/kline.kline"
            params = {
                "secid": "116.北向资金",
                "fields1": "f1,f2,f3,f4,f5,f6",
                "fields2": "f51,f52,f53,f54,f55,f56,f57",
                "klt": 101,  # 日线
                "fqt": 1,
                "end": "20500101",
                "lmt": days
            }
            
            r = requests.get(url, params=params, headers={'User-Agent':'Mozilla/5.0'}, timeout=10)
            
            if r.status_code != 200:
                return None
            
            data_json = r.json()
            if not data_json or 'data' not in data_json:
                return None
            
            klines = data_json['data'].get('klines', [])
            
            # 解析数据
            data = []
            for kline in klines:
                parts = kline.split(',')
                if len(parts) >= 2:
                    data.append({
                        "date": parts[0],
                        "net_inflow": float(parts[1]) if parts[1] else 0,
                        "source": "eastmoney"
                    })
            
            # 计算统计指标
            summary = self._calculate_summary(data)
            zscore = self._calculate_zscore(data)
            percentile = self._calculate_percentile(data)
            
            return {
                "data": data,
                "summary": summary,
                "zscore": zscore,
                "percentile": percentile,
                "update_time": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"东方财富获取北向资金数据失败: {e}")
            return None
    
    def _calculate_summary(self, data: List[Dict]) -> Dict:
        """计算汇总统计"""
        if not data:
            return {}
        
        # 当日流入/流出
        today = data[0]['net_inflow'] if data else 0
        
        # 3日/5日/10日累计
        day3 = sum(d['net_inflow'] for d in data[:3]) if len(data) >= 3 else None
        day5 = sum(d['net_inflow'] for d in data[:5]) if len(data) >= 5 else None
        day10 = sum(d['net_inflow'] for d in data[:10]) if len(data) >= 10 else None
        
        # 平均流入
        avg = sum(d['net_inflow'] for d in data) / len(data) if data else 0
        
        return {
            "today": today,
            "day3": day3,
            "day5": day5,
            "day10": day10,
            "avg": avg,
            "data_count": len(data)
        }
    
    def _calculate_zscore(self, data: List[Dict]) -> Optional[float]:
        """计算Z-score（当日流入相对于历史的偏离程度）"""
        if len(data) < 10:
            return None
        
        # 计算历史均值和标准差
        values = [d['net_inflow'] for d in data[1:]]  # 排除当日
        if not values:
            return None
        
        import statistics
        mean = statistics.mean(values)
        stdev = statistics.stdev(values) if len(values) > 1 else 0
        
        # 计算Z-score
        today = data[0]['net_inflow']
        zscore = (today - mean) / stdev if stdev > 0 else 0
        
        return zscore
    
    def _calculate_percentile(self, data: List[Dict]) -> Optional[float]:
        """计算历史分位"""
        if len(data) < 10:
            return None
        
        # 获取当日流入
        today = data[0]['net_inflow']
        
        # 计算历史分位
        values = [d['net_inflow'] for d in data[1:]]  # 排除当日
        if not values:
            return None
        
        # 计算分位（当日流入在历史中的位置）
        count_less = sum(1 for v in values if v < today)
        percentile = count_less / len(values) * 100
        
        return percentile
    
    def get_industry_flow(self) -> Optional[Dict]:
        """
        获取行业资金流向（板块热度）
        
        Returns:
            {
                "data": List[Dict],  # 行业流入流出
                "hot_sectors": List[str],  # 热门板块
                "cold_sectors": List[str]  # 冷门板块
            }
        """
        logger.info("获取行业资金流向数据")
        
        try:
            import akshare as ak
            
            # 获取行业资金流向（使用正确的API）
            df = ak.stock_sector_fund_flow_rank(indicator="今日", sector_type="行业资金流")
            
            if df is None or df.empty:
                logger.warning("AKShare获取行业资金流向失败")
                return None
            
            # 处理数据（动态获取列名）
            data = []
            for _, row in df.iterrows():
                # 动态获取列名（处理不同版本AKShare的列名差异）
                name_col = '名称' if '名称' in row else '板块'
                net_inflow_col = None
                net_inflow_pct_col = None
                
                # 查找净流入相关的列
                for col in row.index:
                    if '净流入' in col and '净额' in col:
                        net_inflow_col = col
                    elif '净流入' in col and '占比' in col:
                        net_inflow_pct_col = col
                
                if net_inflow_col is None:
                    continue
                
                net_inflow = row[net_inflow_col]
                if isinstance(net_inflow, str):
                    net_inflow = float(net_inflow.replace(',', ''))
                else:
                    net_inflow = float(net_inflow)
                
                net_inflow_pct = 0
                if net_inflow_pct_col:
                    net_inflow_pct = row[net_inflow_pct_col]
                    if isinstance(net_inflow_pct, str):
                        net_inflow_pct = float(net_inflow_pct.replace('%', ''))
                    else:
                        net_inflow_pct = float(net_inflow_pct)
                
                data.append({
                    "sector": row[name_col],
                    "net_inflow": net_inflow,
                    "net_inflow_pct": net_inflow_pct,
                })
            
            # 热门板块（流入前5）
            hot_sectors = [d['sector'] for d in sorted(data, key=lambda x: x['net_inflow'], reverse=True)[:5]]
            
            # 冷门板块（流出前5）
            cold_sectors = [d['sector'] for d in sorted(data, key=lambda x: x['net_inflow'])[:5]]
            
            return {
                "data": data,
                "hot_sectors": hot_sectors,
                "cold_sectors": cold_sectors,
                "update_time": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取行业资金流向失败: {e}")
            return None
    
    def get_top_stocks(self, top_n: int = 10) -> Optional[Dict]:
        """
        获取个股资金流向排名
        
        Args:
            top_n: 返回前N只股票
            
        Returns:
            {
                "top_inflow": List[Dict],  # 净流入前N
                "top_outflow": List[Dict]  # 净流出前N
            }
        """
        logger.info(f"获取个股资金流向排名（前{top_n}只）")
        
        try:
            import akshare as ak
            
            # 获取个股资金流向
            df = ak.stock_individual_fund_flow_rank(indicator="今日")
            
            if df is None or df.empty:
                logger.warning("AKShare获取个股资金流向失败")
                return None
            
            # 处理数据
            data = []
            for _, row in df.iterrows():
                data.append({
                    "code": row['代码'],
                    "name": row['名称'],
                    "net_inflow": float(row['主力净流入-净额'].replace(',', '')) if isinstance(row['主力净流入-净额'], str) else float(row['主力净流入-净额']),
                    "net_inflow_pct": float(row['主力净流入-净占比'].replace('%', '')) if isinstance(row['主力净流入-净占比'], str) else float(row['主力净流入-净占比']),
                })
            
            # 净流入前N
            top_inflow = sorted(data, key=lambda x: x['net_inflow'], reverse=True)[:top_n]
            
            # 净流出前N
            top_outflow = sorted(data, key=lambda x: x['net_inflow'])[:top_n]
            
            return {
                "top_inflow": top_inflow,
                "top_outflow": top_outflow,
                "update_time": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取个股资金流向失败: {e}")
            return None
    
    def generate_report(self) -> str:
        """生成北向资金分析报告"""
        logger.info("生成北向资金分析报告")
        
        # 获取数据
        northbound = self.get_northbound_flow()
        industry = self.get_industry_flow()
        stocks = self.get_top_stocks()
        
        # 生成报告
        lines = []
        lines.append("="*60)
        lines.append("📊 北向资金分析报告")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("="*60)
        
        # 北向资金流向
        if northbound:
            summary = northbound.get('summary', {})
            lines.append("\n💰 北向资金流向:")
            lines.append(f"  当日: {summary.get('today', 0)/100000000:.2f}亿元")
            if summary.get('day3'):
                lines.append(f"  3日累计: {summary['day3']/100000000:.2f}亿元")
            if summary.get('day5'):
                lines.append(f"  5日累计: {summary['day5']/100000000:.2f}亿元")
            if summary.get('day10'):
                lines.append(f"  10日累计: {summary['day10']/100000000:.2f}亿元")
            
            zscore = northbound.get('zscore')
            if zscore is not None:
                zscore_emoji = "📈" if zscore > 1 else "📉" if zscore < -1 else "➡️"
                lines.append(f"  Z-score: {zscore:.2f} {zscore_emoji}")
            
            percentile = northbound.get('percentile')
            if percentile is not None:
                lines.append(f"  历史分位: {percentile:.1f}%")
        
        # 行业资金流向
        if industry:
            lines.append("\n🏭 行业资金流向:")
            lines.append(f"  热门板块: {', '.join(industry['hot_sectors'][:3])}")
            lines.append(f"  冷门板块: {', '.join(industry['cold_sectors'][:3])}")
        
        # 个股资金流向
        if stocks:
            lines.append("\n📈 个股资金流向:")
            lines.append("  净流入前5:")
            for i, stock in enumerate(stocks['top_inflow'][:5], 1):
                lines.append(f"    {i}. {stock['name']}: {stock['net_inflow']/100000000:.2f}亿元")
            
            lines.append("  净流出前5:")
            for i, stock in enumerate(stocks['top_outflow'][:5], 1):
                lines.append(f"    {i}. {stock['name']}: {stock['net_inflow']/100000000:.2f}亿元")
        
        lines.append("\n" + "="*60)
        
        return "\n".join(lines)


def main():
    """测试北向资金分析模块"""
    print("🌻 向阳投资大脑 — 北向资金分析模块测试")
    print("="*60)
    
    analyzer = NorthboundFundAnalyzer()
    
    # 生成报告
    report = analyzer.generate_report()
    print(report)
    
    print("\n✅ 北向资金分析模块测试完成")


if __name__ == "__main__":
    main()
