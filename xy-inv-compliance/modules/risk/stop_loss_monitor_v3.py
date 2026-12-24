#!/usr/bin/env python3
"""
止损自动提醒模块 V3
- 修复配置路径bug（config文件在 xy-inv-market-data/data/ 而非 xy-inv-compliance/data/）
- 使用腾讯实时行情API (qt.gtimg.cn) 获取实时价格（已验证可用）
- 兼容V2所有输出格式
"""

import os
import sys
import json
import requests
from datetime import datetime, time
from typing import List, Dict, Optional

# 项目根目录
# 路径: .../xy-investment-brain/skills/xy-inv-compliance/modules/risk/stop_loss_monitor_v3.py
# 上溯5层: risk/ -> modules/ -> xy-inv-compliance/ -> skills/ -> xy-investment-brain/
_SCRIPT_PATH = os.path.abspath(__file__)
ROOT_DIR = os.path.dirname(
    os.path.dirname(
        os.path.dirname(
            os.path.dirname(
                os.path.dirname(_SCRIPT_PATH)
            )
        )
    )
)

# 修复：配置文件实际位置
CONFIG_FILE = os.path.join(ROOT_DIR, "skills", "xy-inv-market-data", "data", "openclaw", "stop_loss_config.json")
PUSH_QUEUE_DIR = os.path.join(ROOT_DIR, "skills", "xy-inv-compliance", "data", "openclaw", "_push", "queue")

# 腾讯实时行情API
TENCENT_QUOTE_URL = "http://qt.gtimg.cn/q={codes}"


def is_trading_time() -> bool:
    """检查当前是否在交易时间内（A/H/US 工作日）"""
    now = datetime.now()
    weekday = now.weekday()
    current_time = now.time()
    if weekday >= 5:
        return False
    if time(9, 30) <= current_time <= time(16, 0):
        return True
    if current_time >= time(21, 30) or current_time <= time(4, 0):
        return True
    return False


def code_to_tencent(code: str) -> str:
    """把内部代码转换为腾讯格式: 159352.SZ -> sz159352, KWEB.US -> usKWEB"""
    if '.' not in code:
        return code.lower()
    num, market = code.split('.', 1)
    market = market.upper()
    if market == 'SZ':
        return f"sz{num}"
    elif market == 'SH':
        return f"sh{num}"
    elif market == 'HK':
        return f"hk{num}"
    elif market in ('US', 'NASDAQ', 'NYSE'):
        return f"us{num}"
    return num.lower()


def fetch_tencent_prices(codes: List[str]) -> Dict[str, float]:
    """批量获取实时价格"""
    if not codes:
        return {}
    tencent_codes = [code_to_tencent(c) for c in codes]
    url = TENCENT_QUOTE_URL.format(codes=",".join(tencent_codes))
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "http://finance.qq.com/",
    }
    result = {}
    try:
        r = requests.get(url, headers=headers, timeout=10)
        r.encoding = "gbk"
        # 解析: v_sz159352="51~名称~代码~当前价~..."
        for line in r.text.strip().split(";"):
            line = line.strip()
            if not line or '=' not in line:
                continue
            kv = line.split('=', 1)
            if len(kv) != 2:
                continue
            var_name, value = kv
            # v_sz159352 -> sz159352
            tencent_code = var_name.lstrip('v_').strip()
            # 解析引号内字段，第3个为当前价(0-indexed: 3)
            value = value.strip().strip(';').strip('"')
            parts = value.split('~')
            if len(parts) >= 4:
                try:
                    price = float(parts[3])
                    result[tencent_code] = price
                except (ValueError, IndexError):
                    pass
    except Exception as e:
        print(f"⚠️ 腾讯行情API请求失败: {e}")
    return result


def load_stop_loss_config() -> List[Dict]:
    """加载止损配置"""
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ 配置文件不存在: {CONFIG_FILE}")
        return []
    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def check_stop_loss(config: Dict, current_price: float) -> Optional[Dict]:
    """检查是否触及止损线"""
    symbol = config.get('symbol', '')
    name = config.get('name', symbol)
    cost_price = config.get('cost_price', 0)
    stop_loss_pct = config.get('stop_loss_pct', 0.08)
    stop_loss_price = config.get('stop_loss_price', cost_price * (1 - stop_loss_pct))

    if not current_price or current_price <= 0:
        return None
    if not cost_price or cost_price <= 0:
        return None

    if current_price <= stop_loss_price:
        loss_pct = (current_price - cost_price) / cost_price * 100
        return {
            "symbol": symbol,
            "name": name,
            "code": config.get('code', ''),
            "cost_price": cost_price,
            "current_price": current_price,
            "loss_pct": loss_pct,
            "stop_loss_price": stop_loss_price,
            "stop_loss_pct": stop_loss_pct * 100,
            "risk_level": config.get('risk_level', '中风险'),
            "notes": config.get('stop_loss_reason', ''),
            "triggered": True
        }
    return None


def format_alert_message(alerts: List[Dict], all_status: List[Dict]) -> str:
    """格式化提醒消息"""
    lines = []
    lines.append("🚨 **止损监控报告** 🚨")
    lines.append(f"\n检测时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"监控标的: {len(all_status)} 只\n")
    if alerts:
        lines.append(f"**触及止损: {len(alerts)} 只** 🔴\n")
    else:
        lines.append("✅ **所有标的正常**\n")
    lines.append("---")
    for item in all_status:
        name = item.get('name', item.get('symbol', ''))
        symbol = item.get('symbol', '')
        cost = item.get('cost_price', 0)
        current = item.get('current_price', 0)
        stop = item.get('stop_loss_price', 0)
        loss = item.get('loss_pct')
        triggered = item.get('triggered', False)
        icon = "🔴" if triggered else ("🟢" if loss is not None and loss >= 0 else "🟡")
        if loss is None:
            lines.append(f"{icon} **{name}** ({symbol}) — 价格未获取")
            continue
        lines.append(f"{icon} **{name}** ({symbol})")
        lines.append(f"   成本 ¥{cost:.3f} | 现价 ¥{current:.3f} | 亏损 {loss:+.2f}% | 止损线 ¥{stop:.3f}")
    if alerts:
        lines.append("\n💡 建议: 评估是否执行止损操作")
    return "\n".join(lines)


def send_alert(message: str) -> bool:
    """写入推送队列"""
    try:
        os.makedirs(PUSH_QUEUE_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"stop_loss_{timestamp}.txt"
        filepath = os.path.join(PUSH_QUEUE_DIR, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(message)
        # 标记为飞书推送
        feishu_flag = filepath + ".feishu"
        with open(feishu_flag, 'w') as f:
            f.write("")
        print(f"✅ 报告已写入推送队列: {filename}")
        return True
    except Exception as e:
        print(f"❌ 写入推送队列失败: {str(e)[:80]}")
        return False


def monitor_stop_loss(send_report: bool = True):
    """主监控函数"""
    print("=" * 60)
    print("🛡️ 止损自动监控 V3")
    print(f"检测时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    if not is_trading_time():
        print("⏸️ 当前非交易时间，跳过监控")
        return []

    config_list = load_stop_loss_config()
    if not config_list:
        print("⚠️ 未找到止损配置")
        return []

    print(f"\n监控标的: {len(config_list)} 只\n")

    # 批量获取实时价格
    codes = [c.get('code', '') for c in config_list if c.get('code')]
    price_map = fetch_tencent_prices(codes)
    print(f"✅ 成功获取 {len(price_map)}/{len(codes)} 只标的实时价格\n")

    alerts = []
    all_status = []
    for config in config_list:
        symbol = config.get('symbol', '')
        name = config.get('name', symbol)
        code = config.get('code', '')
        cost_price = config.get('cost_price', 0)
        stop_loss_pct = config.get('stop_loss_pct', 0.08)
        stop_loss_price = config.get('stop_loss_price', cost_price * (1 - stop_loss_pct))

        # 转换code为腾讯格式取价格
        tencent_code = code_to_tencent(code) if code else None
        current_price = price_map.get(tencent_code, 0) if tencent_code else 0
        if not current_price:
            current_price = config.get('current_price', 0)

        loss_pct = None
        if current_price and cost_price:
            loss_pct = (current_price - cost_price) / cost_price * 100

        result = check_stop_loss(config, current_price)
        if result:
            print(f"🔴 {name} ({symbol}): ¥{current_price:.3f} 亏损 {loss_pct:.2f}% ⚠️ 触及止损")
            alerts.append(result)
            all_status.append({**config, "current_price": current_price, "loss_pct": loss_pct, "triggered": True})
        else:
            status_icon = "🟢" if (loss_pct is not None and loss_pct >= 0) else "🟡"
            if loss_pct is None:
                print(f"⚠️ {name} ({symbol}): 价格未获取")
            else:
                print(f"{status_icon} {name} ({symbol}): ¥{current_price:.3f} ({loss_pct:+.2f}%) 止损线 ¥{stop_loss_price:.3f}")
            all_status.append({**config, "current_price": current_price, "loss_pct": loss_pct, "triggered": False})

    print("\n" + "=" * 60)
    if alerts:
        print(f"🚨 发现 {len(alerts)} 只标的触及止损线")
    else:
        print("✅ 所有标的正常，未触及止损线")
    print("=" * 60)

    if send_report:
        message = format_alert_message(alerts, all_status)
        print("\n" + message)
        send_alert(message)
    return alerts


if __name__ == "__main__":
    monitor_stop_loss()
