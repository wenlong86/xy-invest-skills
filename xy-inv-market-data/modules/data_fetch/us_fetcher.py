#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
美股数据抓取器
主用接口：AKShare stock_us_daily
备用接口：新浪财经美股实时API
"""

import akshare as ak
import requests
import pandas as pd
from typing import Optional, Dict, List
from datetime import datetime
import time

class USFetcher:
    """美股数据抓取器"""
    
    def __init__(self):
        self.source_status = {
            'akshare_us': '✅ 主用（用户验证通过）',
            'sina_us': '⚠️ 备用（实时）',
            'yfinance': '❌ 429限流',
            'eastmoney_us': '❌ 返回空'
        }
    
    def fetch(self, symbol: str, adjust: str = 'qfq') -> Optional[pd.DataFrame]:
        """
        抓取美股历史数据
        
        Args:
            symbol: 美股代码（如VTV、VWO等）
            adjust: 复权类型（qfq前复权，''不复权）
        
        Returns:
            DataFrame: date, open, close, high, low, volume
        """
        try:
            # 主用接口：AKShare stock_us_daily（用户验证通过）
            df = ak.stock_us_daily(symbol=symbol, adjust=adjust)
            
            if df is not None and not df.empty:
                # 标准化列名（AKShare返回的列名已经是英文）
                # date, open, close, high, low, volume
                
                # 转换日期格式
                if 'date' in df.columns:
                    df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y%m%d')
                else:
                    # 如果没有date列，使用索引
                    df = df.reset_index()
                    df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y%m%d')
                
                df['source'] = 'akshare_us'
                
                return df
            
            return None
        
        except Exception as e:
            print(f"AKShare美股接口失败: {e}")
            return None
    
    def fetch_realtime(self, symbol: str) -> Optional[Dict]:
        """
        抓取美股实时行情（新浪财经备用接口）
        
        Args:
            symbol: 美股代码
        
        Returns:
            Dict: 实时行情数据
        """
        try:
            # 备用接口：新浪财经美股实时API
            url = f"https://hq.sinajs.cn/list=gb_{symbol.lower()}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://finance.sina.com.cn'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            data_text = response.text
            
            # 解析数据
            if 'var hq_str_gb_' in data_text and '=' in data_text:
                start = data_text.index('"') + 1
                end = data_text.rindex('"')
                data_str = data_text[start:end]
                
                parts = data_str.split(',')
                
                if len(parts) >= 8:
                    return {
                        'name': parts[0],
                        'close': float(parts[1]),
                        'change': float(parts[2]),
                        'datetime': parts[3],
                        'change_pct': float(parts[4]),
                        'open': float(parts[5]),
                        'high': float(parts[6]),
                        'low': float(parts[7]),
                        'source': 'sina_us'
                    }
            
            return None
        
        except Exception as e:
            print(f"新浪美股接口失败: {e}")
            return None
    
    def get_source_status(self) -> Dict[str, str]:
        """获取数据源状态"""
        return self.source_status
