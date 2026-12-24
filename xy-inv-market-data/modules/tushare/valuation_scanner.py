# -*- coding: utf-8 -*-
"""
估值扫描器
全市场估值分析，持仓估值健康度评估

核心功能:
1. 全市场估值扫描 (PE_TTM/PB/股息率)
2. 行业估值对比
3. 持仓估值健康度评分
4. 高估/低估预警
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import pandas as pd
import numpy as np

from .client import TushareClient

logger = logging.getLogger(__name__)


class ValuationScanner:
    """估值扫描器"""
    
    def __init__(self, client: Optional[TushareClient] = None, token: Optional[str] = None):
        """初始化估值扫描器"""
        if client:
            self.client = client
        elif token:
            self.client = TushareClient(token)
        else:
            self.client = TushareClient()
        
        # 历史估值缓存（用于计算分位）
        self._historical_pe = {}
        self._historical_pb = {}
    
    def scan_market(
        self,
        trade_date: Optional[str] = None,
        min_market_cap: float = 10  # 亿元，过滤小市值
    ) -> Dict:
        """
        扫描全市场估值
        
        Args:
            trade_date: 交易日期
            min_market_cap: 最小市值（亿元）
            
        Returns:
            {
                "trade_date": 交易日期,
                "total_stocks": 总股票数,
                "market_pe_ttm": {"median": 中位数, "mean": 平均数, "percentile": 历史分位},
                "market_pb": {"median": 中位数, "mean": 平均数, "percentile": 历史分位},
                "market_dv": {"median": 中位数, "mean": 平均数},
                "sectors": {行业估值数据},
                "extremes": {
                    "overvalued": [高估股票TOP10],
                    "undervalued": [低估股票TOP10]
                }
            }
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        df = self.client.get_daily_basic(trade_date=trade_date)
        
        if df.empty:
            logger.warning(f"未获取到 {trade_date} 的估值数据")
            return {}
        
        # 过滤小市值和极端值
        df = df[df['total_mv'] >= min_market_cap * 10000]  # 转为万元
        df = df[(df['pe_ttm'] > 0) & (df['pe_ttm'] < 500)]  # 过滤负值和极端PE
        df = df[(df['pb'] > 0) & (df['pb'] < 50)]  # 过滤极端PB
        
        # 计算市场总体估值
        pe_median = df['pe_ttm'].median()
        pe_mean = df['pe_ttm'].mean()
        pb_median = df['pb'].median()
        pb_mean = df['pb'].mean()
        dv_median = df['dv_ttm'].median() if 'dv_ttm' in df.columns else 0
        
        # 获取历史分位（简化版，实际可加载更多历史数据）
        pe_percentile = self._estimate_percentile(pe_median, 'pe')
        pb_percentile = self._estimate_percentile(pb_median, 'pb')
        
        # 行业分析（基于股票代码前缀粗略分类）
        df['sector'] = df['ts_code'].apply(self._classify_sector)
        sectors = self._analyze_sectors(df)
        
        # 极端估值股票
        overvalued = df.nlargest(10, 'pe_ttm')[['ts_code', 'pe_ttm', 'pb', 'total_mv']].to_dict('records')
        undervalued = df.nsmallest(10, 'pe_ttm')[['ts_code', 'pe_ttm', 'pb', 'dv_ttm', 'total_mv']].to_dict('records')
        
        return {
            "trade_date": trade_date,
            "total_stocks": len(df),
            "market_pe_ttm": {
                "median": round(pe_median, 2),
                "mean": round(pe_mean, 2),
                "percentile": pe_percentile,
                "level": self._valuation_level(pe_percentile)
            },
            "market_pb": {
                "median": round(pb_median, 2),
                "mean": round(pb_mean, 2),
                "percentile": pb_percentile,
                "level": self._valuation_level(pb_percentile)
            },
            "market_dv": {
                "median": round(dv_median, 2),
                "mean": round(df['dv_ttm'].mean(), 2) if 'dv_ttm' in df.columns else 0
            },
            "sectors": sectors,
            "extremes": {
                "overvalued": [
                    {
                        "ts_code": s['ts_code'],
                        "pe_ttm": round(s['pe_ttm'], 2),
                        "pb": round(s['pb'], 2),
                        "market_cap": round(s['total_mv'] / 10000, 2)  # 亿元
                    }
                    for s in overvalued
                ],
                "undervalued": [
                    {
                        "ts_code": s['ts_code'],
                        "pe_ttm": round(s['pe_ttm'], 2),
                        "pb": round(s['pb'], 2),
                        "dv_ttm": round(s.get('dv_ttm', 0), 2),
                        "market_cap": round(s['total_mv'] / 10000, 2)
                    }
                    for s in undervalued
                ]
            }
        }
    
    def evaluate_portfolio(
        self,
        holdings: List[Dict],
        trade_date: Optional[str] = None
    ) -> Dict:
        """
        评估持仓估值健康度
        
        Args:
            holdings: 持仓列表 [{"ts_code": "", "weight": 0.1}]
            trade_date: 交易日期
            
        Returns:
            {
                "overall_score": 整体健康度(0-100),
                "risk_level": "高"/"中"/"低",
                "items": [个股评估],
                "alerts": [预警信息]
            }
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        # 获取全市场估值基准
        market_data = self.scan_market(trade_date)
        market_pe = market_data.get('market_pe_ttm', {}).get('median', 25)
        
        results = []
        total_score = 0
        total_weight = 0
        alerts = []
        
        for holding in holdings:
            ts_code = holding.get('ts_code')
            weight = holding.get('weight', 0)
            
            try:
                df = self.client.get_daily_basic(ts_code=ts_code, trade_date=trade_date)
                if df.empty:
                    continue
                
                row = df.iloc[0]
                pe_ttm = row.get('pe_ttm', 0)
                pb = row.get('pb', 0)
                dv_ttm = row.get('dv_ttm', 0)
                
                # 计算健康度评分 (0-100)
                # PE 评分: PE < 15 满分，PE > 50 0分
                if pe_ttm > 0:
                    pe_score = max(0, min(100, (50 - pe_ttm) / 35 * 100))
                else:
                    pe_score = 50  # 亏损企业给中等分
                
                # PB 评分: PB < 2 满分，PB > 10 0分
                if pb > 0:
                    pb_score = max(0, min(100, (10 - pb) / 8 * 100))
                else:
                    pb_score = 50
                
                # 股息率评分: DV > 3% 满分
                dv_score = min(100, dv_ttm / 3 * 100) if dv_ttm else 0
                
                # 综合评分 (PE 50%, PB 30%, DV 20%)
                score = pe_score * 0.5 + pb_score * 0.3 + dv_score * 0.2
                
                # 风险等级
                if score >= 70:
                    risk = "低"
                elif score >= 50:
                    risk = "中"
                else:
                    risk = "高"
                
                results.append({
                    "ts_code": ts_code,
                    "name": holding.get('name', ts_code),
                    "weight": weight,
                    "pe_ttm": round(pe_ttm, 2) if pe_ttm else None,
                    "pb": round(pb, 2) if pb else None,
                    "dv_ttm": round(dv_ttm, 2) if dv_ttm else None,
                    "score": round(score, 1),
                    "risk_level": risk
                })
                
                total_score += score * weight
                total_weight += weight
                
                # 生成预警
                if pe_ttm > market_pe * 2:
                    alerts.append({
                        "ts_code": ts_code,
                        "type": "高估预警",
                        "message": f"{ts_code} PE({pe_ttm:.1f}) 远超市场中位数({market_pe:.1f})"
                    })
                elif dv_ttm and dv_ttm > 5:
                    alerts.append({
                        "ts_code": ts_code,
                        "type": "高股息",
                        "message": f"{ts_code} 股息率 {dv_ttm:.2f}%，具有吸引力"
                    })
                
            except Exception as e:
                logger.error(f"评估 {ts_code} 失败: {e}")
        
        # 整体评分
        overall_score = total_score / total_weight if total_weight > 0 else 50
        
        # 整体风险等级
        if overall_score >= 70:
            risk_level = "低"
        elif overall_score >= 50:
            risk_level = "中"
        else:
            risk_level = "高"
        
        # 按评分排序
        results.sort(key=lambda x: x['score'], reverse=True)
        
        return {
            "trade_date": trade_date,
            "overall_score": round(overall_score, 1),
            "risk_level": risk_level,
            "items": results,
            "alerts": alerts,
            "market_pe": market_pe
        }
    
    def compare_with_benchmark(
        self,
        ts_codes: List[str],
        benchmark_code: str = "000300.SH"  # 沪深300
    ) -> Dict:
        """
        与基准对比估值
        
        Args:
            ts_codes: 对比股票列表
            benchmark_code: 基准指数代码
            
        Returns:
            对比结果
        """
        trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        # 获取基准估值
        benchmark_df = self.client.get_daily_basic(ts_code=benchmark_code, trade_date=trade_date)
        if benchmark_df.empty:
            benchmark_pe = 12  # 默认沪深300估值
            benchmark_pb = 1.3
        else:
            benchmark_pe = benchmark_df.iloc[0].get('pe_ttm', 12)
            benchmark_pb = benchmark_df.iloc[0].get('pb', 1.3)
        
        comparisons = []
        for ts_code in ts_codes:
            try:
                df = self.client.get_daily_basic(ts_code=ts_code, trade_date=trade_date)
                if df.empty:
                    continue
                
                row = df.iloc[0]
                pe = row.get('pe_ttm', 0)
                pb = row.get('pb', 0)
                
                comparisons.append({
                    "ts_code": ts_code,
                    "pe_ttm": round(pe, 2) if pe else None,
                    "pe_vs_benchmark": round(pe / benchmark_pe, 2) if pe and benchmark_pe else None,
                    "pb": round(pb, 2) if pb else None,
                    "pb_vs_benchmark": round(pb / benchmark_pb, 2) if pb and benchmark_pb else None,
                })
            except Exception as e:
                logger.error(f"对比 {ts_code} 失败: {e}")
        
        return {
            "trade_date": trade_date,
            "benchmark": benchmark_code,
            "benchmark_pe": round(benchmark_pe, 2),
            "benchmark_pb": round(benchmark_pb, 2),
            "comparisons": comparisons
        }
    
    def _classify_sector(self, ts_code: str) -> str:
        """根据股票代码粗略分类行业"""
        code = ts_code.split('.')[0]
        
        # 简单分类规则
        if code.startswith('60') or code.startswith('00'):
            return "主板"
        elif code.startswith('300') or code.startswith('301'):
            return "创业板"
        elif code.startswith('688') or code.startswith('689'):
            return "科创板"
        elif code.startswith('8') or code.startswith('4'):
            return "北交所"
        else:
            return "其他"
    
    def _analyze_sectors(self, df: pd.DataFrame) -> Dict:
        """分析各行业估值"""
        sectors = {}
        for sector, group in df.groupby('sector'):
            if len(group) < 5:  # 样本太少跳过
                continue
            
            sectors[sector] = {
                "count": len(group),
                "pe_median": round(group['pe_ttm'].median(), 2),
                "pe_mean": round(group['pe_ttm'].mean(), 2),
                "pb_median": round(group['pb'].median(), 2),
                "dv_median": round(group['dv_ttm'].median(), 2) if 'dv_ttm' in group.columns else 0
            }
        
        return sectors
    
    def _estimate_percentile(self, value: float, metric: str) -> float:
        """
        估算历史分位（简化版）
        实际应用可加载历史数据计算真实分位
        """
        # 基于经验值估算
        benchmarks = {
            'pe': {'low': 10, 'mid': 20, 'high': 40},
            'pb': {'low': 1.2, 'mid': 1.8, 'high': 3.0}
        }
        
        if metric not in benchmarks:
            return 50
        
        b = benchmarks[metric]
        if value <= b['low']:
            return 10
        elif value >= b['high']:
            return 90
        elif value <= b['mid']:
            return 30 + (value - b['low']) / (b['mid'] - b['low']) * 20
        else:
            return 50 + (value - b['mid']) / (b['high'] - b['mid']) * 40
    
    def _valuation_level(self, percentile: float) -> str:
        """估值水平判断"""
        if percentile < 20:
            return "极度低估"
        elif percentile < 40:
            return "低估"
        elif percentile < 60:
            return "合理"
        elif percentile < 80:
            return "高估"
        else:
            return "极度高估"


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    try:
        scanner = ValuationScanner()
        
        # 测试市场扫描
        print("\n=== 全市场估值扫描 ===")
        market = scanner.scan_market()
        print(f"统计股票数: {market['total_stocks']}")
        print(f"市场中位数PE: {market['market_pe_ttm']['median']}")
        print(f"市场估值水平: {market['market_pe_ttm']['level']}")
        
        # 测试持仓评估
        print("\n=== 持仓估值评估 ===")
        holdings = [
            {"ts_code": "000001.SZ", "name": "平安银行", "weight": 0.2},
            {"ts_code": "600000.SH", "name": "浦发银行", "weight": 0.15},
        ]
        portfolio = scanner.evaluate_portfolio(holdings)
        print(f"整体健康度: {portfolio['overall_score']:.1f}")
        print(f"风险等级: {portfolio['risk_level']}")
        for item in portfolio['items']:
            print(f"  {item['name']}: PE={item['pe_ttm']}, 评分={item['score']}")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
