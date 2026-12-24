#!/usr/bin/env python3
"""
实时行情数据获取模块
使用腾讯实时盘口API获取最新价格
"""

import requests
import json
import os
from datetime import datetime
from typing import Dict, List, Optional

# 腾讯实时行情API
TENCENT_QUOTE_URL = "https://qt.gtimg.cn/q="

# 标的代码映射（名称 -> 腾讯代码）
STOCK_CODES = {
    # A股
    "A500ETF南方": "sz159352",
    "科创50ETF": "sh588000",
    "医疗ETF华宝": "sh512170",
    "消费ETF汇添富": "sz159928",
    "电力ETF": "sz159611",
    "红利低波ETF": "sh512890",
    "自由现金流ETF": "sh511800",
    "海尔智家": "sh600690",
    "平安银行": "sz000001",
    "十年国债ETF": "sh511260",
    "北方华创": "sz002371",
    "澜起科技": "sh688008",
    "工业富联": "sh601138",
    "立讯精密": "sz002475",
    "宁德时代": "sz300750",
    "汇川技术": "sz300124",
    "思源电气": "sz002028",
    "蓝晓科技": "sz300487",
    "宁波银行": "sz002142",
    "恒瑞医药": "sh600276",
    "长江电力": "sh600900",
    
    # 港股
    "腾讯控股": "hk00700",
    "盈富基金": "hk02800",
    "安硕恒生科技": "hk03067",
    "ASMPT": "hk00522",
    "创科实业": "hk00669",
    "中通快递": "hk02057",
    "紫金矿业": "hk02899",
    "华新水泥": "hk06655",
    "英矽智能": "hk03696",
    "华润置地": "hk01109",
    
    # 美股（美股已收盘，用昨日数据）
    "VOO标普500": "usVOO",
    "SCHD高股息": "usSCHD",
    "KWEB": "usKWEB",
    "CWEB": "usCWEB",
    "VTV": "usVTV",
    "VEA": "usVEA",
    "VWO": "usVWO",
    "XLK": "usXLK",
    "XLV": "usXLV",
}


def fetch_realtime_quotes(symbols: List[str] = None) -> Dict[str, Dict]:
    """
    获取实时行情数据
    
    Returns:
        {标的名称: {
            'price': 最新价,
            'open': 开盘价,
            'prev_close': 昨收,
            'high': 最高价,
            'low': 最低价,
            'volume': 成交量,
            'change_pct': 涨跌幅%,
            'time': 数据时间
        }}
    """
    if symbols is None:
        symbols = list(STOCK_CODES.keys())
    
    # 构建代码列表
    codes = []
    for symbol in symbols:
        if symbol in STOCK_CODES:
            codes.append(STOCK_CODES[symbol])
    
    if not codes:
        return {}
    
    try:
        url = TENCENT_QUOTE_URL + ",".join(codes)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        r = requests.get(url, headers=headers, timeout=10)
        
        if r.status_code != 200:
            print(f"❌ API请求失败: {r.status_code}")
            return {}
        
        # 解析腾讯API返回的数据
        # 格式: v_sh688008="1~澜起科技-K~...";
        result = {}
        
        for line in r.text.strip().split(';'):
            if not line or '="' not in line:
                continue
            
            try:
                # 提取代码和数据
                code_part = line.split('="')[0]
                data_part = line.split('="')[1].strip('"')
                
                fields = data_part.split('~')
                if len(fields) < 45:
                    continue
                
                # 腾讯API字段映射
                # fields[1]: 名称
                # fields[2]: 代码
                # fields[3]: 当前价
                # fields[4]: 昨收
                # fields[5]: 今开
                # fields[6]: 成交量(手)
                # fields[33]: 最高价
                # fields[34]: 最低价
                # fields[32]: 涨跌幅%
                
                name = fields[1]
                price = float(fields[3]) if fields[3] else 0
                prev_close = float(fields[4]) if fields[4] else 0
                open_price = float(fields[5]) if fields[5] else 0
                volume = int(fields[6]) if fields[6] else 0
                high = float(fields[33]) if fields[33] else 0
                low = float(fields[34]) if fields[34] else 0
                
                # 计算涨跌幅
                if prev_close > 0:
                    change_pct = (price / prev_close - 1) * 100
                else:
                    change_pct = 0
                
                # 找到对应的标的名称
                symbol_name = None
                for sym, code in STOCK_CODES.items():
                    if code in code_part:
                        symbol_name = sym
                        break
                
                if symbol_name:
                    result[symbol_name] = {
                        'price': round(price, 2),
                        'open': round(open_price, 2),
                        'prev_close': round(prev_close, 2),
                        'high': round(high, 2),
                        'low': round(low, 2),
                        'volume': volume,
                        'change_pct': round(change_pct, 2),
                        'time': datetime.now().strftime('%H:%M:%S')
                    }
            except Exception as e:
                continue
        
        return result
    
    except Exception as e:
        print(f"❌ 获取实时数据失败: {str(e)[:40]}")
        return {}


def get_realtime_change(symbol: str) -> Optional[Dict]:
    """获取单个标的实时变动"""
    data = fetch_realtime_quotes([symbol])
    return data.get(symbol)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        symbol = sys.argv[1]
        data = get_realtime_change(symbol)
        if data:
            print(f"\n📊 {symbol} 实时行情")
            print("-" * 40)
            for key, value in data.items():
                print(f"  {key}: {value}")
        else:
            print(f"❌ 无法获取 {symbol} 的数据")
    else:
        # 测试获取所有标的
        print("🔄 获取实时行情数据...\n")
        data = fetch_realtime_quotes()
        
        print(f"✅ 成功获取 {len(data)} 只标的")
        print("\n涨幅TOP5:")
        
        sorted_data = sorted(data.items(), key=lambda x: x[1]['change_pct'], reverse=True)
        for symbol, info in sorted_data[:5]:
            emoji = "🚀" if info['change_pct'] > 0 else "📉"
            print(f"{emoji} {symbol}: {info['change_pct']:+.2f}% (¥{info['price']})")
