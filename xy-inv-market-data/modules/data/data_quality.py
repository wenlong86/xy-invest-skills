#!/usr/bin/env python3
"""
向阳投资大脑 — 数据质量管理模块
功能：
1. 多数据源抓取（AKShare + 腾讯API + 新浪财经）
2. 数据验证（多源对比、异常值检测）
3. 数据质量评分（完整性、准确性、时效性）
4. 数据清洗（缺失值、重复值处理）
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class DataSourceManager:
    """多数据源管理器"""
    
    @staticmethod
    def fetch_us_stock(symbol: str) -> Optional[List[Dict]]:
        """使用 Yahoo Finance 获取美股数据"""
        try:
            import yfinance as yf
            import pandas as pd
            
            # 使用 yfinance 获取历史数据
            stock = yf.Ticker(symbol)
            hist = stock.history(period="5y")  # 获取5年历史数据
            
            if hist is None or len(hist) == 0:
                return None
            
            result = []
            for date, row in hist.iterrows():
                result.append({
                    "date": date.strftime("%Y%m%d"),
                    "open": float(row['Open']),
                    "close": float(row['Close']),
                    "low": float(row['Low']),
                    "high": float(row['High']),
                    "volume": float(row['Volume']),
                    "source": "yfinance"
                })
                
            return result
            
        except Exception as e:
            print(f"  Yahoo Finance错误: {e}")
            return None
    
    @staticmethod
    def fetch_akshare_etf(code: str) -> Optional[List[Dict]]:
        """使用AKShare获取A股ETF数据"""
        try:
            import akshare as ak
            df = ak.fund_etf_hist_em(symbol=code, period="daily", start_date="20230101", adjust="qfq")
            if df is None or len(df) == 0:
                return None
            
            result = []
            for _, row in df.iterrows():
                result.append({
                    "date": row['日期'].replace('-', ''),
                    "open": float(row['开盘']),
                    "close": float(row['收盘']),
                    "low": float(row['最低']),
                    "high": float(row['最高']),
                    "volume": float(row['成交量']),
                    "source": "akshare"
                })
            return result
        except Exception as e:
            print(f"  AKShare ETF错误: {e}")
            return None
    
    @staticmethod
    def fetch_akshare_stock(code: str) -> Optional[List[Dict]]:
        """使用AKShare获取A股股票数据"""
        try:
            import akshare as ak
            df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date="20230101", adjust="qfq")
            if df is None or len(df) == 0:
                return None
            
            result = []
            for _, row in df.iterrows():
                result.append({
                    "date": row['日期'].replace('-', ''),
                    "open": float(row['开盘']),
                    "close": float(row['收盘']),
                    "low": float(row['最低']),
                    "high": float(row['最高']),
                    "volume": float(row['成交量']),
                    "source": "akshare"
                })
            return result
        except Exception as e:
            print(f"  AKShare股票错误: {e}")
            return None
    
    @staticmethod
    def fetch_tencent_hk(code: str) -> Optional[List[Dict]]:
        """使用腾讯API获取港股数据"""
        try:
            url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,500,qfq"
            r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=15)
            data = r.json()
            
            if not data or 'data' not in data:
                return None
            
            # ============================================================
            # 修改日期：2026-05-18
            # 修改人：小龙 🦞
            # 问题现象：腾讯港股API报错 'list' object has no attribute 'keys'
            # 解决方案：检查 data['data'] 的类型，如果是列表则返回None
            # 重要警示：腾讯API返回格式不一致，必须做类型检查！
            if not isinstance(data['data'], dict):
                return None
            
            keys = list(data['data'].keys())
            if not keys:
                return None
            
            klines = data['data'][keys[0]].get('day', [])
            
            result = []
            for item in klines:
                if len(item) >= 5:
                    result.append({
                        "date": item[0].replace('-', '') if '-' in str(item[0]) else item[0],
                        "open": float(item[1]),
                        "close": float(item[2]),
                        "low": float(item[4]),
                        "high": float(item[3]),
                        "volume": float(item[5]) if len(item) > 5 else 0,
                        "source": "tencent"
                    })
            return result
        except Exception as e:
            print(f"  腾讯API错误: {e}")
            return None
    
    @staticmethod
    def fetch_sina_stock(code: str) -> Optional[List[Dict]]:
        """使用新浪财经获取A股数据（备用）"""
        try:
            # 新浪财经API
            if code.startswith('6'):
                url = f"http://hq.sinajs.cn/list=sh{code}"
            else:
                url = f"http://hq.sinajs.cn/list=sz{code}"
            
            r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=10)
            text = r.text
            
            if 'var hq_str_' not in text or len(text) < 50:
                return None
            
            # 解析数据（只获取最新一天的数据）
            data_str = text.split('"')[1]
            if not data_str:
                return None
            
            parts = data_str.split(',')
            if len(parts) < 30:
                return None
            
            # 新浪财经只提供最新数据，这里简化处理
            return None  # 新浪财经API不适合获取历史数据
        except Exception as e:
            print(f"  新浪财经错误: {e}")
            return None
    
    @staticmethod
    def fetch_tencent_a_stock(code: str) -> Optional[List[Dict]]:
        """使用腾讯API获取A股数据（优化版）"""
        try:
            # A股代码格式转换
            # 如果code已经包含sh/sz前缀，直接使用
            if code.startswith('sh') or code.startswith('sz'):
                tencent_code = code
            # 否则根据首字符判断添加前缀
            elif code.startswith('6'):
                tencent_code = f"sh{code}"
            else:
                tencent_code = f"sz{code}"
            
            url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,,,500,qfq"
            r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=15)
            data = r.json()
            
            if not data or 'data' not in data:
                return None
            
            # ============================================================
            # 修改日期：2026-05-18
            # 修改人：小龙 🦞
            # 问题现象：腾讯A股API报错 'list' object has no attribute 'keys'
            # 解决方案：检查 data['data'] 的类型，如果是列表则返回None
            # 重要警示：腾讯API返回格式不一致，必须做类型检查！
            if not isinstance(data['data'], dict):
                return None
            
            keys = list(data['data'].keys())
            if not keys:
                return None
            
            klines = data['data'][keys[0]].get('qfqday', data['data'][keys[0]].get('day', []))
            
            result = []
            for item in klines:
                if len(item) >= 5:
                    result.append({
                        "date": item[0].replace('-', '') if '-' in str(item[0]) else item[0],
                        "open": float(item[1]),
                        "close": float(item[2]),
                        "low": float(item[4]),
                        "high": float(item[3]),
                        "volume": float(item[5]) if len(item) > 5 else 0,
                        "source": "tencent_a"
                    })
            return result
        except Exception as e:
            print(f"  腾讯A股API错误: {e}")
            return None
    
    @staticmethod
    def fetch_tencent_realtime(code: str) -> Optional[Dict]:
        """
        使用腾讯财经API获取实时行情（无需安装，HTTP请求）
        
        Args:
            code: 股票代码（带前缀）
                  A股: sh600690, sz300750
                  港股: hk00700
        
        Returns:
            {
                "code": str,
                "name": str,
                "price": float,
                "change_pct": float,
                "volume": float,
                "source": "tencent_realtime"
            }
        """
        try:
            url = f'http://qt.gtimg.cn/q={code}'
            r = requests.get(url, headers={'User-Agent':'Mozilla/5.0'}, timeout=10)
            
            if r.status_code != 200 or len(r.text) < 20:
                return None
            
            # 解析返回的数据（格式：v_sz300750="1~宁德时代~300750~436.00~..."）
            data = r.text.split('~')
            
            if len(data) > 35:
                return {
                    "code": code,
                    "name": data[1],
                    "price": float(data[3]) if data[3] else 0,
                    "change_pct": float(data[32]) if data[32] else 0,
                    "volume": float(data[6]) if data[6] else 0,
                    "source": "tencent_realtime"
                }
            
            return None
        except Exception as e:
            print(f"  腾讯实时行情API错误: {e}")
            return None
    
    @staticmethod
    def fetch_eastmoney_stock(code: str) -> Optional[List[Dict]]:
        """使用东方财富获取A股数据（第三备用）"""
        try:
            # 东方财富API
            if code.startswith('6'):
                secid = f"1.{code}"
            else:
                secid = f"0.{code}"
            
            url = f"http://push2his.eastmoney.com/api/qt/stock/kline/get?secid={secid}&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57&klt=101&fqt=1&end=20500101&lmt=500"
            r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=15)
            data = r.json()
            
            if not data or 'data' not in data or not data['data']:
                return None
            
            klines = data['data'].get('klines', [])
            if not klines:
                return None
            
            result = []
            for item in klines:
                parts = item.split(',')
                if len(parts) >= 7:
                    result.append({
                        "date": parts[0].replace('-', ''),
                        "open": float(parts[1]),
                        "close": float(parts[2]),
                        "high": float(parts[3]),
                        "low": float(parts[4]),
                        "volume": float(parts[5]),
                        "source": "eastmoney"
                    })
            return result
        except Exception as e:
            print(f"  东方财富API错误: {e}")
            return None


class DataValidator:
    """数据验证器"""
    
    @staticmethod
    def validate_price_data(data: List[Dict]) -> Dict:
        """
        验证价格数据
        
        Returns:
            {
                "is_valid": True/False,
                "issues": ["问题1", "问题2"],
                "score": 0-100
            }
        """
        issues = []
        score = 100
        
        if not data or len(data) == 0:
            return {"is_valid": False, "issues": ["数据为空"], "score": 0}
        
        # 1. 检查数据完整性（至少100条）
        if len(data) < 100:
            issues.append(f"数据不足: {len(data)}条（建议≥100条）")
            score -= 20
        
        # 2. 检查价格异常（价格为0或负数）
        for item in data:
            if item.get('close', 0) <= 0:
                issues.append("存在价格为0或负数的数据")
                score -= 10
                break
        
        # 3. 检查涨跌幅异常（单日涨跌幅超过20%）
        for i in range(1, len(data)):
            prev_close = data[i-1].get('close', 0)
            curr_close = data[i].get('close', 0)
            
            if prev_close > 0:
                change_pct = abs((curr_close - prev_close) / prev_close * 100)
                if change_pct > 20:
                    issues.append(f"存在涨跌幅异常的数据（{change_pct:.1f}%）")
                    score -= 5
                    break
        
        # 4. 检查日期连续性
        dates = [item['date'] for item in data]
        dates_sorted = sorted(dates)
        if dates != dates_sorted:
            issues.append("日期不连续或未排序")
            score -= 5
        
        # 5. 检查重复日期
        if len(dates) != len(set(dates)):
            issues.append("存在重复日期的数据")
            score -= 10
        
        return {
            "is_valid": len(issues) == 0,
            "issues": issues,
            "score": max(0, score)
        }
    
    @staticmethod
    def compare_multi_source(datas: Dict[str, List[Dict]]) -> Dict:
        """
        对比多个数据源的结果
        
        Args:
            datas: {"akshare": [...], "tencent": [...], ...}
        
        Returns:
            {
                "is_consistent": True/False,
                "best_source": "akshare",
                "comparison": {...}
            }
        """
        if not datas:
            return {"is_consistent": False, "best_source": None, "comparison": {}}
        
        # 过滤掉None值
        valid_datas = {k: v for k, v in datas.items() if v and len(v) > 0}
        
        if not valid_datas:
            return {"is_consistent": False, "best_source": None, "comparison": {}}
        
        # 如果只有一个数据源，直接返回
        if len(valid_datas) == 1:
            source = list(valid_datas.keys())[0]
            return {"is_consistent": True, "best_source": source, "comparison": {}}
        
        # 对比多个数据源
        # 选择数据量最多的作为最佳数据源
        best_source = max(valid_datas.keys(), key=lambda k: len(valid_datas[k]))
        
        # 对比最新数据
        latest_data = {}
        for source, data in valid_datas.items():
            if data:
                latest = data[-1]
                latest_data[source] = {
                    "date": latest['date'],
                    "close": latest['close']
                }
        
        # 检查一致性（最新日期和价格是否一致）
        dates = [d['date'] for d in latest_data.values()]
        closes = [d['close'] for d in latest_data.values()]
        
        is_consistent = len(set(dates)) == 1 and max(closes) - min(closes) < max(closes) * 0.01
        
        return {
            "is_consistent": is_consistent,
            "best_source": best_source,
            "comparison": latest_data
        }


class DataQualityScorer:
    """数据质量评分器"""
    
    @staticmethod
    def calculate_quality_score(data: List[Dict], validation_result: Dict) -> Dict:
        """
        计算数据质量评分
        
        Returns:
            {
                "total_score": 0-100,
                "completeness": 0-100,  # 完整性
                "accuracy": 0-100,      # 准确性
                "timeliness": 0-100,    # 时效性
                "grade": "A/B/C/D/F"
            }
        """
        if not data or len(data) == 0:
            return {
                "total_score": 0,
                "completeness": 0,
                "accuracy": 0,
                "timeliness": 0,
                "grade": "F"
            }
        
        # 1. 完整性评分（数据量、字段完整性）
        completeness = 100
        if len(data) < 100:
            completeness -= 30
        elif len(data) < 200:
            completeness -= 10
        
        # 检查字段完整性
        required_fields = ['date', 'open', 'close', 'high', 'low', 'volume']
        for item in data:
            if not all(field in item for field in required_fields):
                completeness -= 20
                break
        
        # 2. 准确性评分（基于验证结果）
        accuracy = validation_result.get('score', 100)
        
        # 3. 时效性评分（最新数据的日期）
        timeliness = 100
        latest_date = data[-1].get('date', '')
        if latest_date:
            try:
                latest_dt = datetime.strptime(latest_date, '%Y%m%d')
                days_ago = (datetime.now() - latest_dt).days
                
                if days_ago > 7:
                    timeliness -= 50
                elif days_ago > 3:
                    timeliness -= 20
                elif days_ago > 1:
                    timeliness -= 10
            except:
                timeliness -= 30
        
        # 总分（加权平均）
        total_score = completeness * 0.4 + accuracy * 0.4 + timeliness * 0.2
        
        # 评级
        if total_score >= 90:
            grade = "A"
        elif total_score >= 80:
            grade = "B"
        elif total_score >= 70:
            grade = "C"
        elif total_score >= 60:
            grade = "D"
        else:
            grade = "F"
        
        return {
            "total_score": round(total_score, 1),
            "completeness": round(completeness, 1),
            "accuracy": round(accuracy, 1),
            "timeliness": round(timeliness, 1),
            "grade": grade
        }


class DataCleaner:
    """数据清洗器"""
    
    @staticmethod
    def clean_data(data: List[Dict]) -> List[Dict]:
        """
        清洗数据
        - 去除重复数据
        - 填充缺失值
        - 修正异常值
        """
        if not data:
            return []
        
        # 1. 去除重复数据（按日期）
        seen_dates = set()
        cleaned_data = []
        
        for item in data:
            date = item.get('date')
            if date and date not in seen_dates:
                seen_dates.add(date)
                cleaned_data.append(item)
        
        # 2. 按日期排序
        cleaned_data.sort(key=lambda x: x['date'])
        
        # 3. 检查并修正异常值（价格为0或负数）
        for i, item in enumerate(cleaned_data):
            # 如果价格为0或负数，用前一天的价格替代
            if item.get('close', 0) <= 0:
                if i > 0 and cleaned_data[i-1].get('close', 0) > 0:
                    item['close'] = cleaned_data[i-1]['close']
                    item['open'] = cleaned_data[i-1]['close']
                    item['high'] = cleaned_data[i-1]['close']
                    item['low'] = cleaned_data[i-1]['close']
        
        return cleaned_data


# 测试代码
if __name__ == "__main__":
    print("="*60)
    print("🧪 测试数据质量管理模块")
    print("="*60)
    
    # 测试数据源管理器
    print("\n测试1: 多数据源获取")
    manager = DataSourceManager()
    
    # 测试AKShare
    print("  测试AKShare ETF...")
    etf_data = manager.fetch_akshare_etf("159352")
    if etf_data:
        print(f"  ✅ AKShare ETF: {len(etf_data)}条")
    
    # 测试数据验证器
    print("\n测试2: 数据验证")
    validator = DataValidator()
    
    if etf_data:
        validation = validator.validate_price_data(etf_data)
        print(f"  验证结果: {validation}")
    
    # 测试数据质量评分器
    print("\n测试3: 数据质量评分")
    scorer = DataQualityScorer()
    
    if etf_data:
        quality = scorer.calculate_quality_score(etf_data, validation)
        print(f"  质量评分: {quality}")
    
    print("\n" + "="*60)
    print("✅ 测试完成")
    print("="*60)
