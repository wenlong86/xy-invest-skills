#!/usr/bin/env python3
"""
板块轮动监控
监控申万31个一级行业强弱，发现领涨板块
简化版：基于持仓标的映射到行业
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Tuple

DATA_DIR = os.path.expanduser("~/market-data/daily")

# 行业映射（标的 -> 行业）
SECTOR_MAP = {
    # 科技
    "腾讯控股": "传媒",
    "阿里巴巴": "传媒",
    "北方华创": "电子",
    "澜起科技": "电子",
    "工业富联": "电子",
    "立讯精密": "电子",
    "ASMPT": "电子",
    "安硕恒生科技": "科技ETF",
    "KWEB": "互联网",
    "CWEB": "互联网",
    "科创50ETF": "科技ETF",
    "XLK": "科技ETF",
    
    # 制造
    "宁德时代": "电力设备",
    "汇川技术": "机械设备",
    "创科实业": "机械设备",
    "思源电气": "电力设备",
    
    # 消费
    "海尔智家": "家用电器",
    "消费ETF汇添富": "消费ETF",
    "华住集团": "社会服务",
    "百胜中国": "社会服务",
    
    # 金融
    "平安银行": "银行",
    "宁波银行": "银行",
    "富途控股": "非银金融",
    
    # 医药
    "医疗ETF华宝": "医药生物",
    "恒瑞医药": "医药生物",
    "英矽智能": "医药生物",
    "XLV": "医药ETF",
    
    # 周期
    "紫金矿业": "有色金属",
    "华新水泥": "建筑材料",
    "电力ETF": "公用事业",
    "长江电力": "公用事业",
    
    # 其他
    "红利低波ETF": "红利策略",
    "自由现金流ETF": "质量策略",
    "SCHD高股息": "红利策略",
    "VOO标普500": "宽基ETF",
    "VTV": "价值ETF",
    "VEA": "发达市场",
    "VWO": "新兴市场",
    "A500ETF南方": "宽基ETF",
    "盈富基金": "港股宽基",
    "十年国债ETF": "债券",
}


def load_data(name: str) -> List[Dict]:
    """加载数据"""
    filepath = os.path.join(DATA_DIR, f"{name}.json")
    if not os.path.exists(filepath):
        return []
    
    with open(filepath, 'r') as f:
        data = json.load(f)
    
    return data.get('data', [])


def calc_sector_performance() -> Dict[str, Dict]:
    """计算各行业表现"""
    sector_data = {}
    
    for symbol, sector in SECTOR_MAP.items():
        data = load_data(symbol)
        if not data or len(data) < 2:
            continue
        
        # 计算涨跌幅
        latest = data[-1]['close']
        prev = data[-2]['close']
        change_pct = (latest / prev - 1) * 100
        
        # 计算5日涨幅
        if len(data) >= 6:
            price_5d_ago = data[-6]['close']
            change_5d = (latest / price_5d_ago - 1) * 100
        else:
            change_5d = change_pct
        
        if sector not in sector_data:
            sector_data[sector] = {
                'symbols': [],
                'changes': [],
                'changes_5d': []
            }
        
        sector_data[sector]['symbols'].append(symbol)
        sector_data[sector]['changes'].append(change_pct)
        sector_data[sector]['changes_5d'].append(change_5d)
    
    # 计算各行业平均
    result = {}
    for sector, data in sector_data.items():
        if data['changes']:
            result[sector] = {
                'day_change': round(sum(data['changes']) / len(data['changes']), 2),
                'week_change': round(sum(data['changes_5d']) / len(data['changes_5d']), 2),
                'symbol_count': len(data['symbols']),
                'top_symbol': data['symbols'][0]  # 代表标的
            }
    
    return result


def get_sector_strength_score(day_change: float, week_change: float) -> int:
    """计算板块强度分 (0-100)"""
    # 综合当日和5日表现
    score = 50 + day_change * 3 + week_change * 2
    return max(0, min(100, int(score)))


def get_strength_label(score: int) -> str:
    """强度标签"""
    if score >= 80:
        return "🔥 强势"
    elif score >= 60:
        return "📈 偏强"
    elif score >= 40:
        return "➡️ 中性"
    elif score >= 20:
        return "📉 偏弱"
    else:
        return "❄️ 弱势"


def generate_sector_report() -> str:
    """生成板块轮动报告"""
    sectors = calc_sector_performance()
    
    if not sectors:
        return "暂无板块数据"
    
    # 添加强度分
    for sector, data in sectors.items():
        data['score'] = get_sector_strength_score(data['day_change'], data['week_change'])
        data['label'] = get_strength_label(data['score'])
    
    # 排序
    sorted_sectors = sorted(sectors.items(), key=lambda x: x[1]['score'], reverse=True)
    
    lines = []
    lines.append("=" * 60)
    lines.append("📊 板块轮动监控")
    lines.append(f"更新时间: {datetime.now().strftime('%H:%M')}")
    lines.append("=" * 60)
    lines.append("")
    
    # 领涨板块TOP5
    lines.append("【🔥 领涨板块 TOP5】")
    for i, (sector, data) in enumerate(sorted_sectors[:5], 1):
        emoji = "🥇" if i == 1 else ("🥈" if i == 2 else ("🥉" if i == 3 else "📈"))
        lines.append(f"{emoji} {sector}")
        lines.append(f"   强度: {data['score']}分 {data['label']}")
        lines.append(f"   日涨: {data['day_change']:+.2f}% | 5日: {data['week_change']:+.2f}%")
        lines.append("")
    
    # 领跌板块TOP3
    lines.append("【❄️ 领跌板块】")
    for sector, data in sorted_sectors[-3:]:
        lines.append(f"📉 {sector}")
        lines.append(f"   强度: {data['score']}分 {data['label']}")
        lines.append(f"   日涨: {data['day_change']:+.2f}% | 5日: {data['week_change']:+.2f}%")
        lines.append("")
    
    # 轮动建议
    lines.append("【💡 轮动观察】")
    hot_sectors = [s for s, d in sorted_sectors[:3]]
    cold_sectors = [s for s, d in sorted_sectors[-3:]]
    
    lines.append(f"强势板块: {', '.join(hot_sectors)}")
    lines.append(f"弱势板块: {', '.join(cold_sectors)}")
    lines.append("")
    
    if hot_sectors and cold_sectors:
        lines.append(f"策略建议: 关注{'/'.join(hot_sectors[:2])}持续性，")
        lines.append(f"          回避{'/'.join(cold_sectors[:2])}调整风险")
    
    lines.append("")
    lines.append("=" * 60)
    
    return "\n".join(lines)


def find_rotation_signals() -> List[Dict]:
    """发现轮动信号"""
    sectors = calc_sector_performance()
    signals = []
    
    for sector, data in sectors.items():
        # 日涨幅>3%且5日涨幅>5% = 启动信号
        if data['day_change'] > 3 and data['week_change'] > 5:
            signals.append({
                'type': '启动',
                'sector': sector,
                'score': get_sector_strength_score(data['day_change'], data['week_change']),
                'day_change': data['day_change'],
                'week_change': data['week_change']
            })
        
        # 日涨幅<-2%且5日涨幅<-5% = 调整信号
        elif data['day_change'] < -2 and data['week_change'] < -5:
            signals.append({
                'type': '调整',
                'sector': sector,
                'score': get_sector_strength_score(data['day_change'], data['week_change']),
                'day_change': data['day_change'],
                'week_change': data['week_change']
            })
    
    return sorted(signals, key=lambda x: x['score'], reverse=True)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "signals":
        # 仅显示轮动信号
        signals = find_rotation_signals()
        if signals:
            print("=" * 60)
            print("⚡ 板块轮动信号")
            print("=" * 60)
            for s in signals:
                emoji = "🚀" if s['type'] == '启动' else "📉"
                print(f"\n{emoji} {s['sector']} {s['type']}")
                print(f"   强度分: {s['score']}")
                print(f"   日涨: {s['day_change']:+.2f}% | 5日: {s['week_change']:+.2f}%")
        else:
            print("暂无明显轮动信号")
    else:
        # 显示完整报告
        report = generate_sector_report()
        print(report)
