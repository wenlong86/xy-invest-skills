# -*- coding: utf-8 -*-
"""
资金流向分析器
分析主力/散户资金流向，生成情绪指标

核心功能:
1. 单只股票资金流向分析
2. 板块资金流向排名
3. 持仓标的资金异动预警
4. 情绪指标计算
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
import pandas as pd
import numpy as np

from .client import TushareClient

logger = logging.getLogger(__name__)


class MoneyFlowAnalyzer:
    """资金流向分析器"""
    
    def __init__(self, client: Optional[TushareClient] = None, token: Optional[str] = None):
        """
        初始化资金流向分析器
        
        Args:
            client: TushareClient 实例
            token: Tushare token（如果 client 未提供）
        """
        if client:
            self.client = client
        elif token:
            self.client = TushareClient(token)
        else:
            self.client = TushareClient()
    
    def analyze_stock(
        self,
        ts_code: str,
        days: int = 5
    ) -> Dict:
        """
        分析单只股票资金流向
        
        Args:
            ts_code: 股票代码 (如 '000001.SZ')
            days: 分析天数
            
        Returns:
            {
                "ts_code": 股票代码,
                "name": 股票名称,
                "net_mf_amount": 净流入金额(万),
                "net_mf_volume": 净流入量(手),
                "main_force_amount": 主力资金净流入(万),
                "main_force_ratio": 主力占比,
                "retail_amount": 散户资金净流入(万),
                "retail_ratio": 散户占比,
                "sentiment_score": 情绪评分(-100~100),
                "trend": "流入"/"流出"/"平衡",
                "strength": "强"/"中"/"弱",
                "daily_details": [每日明细]
            }
        """
        # 转换为 Tushare 代码格式
        ts_code = self.client.to_tscode(ts_code)
        
        # 计算日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days * 2)  # 多取一些，避免节假日
        
        # 获取资金流向数据
        df = self.client.get_moneyflow(
            ts_code=ts_code,
            start_date=start_date.strftime('%Y%m%d'),
            end_date=end_date.strftime('%Y%m%d')
        )
        
        if df.empty:
            logger.warning(f"未获取到 {ts_code} 的资金流向数据")
            return self._empty_result(ts_code)
        
        # 只取最近 N 天
        df = df.head(days)
        
        # 计算汇总指标
        total_buy_sm = df['buy_sm_amount'].sum()  # 小单买入
        total_sell_sm = df['sell_sm_amount'].sum()  # 小单卖出
        total_buy_elg = df['buy_elg_amount'].sum()  # 特大单买入
        total_sell_elg = df['sell_elg_amount'].sum()  # 特大单卖出
        
        # 主力资金 = 特大单 + 大单
        total_buy_main = df['buy_elg_amount'].sum() + df['buy_lg_amount'].sum()
        total_sell_main = df['sell_elg_amount'].sum() + df['sell_lg_amount'].sum()
        main_force_net = total_buy_main - total_sell_main
        
        # 散户资金 = 小单
        retail_net = total_buy_sm - total_sell_sm
        
        # 总净流入
        total_net = df['net_mf_amount'].sum()
        
        # 计算占比
        total_amount = df[['buy_sm_amount', 'buy_md_amount', 'buy_lg_amount', 'buy_elg_amount']].sum().sum()
        main_force_ratio = (main_force_net / total_amount * 100) if total_amount > 0 else 0
        retail_ratio = (retail_net / total_amount * 100) if total_amount > 0 else 0
        
        # 情绪评分 (-100 ~ 100)
        # 基于主力净流入占比计算
        sentiment_score = max(-100, min(100, main_force_ratio * 2))
        
        # 判断趋势
        if total_net > total_amount * 0.05:
            trend = "流入"
        elif total_net < -total_amount * 0.05:
            trend = "流出"
        else:
            trend = "平衡"
        
        # 判断强度
        if abs(main_force_ratio) > 10:
            strength = "强"
        elif abs(main_force_ratio) > 5:
            strength = "中"
        else:
            strength = "弱"
        
        # 每日明细
        daily_details = []
        for _, row in df.iterrows():
            daily_details.append({
                "trade_date": row['trade_date'],
                "net_mf_amount": row['net_mf_amount'],
                "main_force_net": row['buy_elg_amount'] + row['buy_lg_amount'] - row['sell_elg_amount'] - row['sell_lg_amount'],
                "retail_net": row['buy_sm_amount'] - row['sell_sm_amount']
            })
        
        return {
            "ts_code": ts_code,
            "net_mf_amount": round(total_net, 2),
            "net_mf_volume": int(df['net_mf_vol'].sum()),
            "main_force_amount": round(main_force_net, 2),
            "main_force_ratio": round(main_force_ratio, 2),
            "retail_amount": round(retail_net, 2),
            "retail_ratio": round(retail_ratio, 2),
            "sentiment_score": round(sentiment_score, 2),
            "trend": trend,
            "strength": strength,
            "days": len(df),
            "daily_details": daily_details
        }
    
    def get_market_flow(self, trade_date: Optional[str] = None) -> Dict:
        """
        获取全市场资金流向汇总
        
        Args:
            trade_date: 交易日期，默认昨日
            
        Returns:
            {
                "total_net_amount": 全市场净流入,
                "total_main_force": 主力净流入,
                "total_retail": 散户净流入,
                "sentiment": "偏多"/"偏空"/"中性",
                "top_inflow": [净流入TOP10],
                "top_outflow": [净流出TOP10]
            }
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        df = self.client.get_moneyflow(trade_date=trade_date)
        
        if df.empty:
            logger.warning(f"未获取到 {trade_date} 的市场资金流向数据")
            return {}
        
        # 计算汇总
        total_net = df['net_mf_amount'].sum()
        total_main = (df['buy_elg_amount'] + df['buy_lg_amount'] - 
                      df['sell_elg_amount'] - df['sell_lg_amount']).sum()
        total_retail = (df['buy_sm_amount'] - df['sell_sm_amount']).sum()
        
        # 情绪判断
        if total_main > 0:
            sentiment = "偏多"
        elif total_main < -100000:  # 10亿
            sentiment = "偏空"
        else:
            sentiment = "中性"
        
        # 净流入TOP10
        top_inflow = df.nlargest(10, 'net_mf_amount')[['ts_code', 'net_mf_amount', 'net_mf_vol']]
        top_inflow_list = [
            {
                "rank": i+1,
                "ts_code": row['ts_code'],
                "net_amount": round(row['net_mf_amount'], 2),
                "net_volume": int(row['net_mf_vol'])
            }
            for i, (_, row) in enumerate(top_inflow.iterrows())
        ]
        
        # 净流出TOP10
        top_outflow = df.nsmallest(10, 'net_mf_amount')[['ts_code', 'net_mf_amount', 'net_mf_vol']]
        top_outflow_list = [
            {
                "rank": i+1,
                "ts_code": row['ts_code'],
                "net_amount": round(row['net_mf_amount'], 2),
                "net_volume": int(row['net_mf_vol'])
            }
            for i, (_, row) in enumerate(top_outflow.iterrows())
        ]
        
        return {
            "trade_date": trade_date,
            "total_net_amount": round(total_net, 2),
            "total_main_force": round(total_main, 2),
            "total_retail": round(total_retail, 2),
            "sentiment": sentiment,
            "stock_count": len(df),
            "top_inflow": top_inflow_list,
            "top_outflow": top_outflow_list
        }
    
    def analyze_watchlist(
        self,
        watchlist: List[str],
        days: int = 1
    ) -> List[Dict]:
        """
        分析持仓列表资金流向
        
        Args:
            watchlist: 股票代码列表
            days: 分析天数
            
        Returns:
            每只股票的流向分析结果列表
        """
        results = []
        for code in watchlist:
            try:
                result = self.analyze_stock(code, days)
                results.append(result)
            except Exception as e:
                logger.error(f"分析 {code} 资金流向失败: {e}")
                results.append(self._empty_result(code))
        
        # 按主力净流入排序
        results.sort(key=lambda x: x.get('main_force_amount', 0), reverse=True)
        return results
    
    def generate_alert(
        self,
        watchlist: List[str],
        alert_threshold: float = 5000  # 万元
    ) -> List[Dict]:
        """
        生成资金流向异动预警
        
        Args:
            watchlist: 监控股票列表
            alert_threshold: 预警阈值（万元）
            
        Returns:
            预警列表
        """
        alerts = []
        
        for code in watchlist:
            try:
                result = self.analyze_stock(code, days=1)
                
                # 主力大幅流入预警
                if result['main_force_amount'] > alert_threshold:
                    alerts.append({
                        "ts_code": code,
                        "type": "主力流入",
                        "amount": result['main_force_amount'],
                        "message": f"{code} 主力净流入 {result['main_force_amount']:.0f} 万元"
                    })
                
                # 主力大幅流出预警
                elif result['main_force_amount'] < -alert_threshold:
                    alerts.append({
                        "ts_code": code,
                        "type": "主力流出",
                        "amount": result['main_force_amount'],
                        "message": f"{code} 主力净流出 {abs(result['main_force_amount']):.0f} 万元"
                    })
                
                # 散户流入预警（反向指标）
                if result['retail_amount'] > alert_threshold * 1.5:
                    alerts.append({
                        "ts_code": code,
                        "type": "散户涌入",
                        "amount": result['retail_amount'],
                        "message": f"{code} 散户净流入 {result['retail_amount']:.0f} 万元（谨慎）"
                    })
                    
            except Exception as e:
                logger.error(f"生成 {code} 预警失败: {e}")
        
        # 按金额绝对值排序
        alerts.sort(key=lambda x: abs(x['amount']), reverse=True)
        return alerts
    
    def calculate_sentiment_index(self, trade_date: Optional[str] = None) -> Dict:
        """
        计算市场情绪指数
        
        Args:
            trade_date: 交易日期
            
        Returns:
            {
                "index": 情绪指数(0-100),
                "level": "极度恐慌"/"恐慌"/"谨慎"/"中性"/"乐观"/"极度乐观",
                "description": 描述,
                "factors": 因子分解
            }
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        df = self.client.get_moneyflow(trade_date=trade_date)
        
        if df.empty:
            return {"index": 50, "level": "中性", "description": "无数据"}
        
        # 计算各项指标
        # 1. 主力净流入占比
        main_net = (df['buy_elg_amount'] + df['buy_lg_amount'] - 
                    df['sell_elg_amount'] - df['sell_lg_amount']).sum()
        total_main = (df['buy_elg_amount'] + df['buy_lg_amount'] + 
                      df['sell_elg_amount'] + df['sell_lg_amount']).sum()
        main_ratio = (main_net / total_main * 100) if total_main > 0 else 0
        
        # 2. 超大单占比（最敏感的资金）
        elg_net = (df['buy_elg_amount'] - df['sell_elg_amount']).sum()
        total_elg = (df['buy_elg_amount'] + df['sell_elg_amount']).sum()
        elg_ratio = (elg_net / total_elg * 100) if total_elg > 0 else 0
        
        # 3. 上涨家数资金流向占比
        positive_net = df[df['net_mf_amount'] > 0]['net_mf_amount'].sum()
        negative_net = abs(df[df['net_mf_amount'] < 0]['net_mf_amount'].sum())
        flow_ratio = positive_net / (positive_net + negative_net) * 100 if (positive_net + negative_net) > 0 else 50
        
        # 综合情绪指数 (0-100)
        # 权重: 主力 40%, 超大单 30%, 流向分布 30%
        sentiment_index = (main_ratio * 0.4 + elg_ratio * 0.3 + (flow_ratio - 50) * 0.3 + 50)
        sentiment_index = max(0, min(100, sentiment_index))
        
        # 情绪等级
        if sentiment_index >= 80:
            level = "极度乐观"
        elif sentiment_index >= 65:
            level = "乐观"
        elif sentiment_index >= 55:
            level = "偏乐观"
        elif sentiment_index >= 45:
            level = "中性"
        elif sentiment_index >= 35:
            level = "偏谨慎"
        elif sentiment_index >= 20:
            level = "恐慌"
        else:
            level = "极度恐慌"
        
        return {
            "index": round(sentiment_index, 2),
            "level": level,
            "description": f"市场情绪{level}，主力净流入占比{main_ratio:.1f}%",
            "factors": {
                "main_force_ratio": round(main_ratio, 2),
                "extra_large_ratio": round(elg_ratio, 2),
                "flow_distribution": round(flow_ratio, 2)
            },
            "trade_date": trade_date
        }
    
    def _empty_result(self, ts_code: str) -> Dict:
        """返回空结果"""
        return {
            "ts_code": ts_code,
            "net_mf_amount": 0,
            "net_mf_volume": 0,
            "main_force_amount": 0,
            "main_force_ratio": 0,
            "retail_amount": 0,
            "retail_ratio": 0,
            "sentiment_score": 0,
            "trend": "未知",
            "strength": "无",
            "days": 0,
            "daily_details": []
        }


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    try:
        analyzer = MoneyFlowAnalyzer()
        
        # 测试单只股票分析
        print("\n=== 单只股票资金流向分析 ===")
        result = analyzer.analyze_stock("000001.SZ", days=3)
        print(f"股票: {result['ts_code']}")
        print(f"净流入: {result['net_mf_amount']:.2f} 万元")
        print(f"主力净流入: {result['main_force_amount']:.2f} 万元 ({result['main_force_ratio']:.1f}%)")
        print(f"情绪评分: {result['sentiment_score']:.1f}")
        print(f"趋势: {result['trend']}({result['strength']})")
        
        # 测试市场情绪指数
        print("\n=== 市场情绪指数 ===")
        sentiment = analyzer.calculate_sentiment_index()
        print(f"情绪指数: {sentiment['index']:.1f}")
        print(f"情绪等级: {sentiment['level']}")
        print(f"描述: {sentiment['description']}")
        
    except Exception as e:
        print(f"测试失败: {e}")
