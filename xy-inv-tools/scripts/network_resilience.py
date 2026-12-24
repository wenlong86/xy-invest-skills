#!/usr/bin/env python3
"""
网络容灾工具 v0.1
基于专项任务#3调研结论实现：
- resilient_request(): 带自动重试+指数退避+超时
- multi-source fallback: 主/备/腾讯替代 三层结构
- 按接口类型分类容灾：财务接口✅稳定 / 行情接口⚠️波动

👤 作者: 向阳投资大脑
📅 创建日期: 2026-05-15
📝 需求来源: SPECIAL_TASK_3_NETWORK_STABILITY.md

使用方法：
  from scripts.network.network_resilience import resilient_get, FALLBACK_SOURCES
  resp = resilient_get('https://datacenter.eastmoney.com', source_type='eastmoney')
"""

import os
import sys
import time
import json
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import urlparse

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

import requests
import pandas as pd
import numpy as np

CACHE_DIR = os.path.join(SKILL_DIR, 'data', 'network_cache')
os.makedirs(CACHE_DIR, exist_ok=True)

FALLBACK_SOURCES = {
    'eastmoney': [
        'https://datacenter.eastmoney.com',
        'https://push2.eastmoney.com',
        'https://web.ifzq.gtimg.cn',
    ],
    'akshare': [
        'ak.akfamily.xyz',
        'akshare.akfamily.xyz',
    ],
    'market_data': [
        'qt.gtimg.cn',
        'hq.sinajs.cn',
        'push2his.eastmoney.com',
    ],
    'financial': [
        'https://data.10jqka.com.cn',
        'https://stock.finance.sina.com.cn',
    ],
    'github': [
        'https://hub.nuaa.cf',
        'https://kgithub.com',
        'https://ghproxy.com',
        'https://github.com',
    ]
}

DEFAULT_TIMEOUT = 15
DEFAULT_RETRIES = 3
DEFAULT_EXP_BACKOFF = [1, 2, 4]

class NetworkCache:
    """网络请求缓存"""
    
    def __init__(self, cache_dir: str = CACHE_DIR):
        self.cache_dir = cache_dir
    
    def _get_cache_key(self, url: str, params: Dict = None) -> str:
        import hashlib
        key = url + json.dumps(params or {}, sort_keys=True)
        return hashlib.md5(key.encode('utf-8')).hexdigest()
    
    def get(self, url: str, params: Dict = None, ttl: int = 300) -> Optional[str]:
        cache_key = self._get_cache_key(url, params)
        cache_file = os.path.join(self.cache_dir, f'{cache_key}.json')
        
        if os.path.exists(cache_file):
            mtime = datetime.fromtimestamp(os.path.getmtime(cache_file))
            if datetime.now() - mtime < timedelta(seconds=ttl):
                try:
                    with open(cache_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        return data.get('content')
                except:
                    pass
        return None
    
    def set(self, url: str, content: str, params: Dict = None):
        cache_key = self._get_cache_key(url, params)
        cache_file = os.path.join(self.cache_dir, f'{cache_key}.json')
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'url': url,
                    'content': content,
                    'saved_at': datetime.now().isoformat()
                }, f, ensure_ascii=False)
        except:
            pass

cache = NetworkCache()

def resilient_request(
    url: str,
    method: str = 'GET',
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    exp_backoff: List[int] = None,
    fallback_urls: List[str] = None,
    source_type: str = None,
    use_cache: bool = False,
    cache_ttl: int = 300,
    **kwargs
) -> Optional[requests.Response]:
    """
    带自动重试+fallback的增强版网络请求
    
    Args:
        url: 主请求URL
        method: HTTP方法（GET/POST）
        timeout: 超时秒数（默认15秒，避免永久挂起）
        retries: 每个URL重试次数
        exp_backoff: 重试退避间隔（默认[1,2,4]秒）
        fallback_urls: 备用URL列表（按优先级顺序尝试）
        source_type: 数据源类型（使用预设FALLBACK_SOURCES）
        use_cache: 是否使用本地缓存
        cache_ttl: 缓存有效期秒数
        **kwargs: 传给requests的其他参数
    
    Returns:
        requests.Response 对象，全部失败返回None
    
    示例:
        # 基础用法
        resp = resilient_request('https://qt.gtimg.cn/q=sh600519', timeout=10)
        
        # 使用预设数据源
        resp = resilient_get('https://datacenter.eastmoney.com', source_type='eastmoney')
    """
    if exp_backoff is None:
        exp_backoff = DEFAULT_EXP_BACKOFF
    
    all_urls = [url]
    if fallback_urls:
        all_urls.extend(fallback_urls)
    elif source_type and source_type in FALLBACK_SOURCES:
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        path = parsed.path
        for fallback_base in FALLBACK_SOURCES[source_type]:
            if base_url not in fallback_base and fallback_base not in all_urls:
                pass
        all_urls.extend(FALLBACK_SOURCES[source_type])
    
    if use_cache:
        cached = cache.get(url, kwargs.get('params'), ttl=cache_ttl)
        if cached:
            mock_resp = requests.Response()
            mock_resp.status_code = 200
            mock_resp._content = cached.encode('utf-8')
            mock_resp.from_cache = True
            return mock_resp
    
    last_exception = None
    for url_idx, test_url in enumerate(all_urls):
        for retry in range(retries):
            try:
                if url_idx > 0 and '://' not in test_url:
                    pass
                else:
                    request_url = test_url if url_idx > 0 else url
                
                resp = requests.request(
                    method,
                    request_url,
                    timeout=timeout,
                    **kwargs
                )
                
                if resp.status_code == 200:
                    if use_cache:
                        cache.set(url, resp.text, kwargs.get('params'))
                    return resp
                elif resp.status_code in [404, 403]:
                    break
                
            except Exception as e:
                last_exception = e
                if retry < retries - 1:
                    sleep_time = exp_backoff[min(retry, len(exp_backoff) - 1)]
                    time.sleep(sleep_time)
    
    return None

def resilient_get(url: str, **kwargs) -> Optional[requests.Response]:
    return resilient_request(url, method='GET', **kwargs)

def resilient_post(url: str, **kwargs) -> Optional[requests.Response]:
    return resilient_request(url, method='POST', **kwargs)

def auto_retry(func):
    """装饰器：给函数增加自动重试能力"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        retries = kwargs.pop('retries', 3)
        for i in range(retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if i == retries - 1:
                    raise
                time.sleep(1 * (i + 1))
    return wrapper

class APIClient:
    """统一API客户端（基类）"""
    
    def __init__(self, source_type: str = None):
        self.source_type = source_type
    
    def get(self, url: str, **kwargs) -> Optional[requests.Response]:
        return resilient_get(url, source_type=self.source_type, **kwargs)
    
    def post(self, url: str, **kwargs) -> Optional[requests.Response]:
        return resilient_post(url, source_type=self.source_type, **kwargs)

class FinancialAPIClient(APIClient):
    """
    金融API专用容灾客户端
    
    容灾策略（基于调研结论）：
      - 财务数据：优先同花顺，稳定✅，备选东方财富
      - 行情数据：带缓存+备用源，波动⚠️
    
    使用示例:
        client = FinancialAPIClient()
        df = client.get_financial_data('600519')  # 自动容灾
    """
    
    def __init__(self):
        super().__init__('financial')
    
    def get_financial_data(self, stock_code: str) -> Optional[pd.DataFrame]:
        try:
            import akshare as ak
            
            stock_code = stock_code.replace('sh', '').replace('sz', '')
            
            try:
                df = ak.stock_financial_abstract_ths(symbol=stock_code)
                if df is not None and not df.empty:
                    return df
            except:
                pass
            
            try:
                df = ak.stock_profit_sheet_by_report_em(symbol=f'sh{stock_code}' if stock_code.startswith('6') else f'sz{stock_code}')
                return df
            except:
                pass
            
            return None
            
        except Exception as e:
            print(f"  ⚠️ 获取财务数据失败: {e}")
            return None

def check_connectivity(hosts: List[str] = None) -> Dict[str, bool]:
    """
    网络连通性检测
    
    Args:
        hosts: 要检测的主机名/URL列表
    
    Returns:
        {host: 是否连通}
    """
    if hosts is None:
        hosts = [
            'https://github.com',
            'https://qt.gtimg.cn',
            'https://push2.eastmoney.com',
            'https://pypi.org',
        ]
    
    results = {}
    for host in hosts:
        try:
            resp = resilient_get(host, timeout=5, retries=1)
            results[host] = resp is not None and resp.status_code < 500
        except:
            results[host] = False
    
    return results

def health_check() -> Dict:
    """
    网络健康全景检测
    
    Returns:
        包含各维度健康状态的字典
    """
    print("🔍 网络健康检测开始...")
    
    results = {
        'timestamp': datetime.now().isoformat(),
        'connectivity': check_connectivity(),
        'dns_ok': False,
        'github_ok': False,
        'pypi_ok': False,
        'financial_api_ok': False,
        'overall_score': 0
    }
    
    try:
        results['github_ok'] = results['connectivity'].get('https://github.com', False)
        results['pypi_ok'] = results['connectivity'].get('https://pypi.org', False)
        import socket
        socket.gethostbyname('github.com')
        results['dns_ok'] = True
    except:
        pass
    
    try:
        client = FinancialAPIClient()
        df = client.get_financial_data('600519')
        results['financial_api_ok'] = df is not None and not df.empty
    except:
        pass
    
    passed = sum([
        results['dns_ok'],
        results['github_ok'],
        results['pypi_ok'],
        results['financial_api_ok'],
    ])
    results['overall_score'] = int(passed / 4 * 100)
    
    print("=" * 50)
    print(f"📊 网络健康评分: {results['overall_score']}/100")
    print("-" * 50)
    print(f"  DNS解析:      {'✅ OK' if results['dns_ok'] else '❌ FAIL'}")
    print(f"  GitHub访问:   {'✅ OK' if results['github_ok'] else '❌ FAIL'}")
    print(f"  PyPI镜像:     {'✅ OK' if results['pypi_ok'] else '❌ FAIL'}")
    print(f"  财务API:      {'✅ OK' if results['financial_api_ok'] else '❌ FAIL'}")
    print("=" * 50)
    
    if results['overall_score'] >= 75:
        print("✅ 网络状态良好")
    elif results['overall_score'] >= 50:
        print("⚠️  网络部分异常，部分功能可能受影响")
    else:
        print("❌ 网络严重异常，请检查连接")
    
    return results

def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='网络容灾工具')
    parser.add_argument('--health-check', action='store_true', help='网络健康检测')
    parser.add_argument('--test', help='测试URL请求')
    parser.add_argument('--source-type', help='数据源类型(eastmoney/market_data/financial)')
    
    args = parser.parse_args()
    
    if args.health_check:
        health_check()
    elif args.test:
        print(f"🔍 测试请求: {args.test}")
        resp = resilient_get(args.test, source_type=args.source_type)
        if resp:
            print(f"✅ 请求成功 (status={resp.status_code})")
            print(f"内容长度: {len(resp.text)} 字符")
            if len(resp.text) > 200:
                print(f"内容预览: {resp.text[:200]}...")
            else:
                print(f"内容: {resp.text}")
        else:
            print(f"❌ 请求失败")
    else:
        parser.print_help()
        print("\n示例:")
        print("  python network_resilience.py --health-check")
        print("  python network_resilience.py --test 'https://qt.gtimg.cn/q=sh600519'")
        print("  python network_resilience.py --test 'https://github.com' --source-type github")


if __name__ == '__main__':
    main()
