#!/usr/bin/env python3
"""
止损自动提醒模块
监控持仓标的，触及止损线时推送飞书通知
"""

import os
import sys
import json
import requests
from datetime import datetime
from typing import List, Dict, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DATA_DIR = os.path.expanduser("~/market-data/daily")
CONFIG_FILE = os.path.expanduser("~/market-data/stop_loss_config.json")


def load_stop_loss_config() -> List[Dict]:
    """
    加载止损配置
    
    Returns:
        [{"symbol": "腾讯控股", "buy_price": 400, "stop_loss_pct": 0.08}, ...]
    """
    if not os.path.exists(CONFIG_FILE):
        # 默认配置示例
        default_config = [
            {"symbol": "腾讯控股", "buy_price": 400.0, "stop_loss_pct": 0.08, "notes": "持仓"},
            {"symbol": "宁德时代", "buy_price": 200.0, "stop_loss_pct": 0.08, "notes": "持仓"},
            {"symbol": "阿里巴巴", "buy_price": 90.0, "stop_loss_pct": 0.08, "notes": "持仓"},
        ]
        save_stop_loss_config(default_config)
        return default_config
    
    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_stop_loss_config(config: List[Dict]):
    """保存止损配置"""
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def get_current_price(symbol: str) -> Optional[float]:
    """
    获取当前价格
    从本地数据文件读取最新收盘价
    """
    filepath = os.path.join(DATA_DIR, f"{symbol}.json")
    if not os.path.exists(filepath):
        return None
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        klines = data.get('data', [])
        if not klines:
            return None
        
        # 返回最新收盘价
        latest = klines[-1]
        return float(latest.get('close', 0))
    except:
        return None


def check_stop_loss(config: Dict) -> Optional[Dict]:
    """
    检查是否触及止损线
    
    Returns:
        None - 未触及止损
        Dict - 触及止损的详细信息
    """
    symbol = config['symbol']
    buy_price = config['buy_price']
    stop_loss_pct = config['stop_loss_pct']
    
    current_price = get_current_price(symbol)
    if not current_price or current_price <= 0:
        return None
    
    # 计算亏损比例
    loss_pct = (current_price - buy_price) / buy_price
    
    # 检查是否触及止损
    if loss_pct <= -stop_loss_pct:
        return {
            "symbol": symbol,
            "buy_price": buy_price,
            "current_price": current_price,
            "loss_pct": loss_pct,
            "stop_loss_pct": stop_loss_pct,
            "triggered": True,
            "notes": config.get('notes', '')
        }
    
    return None


def format_alert_message(alerts: List[Dict]) -> str:
    """格式化提醒消息"""
    if not alerts:
        return ""
    
    lines = []
    lines.append("🚨 **止损提醒** 🚨")
    lines.append(f"\n检测时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"\n共有 **{len(alerts)}** 只标的触及止损线:\n")
    
    for i, alert in enumerate(alerts, 1):
        symbol = alert['symbol']
        buy = alert['buy_price']
        current = alert['current_price']
        loss = alert['loss_pct'] * 100
        
        lines.append(f"{i}. **{symbol}**")
        lines.append(f"   买入价: ¥{buy:.2f}")
        lines.append(f"   当前价: ¥{current:.2f}")
        lines.append(f"   亏损: **{loss:.2f}%** 🔴")
        lines.append(f"   止损线: -{alert['stop_loss_pct']*100:.0f}%")
        if alert.get('notes'):
            lines.append(f"   备注: {alert['notes']}")
        lines.append("")
    
    lines.append("💡 建议操作: 评估是否执行止损")
    
    return "\n".join(lines)


def send_feishu_alert(message: str) -> bool:
    """
    发送提醒到QQ
    直接推送到当前QQ对话
    """
    try:
        # 使用OpenClaw的message工具推送到QQ
        import subprocess
        
        # 构造推送命令（使用openclaw CLI或直接调用message工具）
        # 这里简化处理，实际应该在OpenClaw环境中调用message工具
        
        # 写入push_queue目录（v2规范路径）
        skill_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        queue_dir = os.path.join(skill_dir, "data", "openclaw", "_push", "queue")
        os.makedirs(queue_dir, exist_ok=True)
        
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"stop_loss_{timestamp}.txt"
        filepath = os.path.join(queue_dir, filename)
        
        # 写入消息
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(message)
        
        print(f"✅ 止损提醒已写入推送队列: {filename}")
        print(f"📝 消息内容:")
        print(message)
        
        # 标记为需要推送到QQ
        qq_flag = filepath + ".qq"
        with open(qq_flag, 'w') as f:
            f.write("")
        
        return True
    except Exception as e:
        print(f"❌ 写入推送队列失败: {str(e)[:40]}")
        return False


def monitor_stop_loss():
    """
    主监控函数
    """
    print("="*60)
    print("🛡️ 止损自动监控")
    print("="*60)
    
    # 加载配置
    config_list = load_stop_loss_config()
    print(f"\n监控标的: {len(config_list)} 只")
    
    # 检查每只标的
    alerts = []
    for config in config_list:
        symbol = config['symbol']
        print(f"\n⏳ 检查 {symbol}...", end=" ")
        
        result = check_stop_loss(config)
        if result:
            print(f"🔴 触及止损 ({result['loss_pct']*100:.2f}%)")
            alerts.append(result)
        else:
            current = get_current_price(symbol)
            if current:
                loss = (current - config['buy_price']) / config['buy_price'] * 100
                print(f"✅ 正常 (亏损{loss:.2f}%)")
            else:
                print(f"⚠️ 无法获取价格")
    
    # 发送提醒
    if alerts:
        print(f"\n{'='*60}")
        print(f"🚨 发现 {len(alerts)} 只触及止损")
        print("="*60)
        
        message = format_alert_message(alerts)
        send_feishu_alert(message)
        
        return alerts
    else:
        print(f"\n{'='*60}")
        print("✅ 所有标的正常，未触及止损线")
        print("="*60)
        return []


def add_stop_loss_config(symbol: str, buy_price: float, stop_loss_pct: float = 0.08, notes: str = ""):
    """
    添加止损配置
    """
    config_list = load_stop_loss_config()
    
    # 检查是否已存在
    for config in config_list:
        if config['symbol'] == symbol:
            config['buy_price'] = buy_price
            config['stop_loss_pct'] = stop_loss_pct
            config['notes'] = notes
            save_stop_loss_config(config_list)
            print(f"✅ 更新 {symbol} 止损配置")
            return
    
    # 添加新配置
    config_list.append({
        "symbol": symbol,
        "buy_price": buy_price,
        "stop_loss_pct": stop_loss_pct,
        "notes": notes
    })
    save_stop_loss_config(config_list)
    print(f"✅ 添加 {symbol} 止损配置")


def remove_stop_loss_config(symbol: str):
    """
    删除止损配置
    """
    config_list = load_stop_loss_config()
    config_list = [c for c in config_list if c['symbol'] != symbol]
    save_stop_loss_config(config_list)
    print(f"✅ 删除 {symbol} 止损配置")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "add" and len(sys.argv) >= 4:
            # python stop_loss_monitor.py add 腾讯控股 400.0
            symbol = sys.argv[2]
            buy_price = float(sys.argv[3])
            add_stop_loss_config(symbol, buy_price)
        
        elif command == "remove" and len(sys.argv) >= 3:
            # python stop_loss_monitor.py remove 腾讯控股
            symbol = sys.argv[2]
            remove_stop_loss_config(symbol)
        
        elif command == "list":
            config_list = load_stop_loss_config()
            print("="*60)
            print("📋 止损配置列表")
            print("="*60)
            for i, config in enumerate(config_list, 1):
                print(f"{i}. {config['symbol']}")
                print(f"   买入价: ¥{config['buy_price']}")
                print(f"   止损线: -{config['stop_loss_pct']*100:.0f}%")
                print(f"   备注: {config.get('notes', '')}")
        
        else:
            print("用法:")
            print("  python stop_loss_monitor.py           # 运行监控")
            print("  python stop_loss_monitor.py add 标的 买入价  # 添加配置")
            print("  python stop_loss_monitor.py remove 标的      # 删除配置")
            print("  python stop_loss_monitor.py list             # 列出配置")
    else:
        # 运行监控
        monitor_stop_loss()
