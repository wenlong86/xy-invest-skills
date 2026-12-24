#!/usr/bin/env python3
"""
实时行情异动监控（V2.0 - 使用真实实时数据）
盘中价格异动（±5%）实时推送飞书
"""

import json
import os
import sys
from datetime import datetime
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from realtime_quote import fetch_realtime_quotes

ALERT_LOG = os.path.expanduser("~/xy-investment-brain/logs/realtime_alerts.json")
os.makedirs(os.path.dirname(ALERT_LOG), exist_ok=True)

# 监控标的
STOCKS = [
    "腾讯控股", "宁德时代", "阿里巴巴", "北方华创", "澜起科技",
    "工业富联", "立讯精密", "汇川技术", "创科实业", "紫金矿业",
    "海尔智家", "平安银行", "恒瑞医药", "长江电力"
]

THRESHOLD = 5.0  # 异动阈值±5%


def is_alerted_today(symbol: str, direction: str) -> bool:
    """检查今天是否已提醒过该标的的同方向异动"""
    if not os.path.exists(ALERT_LOG):
        return False
    
    try:
        with open(ALERT_LOG, 'r') as f:
            logs = json.load(f)
        
        today = datetime.now().strftime('%Y-%m-%d')
        for log in logs:
            if (log['date'] == today and 
                log['symbol'] == symbol and 
                log['direction'] == direction):
                return True
        return False
    except:
        return False


def record_alert(symbol: str, change_pct: float, direction: str):
    """记录提醒"""
    logs = []
    if os.path.exists(ALERT_LOG):
        try:
            with open(ALERT_LOG, 'r') as f:
                logs = json.load(f)
        except:
            pass
    
    logs.append({
        'date': datetime.now().strftime('%Y-%m-%d'),
        'time': datetime.now().strftime('%H:%M:%S'),
        'symbol': symbol,
        'change_pct': change_pct,
        'direction': direction
    })
    
    # 只保留最近30天
    from datetime import timedelta
    cutoff = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    logs = [l for l in logs if l['date'] >= cutoff]
    
    with open(ALERT_LOG, 'w') as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


def check_realtime_alerts() -> List[Dict]:
    """检查实时异动"""
    print("🔄 正在获取实时行情数据...")
    
    # 获取实时数据
    realtime_data = fetch_realtime_quotes(STOCKS)
    
    if not realtime_data:
        print("❌ 无法获取实时数据")
        return []
    
    print(f"✅ 成功获取 {len(realtime_data)} 只标的实时数据\n")
    
    alerts = []
    
    for symbol, data in realtime_data.items():
        change_pct = data['change_pct']
        
        # 检查是否超过阈值
        if abs(change_pct) >= THRESHOLD:
            direction = 'up' if change_pct > 0 else 'down'
            
            # 检查今天是否已提醒
            if not is_alerted_today(symbol, direction):
                alerts.append({
                    'symbol': symbol,
                    'price': data['price'],
                    'open': data['open'],
                    'prev_close': data['prev_close'],
                    'high': data['high'],
                    'low': data['low'],
                    'change_pct': change_pct,
                    'time': data['time'],
                    'direction': direction
                })
                record_alert(symbol, change_pct, direction)
    
    return alerts


def format_alert_message(alerts: List[Dict]) -> str:
    """格式化提醒消息"""
    if not alerts:
        return ""
    
    lines = []
    lines.append("🚨 **实时异动提醒** 🚨")
    lines.append(f"⏰ {datetime.now().strftime('%H:%M')}")
    lines.append(f"📊 基于实时行情数据")
    lines.append("")
    
    for alert in alerts:
        emoji = "🚀" if alert['direction'] == 'up' else "📉"
        arrow = "📈" if alert['direction'] == 'up' else "📉"
        lines.append(f"{emoji} **{alert['symbol']}** {arrow}")
        lines.append(f"   最新价: ¥{alert['price']}")
        lines.append(f"   涨跌幅: **{alert['change_pct']:+.2f}%**")
        lines.append(f"   开盘价: ¥{alert['open']}")
        lines.append(f"   昨收价: ¥{alert['prev_close']}")
        lines.append(f"   最高: ¥{alert['high']} / 最低: ¥{alert['low']}")
        lines.append("")
    
    lines.append("— 向阳投资大脑 🧠 实时监控 —")
    return "\n".join(lines)


def run_monitor_once():
    """运行一次监控"""
    alerts = check_realtime_alerts()
    if alerts:
        message = format_alert_message(alerts)
        print(message)
        return message
    else:
        print(f"✅ 暂无异动（所有标的波动<{THRESHOLD}%）")
        return None


if __name__ == "__main__":
    import sys
    
    print("=" * 60)
    print("📈 实时异动监控 V2.0")
    print("=" * 60)
    print(f"监控标的: {len(STOCKS)}只")
    print(f"异动阈值: ±{THRESHOLD}%")
    print(f"当前时间: {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 60)
    print()
    
    message = run_monitor_once()
    
    if message:
        print("\n" + "=" * 60)
        print("✅ 已发现异动，可推送飞书")
        print("=" * 60)
