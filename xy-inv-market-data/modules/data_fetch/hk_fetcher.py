#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
港股数据抓取器
主用接口：腾讯财经港股API
备用接口：AKShare港股
"""

import requests
import pandas as pd
from typing import Optional, Dict, List
from datetime import datetime, timedelta
import time

class HKFetcher:
    """港股数据抓取器"""
    
    def __init__(self):
        self.source_status = {
            'tencent_hk': '✅ 主用',
            'akshare_hk': '⚠️ 备用'
        }
    
    def fetch(self, code: str, years: int = 5) -> Optional[pd.DataFrame]:
        """
        抓取港股历史数据
        
        Args:
            code: 港股代码（带hk前缀，如hk00700）
            years: 需要查询的年数
        
        Returns:
            DataFrame: date, open, close, high, low, volume
        """
        try:
            # 主用接口：腾讯财经港股API
            data = self._fetch_tencent_hk(code, years)
            
            if data is not None and len(data) > 0:
                df = pd.DataFrame(data)
                return df
            
            return None
        
        except Exception as e:
            print(f"腾讯港股接口失败: {e}")
            return None
    
    def _fetch_tencent_hk(self, code: str, years: int = 5) -> Optional[List[Dict]]:
        """
        使用腾讯财经港股API获取历史数据
        
        Args:
            code: 港股代码（带hk前缀，如hk00700）
            years: 需要查询的年数
        
        Returns:
            历史数据列表
        """
        all_data = []
        
        # 腾讯API每次最多返回约250条数据（1年）
        # 分批查询：第1批获取最近1年，第2批获取前1年，以此类推
        
        for year in range(1, years + 1):
            limit = 250
            
            # 构建URL（前复权）- 注意：code已经带hk前缀
            # 正确格式：param=hk00700,day,,,250,qfq（有3个逗号）
            url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,{limit},qfq'
            
            try:
                r = requests.get(url, headers={'User-Agent':'Mozilla/5.0'}, timeout=15)
                data = r.json()
                
                # 解析数据
                if isinstance(data, dict) and 'data' in data:
                    keys = list(data['data'].keys())
                    if keys:
                        klines = data['data'][keys[0]].get('day', [])
                        
                        if klines:
                            for item in klines:
                                if len(item) >= 5:
                                    all_data.append({
                                        "date": item[0],
                                        "open": float(item[1]),
                                        "close": float(item[2]),
                                        "high": float(item[3]),
                                        "low": float(item[4]),
                                        "volume": float(item[5]) if len(item) > 5 else 0,
                                        "source": "tencent_hk"
                                    })
                        else:
                            break
                else:
                    break
            
            except Exception as e:
                print(f"  批次{year}错误: {str(e)[:30]}")
                break
            
            time.sleep(0.5)
        
        # 去重并排序
        if all_data:
            seen = set()
            unique_data = []
            for item in all_data:
                if item['date'] not in seen:
                    seen.add(item['date'])
                    unique_data.append(item)
            
            unique_data.sort(key=lambda x: x['date'])
            
            return unique_data
        
        return None
    
    def get_source_status(self) -> Dict[str, str]:
        """获取数据源状态"""
        return self.source_status
