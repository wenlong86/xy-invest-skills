#!/usr/bin/env python3
"""
止损自动提醒模块 V2
支持新格式配置文件，支持多市场监控
"""

import os
import sys
import json
import re
import requests
from datetime import datetime, time
from typing import List, Dict, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 腾讯实时行情API (用于本地数据缺失时的回退)
TENCENT_QUOTE_URL = "http://qt.gtimg.cn/q={codes}"
_TENCENT_CACHE: Dict[str, float] = {}


def _code_to_tencent(code: str) -> str:
    """内部代码 -> 腾讯格式: 159352.SZ -> sz159352, KWEB.US -> usKWEB"""
    if not code or '.' not in code:
        return (code or "").lower()
    num, market = code.split('.', 1)
    market = market.upper()
    if market == 'SZ':
        return f"sz{num}"
    if market == 'SH':
        return f"sh{num}"
    if market == 'HK':
        return f"hk{num}"
    if market in ('US', 'NASDAQ', 'NYSE'):
        return f"us{num}"
    return num.lower()


def _fetch_tencent_prices(codes: List[str]) -> Dict[str, float]:
    """批量获取腾讯实时行情"""
    if not codes:
        return {}
    tencent_codes = [_code_to_tencent(c) for c in codes]
    url = TENCENT_QUOTE_URL.format(codes=",".join(tencent_codes))
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "http://finance.qq.com/",
    }
    result: Dict[str, float] = {}
    try:
        r = requests.get(url, headers=headers, timeout=10)
        r.encoding = "gbk"
        for line in r.text.strip().split(";"):
            line = line.strip()
            if not line or '=' not in line:
                continue
            kv = line.split('=', 1)
            if len(kv) != 2:
                continue
            var_name, value = kv
            tencent_code = var_name.lstrip('v_').strip()
            value = value.strip().strip(';').strip('"')
            parts = value.split('~')
            if len(parts) >= 4:
                try:
                    result[tencent_code] = float(parts[3])
                except ValueError:
                    pass
    except Exception as e:
        print(f"  [腾讯API] 获取失败: {str(e)[:60]}")
    return result

# 项目根目录
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(SKILL_DIR, "data", "daily")
# 止损配置优先在合规模块下；找不到则回退到兄弟模块 xy-inv-market-data
CONFIG_FILE = os.path.join(SKILL_DIR, "data", "openclaw", "stop_loss_config.json")
if not os.path.exists(CONFIG_FILE):
    _fallback = os.path.normpath(
        os.path.join(SKILL_DIR, "..", "xy-inv-market-data", "data", "openclaw", "stop_loss_config.json")
    )
    if os.path.exists(_fallback):
        CONFIG_FILE = _fallback


def is_trading_time() -> bool:
    """
    检查当前是否在交易时间内。
    
    ⚠️ 已废弃 - 时段控制已迁移到 crontab 层（精确调度），
    此函数仅作兜底，返回 True 让脚本在任何被触发时都执行检查。
    
    Crontab 精确覆盖：
    - A股+港股: 30 9,10,11,13,14,15 * * 1-5
    - 美股: 30 21-23 * * 0-5  +  30 0-3 * * 1-5
    """
    return True


def load_stop_loss_config() -> List[Dict]:
    """加载止损配置"""
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ 配置文件不存在: {CONFIG_FILE}")
        return []
    
    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_current_price(symbol: str, code: str = None) -> Optional[float]:
    """
    获取当前价格
    优先使用配置文件中的current_price，否则从数据文件读取
    """
    # 尝试从本地数据文件读取
    filepath = os.path.join(DATA_DIR, f"{symbol}.json")
    
    # 如果symbol找不到，尝试用code
    if not os.path.exists(filepath) and code:
        # 尝试不同的code格式
        code_variants = [
            code.replace('.US', ''),  # KWEB.US -> KWEB
            code.replace('.HK', ''),  # 00700.HK -> 00700
            code.split('.')[0],  # 取点前面的部分
        ]
        for variant in code_variants:
            filepath = os.path.join(DATA_DIR, f"{variant}.json")
            if os.path.exists(filepath):
                break
    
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
    
    新配置格式：
    {
        "symbol": "KWEB.US",
        "cost_price": 38.13,
        "stop_loss_pct": 0.30,
        "stop_loss_price": 26.69,
        ...
    }
    """
    symbol = config.get('symbol', '')
    code = config.get('code', '')
    cost_price = config.get('cost_price', 0)
    stop_loss_pct = config.get('stop_loss_pct', 0.08)
    stop_loss_price = config.get('stop_loss_price', cost_price * (1 - stop_loss_pct))
    
    # 尝试获取当前价格
    current_price = get_current_price(symbol, code)

    # 如果本地数据缺失，回退到 monitor 预拉取的腾讯实时行情缓存
    if (not current_price or current_price <= 0) and code:
        tencent_code = _code_to_tencent(code)
        current_price = _TENCENT_CACHE.get(tencent_code, 0)

    # 如果仍无法获取价格，使用配置文件中的current_price
    if not current_price or current_price <= 0:
        current_price = config.get('current_price', 0)

    # 回写实际拿到的价格，供 monitor 打印状态
    if current_price and current_price > 0:
        config['current_price'] = current_price
    
    if not current_price or current_price <= 0:
        return None

    # 检查是否触及止损
    if current_price <= stop_loss_price:
        loss_pct = (current_price - cost_price) / cost_price * 100
        return {
            "symbol": symbol,
            "name": config.get('name', symbol),
            "cost_price": cost_price,
            "current_price": current_price,
            "loss_pct": loss_pct,
            "stop_loss_price": stop_loss_price,
            "stop_loss_pct": stop_loss_pct * 100,
            "risk_level": config.get('risk_level', '中风险'),
            "notes": config.get('notes', ''),
            "triggered": True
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
        name = alert.get('name', symbol)
        cost = alert['cost_price']
        current = alert['current_price']
        loss = alert['loss_pct']
        stop_price = alert['stop_loss_price']
        risk = alert.get('risk_level', '中风险')
        
        lines.append(f"{i}. **{name}** ({symbol})")
        lines.append(f"   成本价: ¥{cost:.2f}")
        lines.append(f"   当前价: ¥{current:.2f}")
        lines.append(f"   亏损: **{loss:.2f}%** 🔴")
        lines.append(f"   止损价: ¥{stop_price:.2f}")
        lines.append(f"   风险等级: {risk}")
        if alert.get('notes'):
            lines.append(f"   备注: {alert['notes']}")
        lines.append("")
    
    lines.append("💡 建议操作: 评估是否执行止损")
    
    return "\n".join(lines)


def send_alert(message: str) -> bool:
    """
    发送提醒
    写入push_queue目录，由OpenClaw推送系统发送
    """
    try:
        # PROJ-007 v2 规范路径：data/openclaw/_push/queue/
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
        
        # 标记为需要推送到飞书（当前对话）
        feishu_flag = filepath + ".feishu"
        with open(feishu_flag, 'w') as f:
            f.write("")
        
        return True
    except Exception as e:
        print(f"❌ 写入推送队列失败: {str(e)[:40]}")
        return False


def monitor_stop_loss():
    """
    主监控函数
    """
    # 检查是否在交易时间
    if not is_trading_time():
        print("⏸️ 当前非交易时间，跳过监控")
        return []
    
    print("="*60)
    print("🛡️ 止损自动监控 V2")
    print(f"检测时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    # 加载配置
    config_list = load_stop_loss_config()
    if not config_list:
        print("⚠️ 未找到止损配置")
        return []

    print(f"\n监控标的: {len(config_list)} 只\n")

    # 预拉取腾讯实时行情（一次性批量获取，作为本地数据缺失时的回退）
    codes = [c.get('code') for c in config_list if c.get('code')]
    if codes:
        print(f"📡 批量拉取实时行情 ({len(codes)} 只)...", end=" ")
        try:
            _TENCENT_CACHE.clear()
            _TENCENT_CACHE.update(_fetch_tencent_prices(codes))
            print(f"✅ 成功 {len(_TENCENT_CACHE)}/{len(codes)}")
        except Exception as e:
            print(f"⚠️ 失败: {str(e)[:50]}")
    
    # 检查每只标的
    alerts = []
    for config in config_list:
        symbol = config.get('symbol', '')
        name = config.get('name', symbol)
        print(f"⏳ 检查 {name} ({symbol})...", end=" ")
        
        result = check_stop_loss(config)
        if result:
            print(f"🔴 触及止损 ({result['loss_pct']:.2f}%)")
            alerts.append(result)
        else:
            # 显示当前状态
            current = config.get('current_price', 0)
            cost = config.get('cost_price', 0)
            if current and cost:
                loss = (current - cost) / cost * 100
                status = "🔴" if loss < 0 else "🟢"
                print(f"✅ 正常 ({loss:+.2f}%)")
            else:
                print(f"⚠️ 无法获取价格")
    
    # 发送提醒
    if alerts:
        print(f"\n{'='*60}")
        print(f"🚨 发现 {len(alerts)} 只标的触及止损线")
        print("="*60)
        
        message = format_alert_message(alerts)
        print("\n" + message)
        
        # 发送提醒
        send_alert(message)
        
        return alerts
    else:
        print(f"\n{'='*60}")
        print("✅ 所有标的正常，未触及止损线")
        print("="*60)
        return []


if __name__ == "__main__":
    monitor_stop_loss()
