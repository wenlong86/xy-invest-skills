# -*- coding: utf-8 -*-
"""
Tushare API 客户端
封装 Tushare Pro 接口调用
"""

import os
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Union
import pandas as pd
import tushare as ts

logger = logging.getLogger(__name__)


class TushareClient:
    """Tushare Pro API 客户端"""
    
    def __init__(self, token: Optional[str] = None):
        """
        初始化 Tushare 客户端
        
        Args:
            token: Tushare Pro token，默认从环境变量 TUSHARE_TOKEN 读取
        """
        self.token = token or os.getenv("TUSHARE_TOKEN")
        if not self.token:
            raise ValueError(
                "Tushare token 未设置。请:\n"
                "1. 从 https://tushare.pro 注册获取 token\n"
                "2. 设置环境变量: export TUSHARE_TOKEN='your_token'\n"
                "3. 或在初始化时传入: TushareClient(token='your_token')"
            )
        
        try:
            self.pro = ts.pro_api(self.token)
            logger.info("✅ Tushare 客户端初始化成功")
        except Exception as e:
            logger.error(f"❌ Tushare 客户端初始化失败: {e}")
            raise
        
        # API 调用统计
        self.call_count = 0
        self.last_call_time = None
        self.min_interval = 0.5  # 最小调用间隔(秒)，避免频率限制
    
    def _rate_limit(self):
        """频率限制控制"""
        if self.last_call_time:
            elapsed = time.time() - self.last_call_time
            if elapsed < self.min_interval:
                time.sleep(self.min_interval - elapsed)
        self.last_call_time = time.time()
        self.call_count += 1
    
    def get_moneyflow(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        fields: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取资金流向数据
        
        Args:
            trade_date: 交易日期 (YYYYMMDD)，默认昨日
            ts_code: 股票代码 (如 '000001.SZ')，为空则取全市场
            start_date: 开始日期
            end_date: 结束日期
            fields: 指定字段，默认全部
            
        Returns:
            DataFrame 包含资金流向数据
            - buy_sm_vol/amount: 小单买入量/金额
            - buy_md_vol/amount: 中单买入量/金额
            - buy_lg_vol/amount: 大单买入量/金额
            - buy_elg_vol/amount: 特大单买入量/金额
            - net_mf_vol/amount: 净流入量/金额
        """
        self._rate_limit()
        
        if not trade_date and not ts_code and not start_date:
            # 默认取昨日数据
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        try:
            df = self.pro.moneyflow(
                ts_code=ts_code,
                trade_date=trade_date,
                start_date=start_date,
                end_date=end_date,
                fields=fields
            )
            logger.info(f"✅ 资金流向数据获取成功: {len(df)} 条记录")
            return df
        except Exception as e:
            logger.error(f"❌ 资金流向数据获取失败: {e}")
            return pd.DataFrame()
    
    def get_daily_basic(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None,
        fields: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取每日指标数据（估值数据）
        
        Args:
            trade_date: 交易日期 (YYYYMMDD)，默认昨日
            ts_code: 股票代码
            fields: 指定字段
            
        Returns:
            DataFrame 包含估值指标
            - pe_ttm: 滚动市盈率
            - pb: 市净率
            - ps_ttm: 滚动市销率
            - dv_ttm: 股息率(TTM)
            - total_mv: 总市值(万元)
            - turnover_rate: 换手率
        """
        self._rate_limit()
        
        if not trade_date and not ts_code:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        try:
            df = self.pro.daily_basic(
                ts_code=ts_code,
                trade_date=trade_date,
                fields=fields
            )
            logger.info(f"✅ 每日指标数据获取成功: {len(df)} 条记录")
            return df
        except Exception as e:
            logger.error(f"❌ 每日指标数据获取失败: {e}")
            return pd.DataFrame()
    
    def get_top_list(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取龙虎榜数据
        
        Args:
            trade_date: 交易日期
            ts_code: 股票代码
            
        Returns:
            DataFrame 包含龙虎榜数据
            - name: 股票名称
            - close: 收盘价
            - pct_change: 涨跌幅
            - reason: 上榜原因
            - amount: 成交额
            - buy_amount: 买入额
            - sell_amount: 卖出额
        """
        self._rate_limit()
        
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        try:
            df = self.pro.top_list(
                trade_date=trade_date,
                ts_code=ts_code
            )
            logger.info(f"✅ 龙虎榜数据获取成功: {len(df)} 条记录")
            return df
        except Exception as e:
            logger.error(f"❌ 龙虎榜数据获取失败: {e}")
            return pd.DataFrame()
    
    def get_top_inst(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None
    ) -> pd.DataFrame:
        """获取龙虎榜机构明细"""
        self._rate_limit()
        
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        try:
            df = self.pro.top_inst(
                trade_date=trade_date,
                ts_code=ts_code
            )
            logger.info(f"✅ 龙虎榜机构明细获取成功: {len(df)} 条记录")
            return df
        except Exception as e:
            logger.error(f"❌ 龙虎榜机构明细获取失败: {e}")
            return pd.DataFrame()
    
    def get_margin(
        self,
        trade_date: Optional[str] = None,
        exchange_id: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取融资融券数据
        
        Args:
            trade_date: 交易日期
            exchange_id: 交易所代码 (SSE/SZSE)
            
        Returns:
            DataFrame 包含融资融券数据
            - rzye: 融资余额
            - rqye: 融券余额
            - rzrqye: 融资融券余额
        """
        self._rate_limit()
        
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        try:
            df = self.pro.margin(
                trade_date=trade_date,
                exchange_id=exchange_id
            )
            logger.info(f"✅ 融资融券数据获取成功: {len(df)} 条记录")
            return df
        except Exception as e:
            logger.error(f"❌ 融资融券数据获取失败: {e}")
            return pd.DataFrame()
    
    def get_dividend(
        self,
        ts_code: Optional[str] = None,
        ann_date: Optional[str] = None,
        record_date: Optional[str] = None,
        ex_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取分红送股数据
        
        Args:
            ts_code: 股票代码
            ann_date: 公告日
            record_date: 股权登记日
            ex_date: 除权除息日
            
        Returns:
            DataFrame 包含分红数据
            - stk_div: 每股送转
            - cash_div: 每股分红(税后)
            - record_date: 股权登记日
            - ex_date: 除权除息日
            - pay_date: 派息日
        """
        self._rate_limit()
        
        try:
            df = self.pro.dividend(
                ts_code=ts_code,
                ann_date=ann_date,
                record_date=record_date,
                ex_date=ex_date
            )
            logger.info(f"✅ 分红数据获取成功: {len(df)} 条记录")
            return df
        except Exception as e:
            logger.error(f"❌ 分红数据获取失败: {e}")
            return pd.DataFrame()
    
    def get_stock_basic(
        self,
        exchange: Optional[str] = None,
        list_status: str = "L"
    ) -> pd.DataFrame:
        """
        获取股票基础信息
        
        Args:
            exchange: 交易所 (SSE/SZSE)
            list_status: 上市状态 (L上市/D退市/P暂停上市)
            
        Returns:
            DataFrame 包含股票基础信息
        """
        self._rate_limit()
        
        try:
            df = self.pro.stock_basic(
                exchange=exchange,
                list_status=list_status
            )
            logger.info(f"✅ 股票基础信息获取成功: {len(df)} 条记录")
            return df
        except Exception as e:
            logger.error(f"❌ 股票基础信息获取失败: {e}")
            return pd.DataFrame()
    
    def to_tscode(self, code: str) -> str:
        """
        将股票代码转换为 Tushare 格式
        
        Args:
            code: 股票代码 (如 '000001', '000001.SZ')
            
        Returns:
            Tushare 格式代码 (如 '000001.SZ')
        """
        if '.' in code:
            return code
        
        # 根据代码规则判断交易所
        if code.startswith(('600', '601', '603', '605', '688', '689')):
            return f"{code}.SH"
        elif code.startswith(('000', '001', '002', '003', '300', '301')):
            return f"{code}.SZ"
        elif code.startswith(('8', '4')):
            return f"{code}.BJ"
        else:
            logger.warning(f"无法识别交易所: {code}，默认使用.SZ")
            return f"{code}.SZ"
    
    def get_stats(self) -> Dict:
        """获取 API 调用统计"""
        return {
            "call_count": self.call_count,
            "token_configured": bool(self.token),
            "last_call_time": self.last_call_time
        }


# 测试代码
if __name__ == "__main__":
    import sys
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 测试客户端
    try:
        client = TushareClient()
        print("✅ 客户端初始化成功")
        
        # 测试获取股票基础信息
        stocks = client.get_stock_basic(exchange="SZSE")
        print(f"\n深交所股票数量: {len(stocks)}")
        print(stocks.head(3))
        
        # 测试代码转换
        print(f"\n代码转换测试:")
        print(f"  000001 -> {client.to_tscode('000001')}")
        print(f"  600000 -> {client.to_tscode('600000')}")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        sys.exit(1)
