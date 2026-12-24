# -*- coding: utf-8 -*-
"""
龙虎榜监控器
追踪游资/机构动向，发现市场热点

核心功能:
1. 每日龙虎榜摘要
2. 机构席位追踪
3. 游资动向分析
4. 连续上榜监控
5. 模式识别（机构接力/游资接力/分歧）
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import pandas as pd
import numpy as np

from .client import TushareClient

logger = logging.getLogger(__name__)


class TopListMonitor:
    """龙虎榜监控器"""
    
    # 知名游资营业部（部分示例）
    FAMOUS_YOUZI = [
        "东方财富证券拉萨东环路第一营业部",
        "东方财富证券拉萨团结路第一营业部",
        "东方财富证券拉萨团结路第二营业部",
        "华泰证券深圳益田路营业部",
        "国泰君安证券上海江苏路营业部",
        "中信证券上海溧阳路营业部",
        "中国银河证券绍兴营业部",
        "国金证券上海奉贤区金碧路营业部",
    ]
    
    # 知名机构席位
    INSTITUTIONAL_SEATS = [
        "机构专用",
        "深股通专用",
        "沪股通专用",
    ]
    
    def __init__(self, client: Optional[TushareClient] = None, token: Optional[str] = None):
        """初始化龙虎榜监控器"""
        if client:
            self.client = client
        elif token:
            self.client = TushareClient(token)
        else:
            self.client = TushareClient()
    
    def get_daily_summary(
        self,
        trade_date: Optional[str] = None
    ) -> Dict:
        """
        获取每日龙虎榜摘要
        
        Args:
            trade_date: 交易日期
            
        Returns:
            {
                "trade_date": 交易日期,
                "total_count": 上榜股票数,
                "total_amount": 总成交额(亿),
                "hot_sectors": [热门板块],
                "top_buyers": [买入最多营业部],
                "top_sellers": [卖出最多营业部],
                "institutional_favorites": [机构净买入],
                "youzi_favorites": [游资活跃股],
                "continuous_listing": [连续上榜股票],
                "stocks": [股票明细]
            }
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        # 获取龙虎榜数据
        df = self.client.get_top_list(trade_date=trade_date)
        
        if df.empty:
            logger.warning(f"未获取到 {trade_date} 的龙虎榜数据")
            return self._empty_summary(trade_date)
        
        # 获取机构明细
        inst_df = self.client.get_top_inst(trade_date=trade_date)
        
        # 统计总成交额
        total_amount = df['amount'].sum() / 10000 if 'amount' in df.columns else 0  # 亿元
        
        # 按上榜原因分类
        reasons = df['reason'].value_counts().to_dict() if 'reason' in df.columns else {}
        
        # 分析营业部活跃度
        branch_activity = self._analyze_branches(inst_df)
        
        # 机构偏好
        inst_favorites = self._get_institutional_favorites(inst_df, df)
        
        # 游资活跃股
        youzi_favorites = self._get_youzi_favorites(inst_df, df)
        
        # 股票明细
        stocks = self._get_stock_details(df, inst_df)
        
        return {
            "trade_date": trade_date,
            "total_count": len(df),
            "total_amount": round(total_amount, 2),
            "reasons": reasons,
            "hot_sectors": list(set([s.get('sector', '未知') for s in stocks]))[:5],
            "top_buyers": branch_activity.get('top_buyers', []),
            "top_sellers": branch_activity.get('top_sellers', []),
            "institutional_favorites": inst_favorites,
            "youzi_favorites": youzi_favorites,
            "stocks": stocks
        }
    
    def track_stock(
        self,
        ts_code: str,
        days: int = 5
    ) -> Dict:
        """
        追踪个股连续上榜情况
        
        Args:
            ts_code: 股票代码
            days: 追踪天数
            
        Returns:
            {
                "ts_code": 股票代码,
                "listing_count": 上榜次数,
                "last_date": 最后上榜日期,
                "pattern": 模式识别,
                "details": [每日明细]
            }
        """
        ts_code = self.client.to_tscode(ts_code)
        
        # 获取历史数据
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days * 2)
        
        # 由于API限制，需要逐日获取
        details = []
        current = end_date
        
        while current >= start_date and len(details) < days:
            trade_date = current.strftime('%Y%m%d')
            df = self.client.get_top_list(trade_date=trade_date, ts_code=ts_code)
            
            if not df.empty:
                details.append({
                    "trade_date": trade_date,
                    "close": df.iloc[0].get('close'),
                    "pct_change": df.iloc[0].get('pct_change'),
                    "amount": df.iloc[0].get('amount'),
                    "reason": df.iloc[0].get('reason')
                })
            
            current -= timedelta(days=1)
        
        # 识别模式
        pattern = self._identify_pattern(details)
        
        return {
            "ts_code": ts_code,
            "listing_count": len(details),
            "last_date": details[0]['trade_date'] if details else None,
            "pattern": pattern,
            "details": details
        }
    
    def monitor_watchlist(
        self,
        watchlist: List[str]
    ) -> List[Dict]:
        """
        监控持仓列表是否上榜
        
        Args:
            watchlist: 持仓股票列表
            
        Returns:
            上榜股票列表
        """
        trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        listed_stocks = []
        for ts_code in watchlist:
            try:
                result = self.track_stock(ts_code, days=1)
                if result['listing_count'] > 0:
                    listed_stocks.append({
                        "ts_code": ts_code,
                        "listing_count": result['listing_count'],
                        "pattern": result['pattern'],
                        "last_date": result['last_date'],
                        "detail": result['details'][0] if result['details'] else {}
                    })
            except Exception as e:
                logger.error(f"监控 {ts_code} 失败: {e}")
        
        return listed_stocks
    
    def identify_patterns(
        self,
        trade_date: Optional[str] = None
    ) -> List[Dict]:
        """
        识别龙虎榜模式
        
        Args:
            trade_date: 交易日期
            
        Returns:
            模式列表
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        # 获取龙虎榜和机构明细
        df = self.client.get_top_list(trade_date=trade_date)
        inst_df = self.client.get_top_inst(trade_date=trade_date)
        
        if df.empty or inst_df.empty:
            return []
        
        patterns = []
        
        for ts_code in df['ts_code'].unique():
            try:
                pattern = self._analyze_stock_pattern(ts_code, df, inst_df)
                if pattern['type'] != '普通':
                    patterns.append(pattern)
            except Exception as e:
                logger.warning(f"分析 {ts_code} 模式失败: {e}")
        
        # 按重要性排序
        pattern_order = {
            "机构接力": 1,
            "机构游资分歧": 2,
            "游资接力": 3,
            "机构大额买入": 4,
            "游资主导": 5
        }
        patterns.sort(key=lambda x: pattern_order.get(x['type'], 99))
        
        return patterns[:10]  # 返回TOP10
    
    def _analyze_branches(self, inst_df: pd.DataFrame) -> Dict:
        """分析营业部活跃度"""
        if inst_df.empty:
            return {"top_buyers": [], "top_sellers": []}
        
        # 买入额TOP10
        buyers = inst_df.groupby('exalter')['buy_amount'].sum().sort_values(ascending=False).head(10)
        top_buyers = [
            {"name": name, "amount": round(amount / 10000, 2)}  # 亿元
            for name, amount in buyers.items()
        ]
        
        # 卖出额TOP10
        sellers = inst_df.groupby('exalter')['sell_amount'].sum().sort_values(ascending=False).head(10)
        top_sellers = [
            {"name": name, "amount": round(amount / 10000, 2)}
            for name, amount in sellers.items()
        ]
        
        return {
            "top_buyers": top_buyers,
            "top_sellers": top_sellers
        }
    
    def _get_institutional_favorites(self, inst_df: pd.DataFrame, top_df: pd.DataFrame) -> List[Dict]:
        """获取机构净买入股票"""
        if inst_df.empty:
            return []
        
        # 筛选机构专用席位
        inst_seats = inst_df[inst_df['exalter'].isin(self.INSTITUTIONAL_SEATS)]
        
        # 计算每个股票的机构净买入
        inst_net = inst_seats.groupby('ts_code').apply(
            lambda x: (x['buy_amount'] - x['sell_amount']).sum()
        ).sort_values(ascending=False)
        
        favorites = []
        for ts_code, net_amount in inst_net.head(10).items():
            if net_amount > 0:
                # 获取股票信息
                stock_info = top_df[top_df['ts_code'] == ts_code]
                if not stock_info.empty:
                    favorites.append({
                        "ts_code": ts_code,
                        "name": stock_info.iloc[0].get('name', ts_code),
                        "net_buy": round(net_amount / 10000, 2),  # 亿元
                        "pct_change": stock_info.iloc[0].get('pct_change'),
                        "reason": stock_info.iloc[0].get('reason')
                    })
        
        return favorites
    
    def _get_youzi_favorites(self, inst_df: pd.DataFrame, top_df: pd.DataFrame) -> List[Dict]:
        """获取游资活跃股票"""
        if inst_df.empty:
            return []
        
        # 筛选知名游资营业部
        youzi_seats = inst_df[inst_df['exalter'].isin(self.FAMOUS_YOUZI)]
        
        # 计算每个股票的游资净买入
        youzi_net = youzi_seats.groupby('ts_code').apply(
            lambda x: (x['buy_amount'] - x['sell_amount']).sum()
        ).sort_values(ascending=False)
        
        favorites = []
        for ts_code, net_amount in youzi_net.head(10).items():
            if net_amount > 0:
                stock_info = top_df[top_df['ts_code'] == ts_code]
                if not stock_info.empty:
                    favorites.append({
                        "ts_code": ts_code,
                        "name": stock_info.iloc[0].get('name', ts_code),
                        "net_buy": round(net_amount / 10000, 2),
                        "pct_change": stock_info.iloc[0].get('pct_change'),
                        "reason": stock_info.iloc[0].get('reason')
                    })
        
        return favorites
    
    def _get_stock_details(self, df: pd.DataFrame, inst_df: pd.DataFrame) -> List[Dict]:
        """获取股票详细龙虎榜信息"""
        stocks = []
        
        for _, row in df.iterrows():
            ts_code = row['ts_code']
            
            # 获取该股票的营业部明细
            stock_inst = inst_df[inst_df['ts_code'] == ts_code]
            
            # 计算机构净买入
            inst_net = 0
            if not stock_inst.empty:
                inst_buy = stock_inst[stock_inst['exalter'] == '机构专用']['buy_amount'].sum()
                inst_sell = stock_inst[stock_inst['exalter'] == '机构专用']['sell_amount'].sum()
                inst_net = inst_buy - inst_sell
            
            stocks.append({
                "ts_code": ts_code,
                "name": row.get('name', ts_code),
                "close": row.get('close'),
                "pct_change": row.get('pct_change'),
                "amount": round(row.get('amount', 0) / 10000, 2) if row.get('amount') else 0,
                "reason": row.get('reason'),
                "inst_net": round(inst_net / 10000, 2),
                "has_inst": inst_net != 0
            })
        
        # 按机构净买入排序
        stocks.sort(key=lambda x: x['inst_net'], reverse=True)
        return stocks
    
    def _identify_pattern(self, details: List[Dict]) -> str:
        """识别连续上榜模式"""
        if not details:
            return "未上榜"
        
        if len(details) >= 3:
            return "连续强势"
        elif len(details) == 2:
            return "二次上榜"
        else:
            return "单次上榜"
    
    def _analyze_stock_pattern(
        self,
        ts_code: str,
        top_df: pd.DataFrame,
        inst_df: pd.DataFrame
    ) -> Dict:
        """分析单只股票龙虎榜模式"""
        stock_inst = inst_df[inst_df['ts_code'] == ts_code]
        stock_top = top_df[top_df['ts_code'] == ts_code]
        
        if stock_top.empty:
            return {"ts_code": ts_code, "type": "普通"}
        
        # 计算机构买卖
        inst_buy = stock_inst[stock_inst['exalter'] == '机构专用']['buy_amount'].sum()
        inst_sell = stock_inst[stock_inst['exalter'] == '机构专用']['sell_amount'].sum()
        inst_net = inst_buy - inst_sell
        
        # 计算游资买卖
        youzi_buy = stock_inst[stock_inst['exalter'].isin(self.FAMOUS_YOUZI)]['buy_amount'].sum()
        youzi_sell = stock_inst[stock_inst['exalter'].isin(self.FAMOUS_YOUZI)]['sell_amount'].sum()
        youzi_net = youzi_buy - youzi_sell
        
        # 识别模式
        if inst_net > 5000 and youzi_net > 5000:  # 都大于5000万
            pattern_type = "机构游资共振"
        elif inst_net > 10000 and youzi_net < -5000:
            pattern_type = "机构游资分歧"
        elif inst_net < -5000 and youzi_net > 10000:
            pattern_type = "机构游资分歧"
        elif inst_net > 10000:
            pattern_type = "机构大额买入"
        elif youzi_net > 10000:
            pattern_type = "游资主导"
        elif inst_net > 5000:
            pattern_type = "机构净买入"
        elif youzi_net > 5000:
            pattern_type = "游资活跃"
        else:
            pattern_type = "普通"
        
        return {
            "ts_code": ts_code,
            "name": stock_top.iloc[0].get('name', ts_code),
            "type": pattern_type,
            "pct_change": stock_top.iloc[0].get('pct_change'),
            "inst_net": round(inst_net / 10000, 2),
            "youzi_net": round(youzi_net / 10000, 2),
            "amount": round(stock_top.iloc[0].get('amount', 0) / 10000, 2)
        }
    
    def _empty_summary(self, trade_date: str) -> Dict:
        """返回空摘要"""
        return {
            "trade_date": trade_date,
            "total_count": 0,
            "total_amount": 0,
            "reasons": {},
            "hot_sectors": [],
            "top_buyers": [],
            "top_sellers": [],
            "institutional_favorites": [],
            "youzi_favorites": [],
            "stocks": []
        }


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    try:
        monitor = TopListMonitor()
        
        # 测试每日摘要
        print("\n=== 龙虎榜每日摘要 ===")
        summary = monitor.get_daily_summary()
        print(f"上榜股票数: {summary['total_count']}")
        print(f"总成交额: {summary['total_amount']:.2f} 亿元")
        print(f"\n机构净买入TOP3:")
        for stock in summary['institutional_favorites'][:3]:
            print(f"  {stock['name']}: +{stock['net_buy']:.0f}万 ({stock['pct_change']}%)")
        
        # 测试模式识别
        print("\n=== 龙虎榜模式识别 ===")
        patterns = monitor.identify_patterns()
        for p in patterns[:5]:
            print(f"  {p['name']}: {p['type']} (机构净买:{p['inst_net']:.0f}万)")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
