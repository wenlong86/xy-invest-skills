#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股数据抓取器
主用接口：AKShare
备用接口：新浪财经

⚠️ REQ-005 指数抓取Bug修复记录（2026-05-14 小树）：
    - 问题现象：fetch_stock('sh000001') 抓取的是平安银行(000001)的数据，不是上证指数
    - 根本原因：'sh'开头的指数代码传给 ak.stock_zh_a_hist() 时，AKShare不认前缀，
               只拿数字部分 000001，于是变成了个股000001
    - 正确做法：指数必须用 ak.stock_zh_index_daily() 专用接口
    - 修复方案：
      1) 新增 fetch_index() 函数：专门处理 sh/sz 开头的指数
      2) fetch_stock() 函数：自动识别 sh/sz 开头的参数，自动路由到 fetch_index()
         确保旧代码不改调用也能获得正确结果
"""

import akshare as ak
import requests
import pandas as pd
from typing import Optional, Dict, List
from datetime import datetime

class AShareFetcher:
    """A股数据抓取器"""
    
    def __init__(self):
        self.source_status = {
            'akshare_etf': '✅ 主用',
            'akshare_stock': '✅ 主用',
            'akshare_index': '✅ 主用',
            'sina': '⚠️ 备用'
        }
    
    def fetch_etf(self, code: str, period: str = 'daily') -> Optional[pd.DataFrame]:
        """
        抓取ETF历史数据
        
        Args:
            code: ETF代码（如159352）
            period: 周期（daily）
        
        Returns:
            DataFrame: date, open, close, high, low, volume
        """
        try:
            # 主用接口：AKShare ETF（正确接口：fund_etf_hist_em）
            df = ak.fund_etf_hist_em(symbol=code, period=period, start_date="20230101", adjust="qfq")
            
            if df is not None and not df.empty:
                # 标准化列名
                df = df.rename(columns={
                    '日期': 'date',
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume'
                })
                
                # 转换日期格式
                df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y%m%d')
                
                return df
            
            return None
        
        except Exception as e:
            print(f"AKShare ETF接口失败: {e}")
            return None
    
    def fetch_index(self, code: str, period: str = 'daily') -> Optional[pd.DataFrame]:
        """
        抓取A股指数历史数据（REQ-005新增指数专用接口）
        
        ⚠️ 为什么要单独做这个函数？
        - 问题：ak.stock_zh_a_hist() 传 'sh000001' 时不认前缀，只拿数字部分000001，
               结果变成了平安银行个股，不是上证指数！Bug根源！
        - 正确：指数必须用 ak.stock_zh_index_daily() 专用接口，接受完整的 sh/sz 前缀
        
        Args:
            code: 指数代码，必须带市场前缀：sh=上海, sz=深圳
                  例：上证指数=sh000001，深证成指=sz399001，创业板=sz399006
        
        Returns:
            DataFrame: date, open, close, high, low, volume
        """
        try:
            # REQ-005 正确的指数专用接口
            df = ak.stock_zh_index_daily(symbol=code)
            
            if df is not None and not df.empty:
                # 标准化列名
                df = df.rename(columns={
                    '日期': 'date',
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume'
                })
                
                # 转换日期格式
                df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y%m%d')
                
                return df
            
            return None
        
        except Exception as e:
            print(f"AKShare指数专用接口失败: {e}")
            return None
    
    def fetch_stock(self, code: str, adjust: str = 'qfq') -> Optional[pd.DataFrame]:
        """
        抓取股票历史数据（REQ-005已加固：自动识别sh/sz开头的指数代码并路由到正确接口）
        
        ⚠️ REQ-005 Bug兼容逻辑：
           如果传入的code是 sh 或 sz 开头的6位数字 = 是指数
           → 自动路由到 fetch_index() 专用接口，不必修改调用方代码也能防止：
              上证指数代码sh000001被误当成个股000001平安银行抓回来
        
        Args:
            code: 股票代码（如000001）或指数代码（sh000001自动路由）
            adjust: 复权类型（qfq前复权，hfq后复权，''不复权）
        
        Returns:
            DataFrame: date, open, close, high, low, volume
        """
        # REQ-005 指数自动路由：sh/sz + 6位数字 = 指数 = 去fetch_index()
        # 例: sh000001 sz399006 sh000300 符合这个规律
        if isinstance(code, str) and len(code) >= 8:
            if code.startswith('sh') or code.startswith('sz'):
                after_prefix = code[2:]
                if len(after_prefix) == 6 and after_prefix.isdigit():
                    return self.fetch_index(code)
        
        try:
            # 主用接口：AKShare股票
            df = ak.stock_zh_a_hist(symbol=code, period="daily", adjust=adjust, start_date="20200101")
            
            if df is not None and not df.empty:
                # 标准化列名
                df = df.rename(columns={
                    '日期': 'date',
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume'
                })
                
                # 转换日期格式
                df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y%m%d')
                
                return df
            
            return None
        
        except Exception as e:
            print(f"AKShare股票接口失败: {e}")
            return None
    
    def fetch_realtime(self, code: str) -> Optional[Dict]:
        """
        抓取实时行情（新浪财经备用接口）
        
        Args:
            code: 股票代码
        
        Returns:
            Dict: 实时行情数据
        """
        try:
            # 备用接口：新浪财经实时行情
            url = f"http://hq.sinajs.cn/list={code}"
            headers = {'User-Agent': 'Mozilla/5.0'}
            
            response = requests.get(url, headers=headers, timeout=10)
            data_text = response.text
            
            # 解析数据
            if 'var hq_str_' in data_text and '=' in data_text:
                start = data_text.index('"') + 1
                end = data_text.rindex('"')
                data_str = data_text[start:end]
                
                parts = data_str.split(',')
                
                if len(parts) >= 6:
                    return {
                        'name': parts[0],
                        'open': float(parts[1]),
                        'close': float(parts[3]),
                        'high': float(parts[4]),
                        'low': float(parts[5]),
                        'source': 'sina'
                    }
            
            return None
        
        except Exception as e:
            print(f"新浪实时接口失败: {e}")
            return None
    
    def get_source_status(self) -> Dict[str, str]:
        """获取数据源状态"""
        return self.source_status
