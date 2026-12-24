#!/usr/bin/env python3
"""
全量A股情绪监控模块
数据来源：新浪财经 A股全量API
覆盖：沪深A股约5000只
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Tuple


def fetch_all_a_shares_sina() -> Tuple[int, int, Dict]:
    """
    获取全量A股涨跌数据
    
    Returns:
        (up_count, down_count, details)
        up_count: 上涨家数
        down_count: 下跌家数
        details: 详细数据
    """
    up_total = 0
    down_total = 0
    flat_total = 0
    
    # 需要分别请求沪A和深A
    markets = [
        ("hs_a", "沪A"),
        ("sz_a", "深A")
    ]
    
    all_stocks = []
    
    for node, name in markets:
        page = 1
        market_up = 0
        market_down = 0
        
        while True:
            try:
                url = "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"
                params = {
                    "node": node,
                    "page": str(page),
                    "num": "100",
                    "sort": "symbol_order",
                    "asc": "1"
                }
                headers = {"User-Agent": "Mozilla/5.0"}
                
                r = requests.get(url, params=params, headers=headers, timeout=15)
                
                if r.status_code != 200:
                    break
                
                try:
                    data = r.json()
                except:
                    # JSONP格式处理
                    text = r.text
                    if '(' in text:
                        json_str = text[text.find('(')+1:text.rfind(')')]
                        data = json.loads(json_str)
                    else:
                        data = []
                
                if not isinstance(data, list) or len(data) == 0:
                    break
                
                # 统计涨跌
                for stock in data:
                    percent = float(stock.get('changepercent', 0))  # 修复：使用正确的字段名
                    if percent > 0:
                        market_up += 1
                    elif percent < 0:
                        market_down += 1
                    
                    all_stocks.append({
                        "symbol": stock.get('symbol'),
                        "name": stock.get('name'),
                        "percent": percent,
                        "price": float(stock.get('trade', 0)),
                        "volume": int(stock.get('volume', 0))
                    })
                
                print(f"  {name} 第{page}页: {len(data)}只")
                
                if len(data) < 100:
                    break
                
                page += 1
                time.sleep(0.5)  # 避免请求过快
                
            except Exception as e:
                print(f"  错误: {str(e)[:40]}")
                break
        
        up_total += market_up
        down_total += market_down
        print(f"  {name}合计: 涨{market_up} / 跌{market_down}")
    
    # 计算平盘
    flat_total = len(all_stocks) - up_total - down_total
    
    return {
        "up": up_total,
        "down": down_total,
        "flat": flat_total,
        "total": len(all_stocks),
        "timestamp": datetime.now().isoformat(),
        "top_risers": sorted(all_stocks, key=lambda x: x['percent'], reverse=True)[:10],
        "top_fallers": sorted(all_stocks, key=lambda x: x['percent'])[:10]
    }


def calculate_sentiment_score(data: Dict) -> Dict:
    """
    计算情绪评分
    """
    total = data['total']
    up = data['up']
    down = data['down']
    flat = data['flat']
    
    if total == 0:
        return {"score": 50, "level": "中性", "description": "无数据"}
    
    # 基础得分：上涨比例 * 100
    base_score = (up / total) * 100
    
    # 调整因子
    up_down_ratio = up / down if down > 0 else 999
    
    # 最终得分（0-100）
    if up_down_ratio > 2:
        sentiment = "极度乐观"
        emoji = "🚀"
    elif up_down_ratio > 1.5:
        sentiment = "乐观"
        emoji = "📈"
    elif up_down_ratio > 1:
        sentiment = "偏多"
        emoji = "🟢"
    elif up_down_ratio > 0.67:
        sentiment = "偏空"
        emoji = "🔴"
    elif up_down_ratio > 0.5:
        sentiment = "悲观"
        emoji = "📉"
    else:
        sentiment = "极度悲观"
        emoji = "💥"
    
    return {
        "score": round(base_score, 1),
        "level": sentiment,
        "emoji": emoji,
        "up_down_ratio": round(up_down_ratio, 2),
        "description": f"{emoji} {sentiment} ({up}/{down}/{flat})"
    }


def save_sentiment_data(data: Dict, sentiment: Dict):
    """保存情绪数据"""
    import os
    
    output_dir = "~/market-data/sentiment"
    os.makedirs(os.path.expanduser(output_dir), exist_ok=True)
    
    filename = datetime.now().strftime("%Y%m%d_%H%M") + "_sentiment.json"
    filepath = os.path.join(os.path.expanduser(output_dir), filename)
    
    result = {
        **data,
        **sentiment,
        "update_time": datetime.now().isoformat()
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    return filepath


if __name__ == "__main__":
    print("="*60)
    print("📊 全量A股情绪监控")
    print("="*60)
    print("\n⏳ 正在获取数据（约需1-2分钟）...\n")
    
    data = fetch_all_a_shares_sina()
    
    print(f"\n{'='*60}")
    print("📈 统计结果")
    print("="*60)
    print(f"总股票数: {data['total']}")
    print(f"上涨: {data['up']} 🟢")
    print(f"下跌: {data['down']} 🔴")
    print(f"平盘: {data['flat']} ⚪")
    
    sentiment = calculate_sentiment_score(data)
    print(f"\n情绪评分: {sentiment['score']}/100")
    print(f"情绪级别: {sentiment['description']}")
    print(f"涨跌比: {sentiment['up_down_ratio']}")
    
    # 保存
    filepath = save_sentiment_data(data, sentiment)
    print(f"\n💾 已保存: {filepath}")
    
    # 显示TOP涨跌
    print(f"\n{'='*60}")
    print("📊 TOP5 涨幅")
    print("="*60)
    for i, s in enumerate(data['top_risers'][:5], 1):
        print(f"{i}. {s['name']}: +{s['percent']:.2f}%")
    
    print(f"\n{'='*60}")
    print("📊 TOP5 跌幅")
    print("="*60)
    for i, s in enumerate(data['top_fallers'][:5], 1):
        print(f"{i}. {s['name']}: {s['percent']:.2f}%")
