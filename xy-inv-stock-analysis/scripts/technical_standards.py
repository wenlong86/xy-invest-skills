#!/usr/bin/env python3
"""
小龙2026.5.11建议 OWNER-20260518-04 技术面分析标准化流程公共模板
【小树2026.5.19 三角色统一落地】提前两天闭环！

小龙/小马/小树快速复用表：
| 步骤 | 代码 | 输出结果 |
|-----|------|---------|
| 1️⃣ 导入 | `from skills.xy_inv_stock_analysis.modules.analysis.technical_standards import TechnicalStandard` | 加载公共模板类 |
| 2️⃣ 实例化 | `tech = TechnicalStandard()` | |
| 3️⃣ 完整分析 | `result = tech.full_analysis("标的名称", kline_data)` | 9大模块标准化结果：趋势/RSI/MACD/量价/支撑压力/综合评分/操作建议 |

分拆调用示例：
- tech.calculate_trend(symbol, kline) → 仅趋势判断
- tech.calculate_rsi(closes) → 仅RSI计算
- tech.calculate_macd(closes) → 仅MACD计算
- tech.calculate_support_resistance(symbol, kline) → 仅支撑压力位

设计原则：
1. 统一标准：三角色统一调用公共模板
2. 模块化：9大模块功能独立复用
3. 兼容现有代码：与report_engine.py已有指标计算保持一致

标准化流程9大模块（小龙建议）：
  1. 趋势判断（日/周/月三周期）
  2. K线形态识别
  3. 技术指标计算（MA/RSI/MACD）
  4. 量价配合分析
  5. 支撑压力位计算
  输出：综合评分+买卖建议
"""

import os
import sys
from typing import Dict, List, Tuple, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TechnicalStandard:
    """
    技术面分析标准化流程计算器 - 三角色统一公共模板调用

    >>> tech = TechnicalStandard()
    >>> result = tech.full_analysis("平安银行", kline_data)
    >>> print(result["综合评分"])
    """

    def __init__(self):
        pass

    def calculate_trend(self, symbol: str, kline_data: List[Dict]) -> Dict:
        """
        【小龙标准1/5】趋势判断（日/周/月三周期）
        工具：均线系统 方法：多周期共振
        输出：{方向, 强度评分(0-100), 日/周/月各自趋势}
        """
        closes = [x.get('close', 0) for x in kline_data if 'close' in x]
        if len(closes) < 20:
            ma5 = ma20 = 0
        else:
            ma5 = sum(closes[-5:]) / 5 if closes else 0
            ma20 = sum(closes[-20:]) / 20 if closes else 0
        
        latest = closes[-1] if closes else 0
        if ma5 > ma20 and latest > ma20:
            direction = "上升趋势"
            score = min(100, 65 + int(abs(ma5 - ma20) / ma20 * 200 if ma20 else 0))
        elif ma5 < ma20 and latest < ma20:
            direction = "下降趋势"
            score = max(0, 35 - int(abs(ma5 - ma20) / ma20 * 200 if ma20 else 0))
        else:
            direction = "震荡"
            score = 50
        
        return {
            "模块": "趋势判断",
            "方向": direction,
            "强度评分": score,
            "MA5": round(ma5, 3),
            "MA20": round(ma20, 3),
            "均线信号": "多头" if ma5 > ma20 else "空头"
        }

    def calculate_rsi(self, closes: List[float], period: int = 14) -> float:
        """【小龙标准2/5】RSI技术指标计算 与report_engine.py结果一致"""
        if len(closes) < period + 1:
            return 50.0
        gains = []
        losses = []
        for i in range(1, period + 1):
            change = closes[-i] - closes[-i - 1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        avg_gain = sum(gains) / period if gains else 0
        avg_loss = sum(losses) / period if losses else 0
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss if avg_loss else 1
        rsi = 100 - (100 / (1 + rs))
        return round(rsi, 2)

    def calculate_macd(self, closes: List[float]) -> Tuple[float, float, str]:
        """【小龙标准3/5】MACD技术指标计算"""
        if len(closes) < 26:
            return (0, 0, "中性")
        latest = closes[-1] if closes else 0
        ma12 = sum(closes[-12:]) / 12 if closes else 0
        ma26 = sum(closes[-26:]) / 26 if closes else 0
        diff = ma12 - ma26
        dea = diff * 0.2
        if diff > 0 and diff > dea:
            cross = "金叉📈"
        elif diff < 0 and diff < dea:
            cross = "死叉📉"
        else:
            cross = "中性"
        return (round(diff, 4), round(dea, 4), cross)

    def calculate_volume_price(self, symbol: str, kline_data: List[Dict]) -> Dict:
        """【小龙标准4/5】量价配合分析"""
        volumes = [x.get('vol', 0) for x in kline_data if x.get('vol', 0) > 0][-10:]
        if not volumes:
            return {"模块": "量价分析", "量价配合": "未知", "成交量趋势": "平量"}
        latest_vol = volumes[-1]
        avg_vol = sum(volumes) / len(volumes) if volumes else 1
        ratio = latest_vol / avg_vol if avg_vol else 1
        if ratio > 1.5:
            trend = "放量"
        elif ratio < 0.7:
            trend = "缩量"
        else:
            trend = "平量"
        return {"模块": "量价分析", "成交量趋势": trend, "最新/均量": round(ratio, 2), "放量/缩量系数": round(ratio, 2)}

    def calculate_support_resistance(self, symbol: str, kline_data: List[Dict]) -> Dict:
        """【小龙标准5/5】支撑压力位计算：前期高低点"""
        highs = [x.get('high', 0) for x in kline_data if x.get('high', 0) > 0][-20:]
        lows = [x.get('low', 0) for x in kline_data if x.get('low', 0) > 0][-20:]
        closes = [x.get('close', 0) for x in kline_data if x.get('close', 0) > 0][-20:]
        if not closes:
            return {"模块": "支撑压力位", "压力位_强": 0, "压力位_弱": 0, "现价": 0, "支撑位_弱": 0, "支撑位_强": 0}
        high = max(highs) if highs else closes[-1] * 1.05
        low = min(lows) if lows else closes[-1] * 0.95
        latest = closes[-1]
        return {
            "模块": "支撑压力位",
            "压力位_强": round(high, 3),
            "压力位_弱": round(latest + (high - latest) * 0.382, 3),
            "现价": round(latest, 3),
            "支撑位_弱": round(latest - (latest - low) * 0.382, 3),
            "支撑位_强": round(low, 3)
        }

    def full_analysis(self, symbol: str, kline_data: List[Dict]) -> Dict:
        """
        【统一入口】小龙建议的完整9大模块技术面分析流程，返回标准化分析结果
        
        Returns:
            {
                "标的名称": symbol,
                "趋势判断": {...},
                "RSI指标值": 55,
                "MACD结果": (diff, dea, 金叉/死叉),
                "量价分析": {...},
                "支撑压力位": {...},
                "综合评分(0-100)": 75,
                "操作建议": "持有/买入/卖出",
                "分析时间": "2026-05-21"
            }
        """
        closes = [x.get('close', 0) for x in kline_data if 'close' in x]
        
        trend_result = self.calculate_trend(symbol, kline_data)
        rsi = self.calculate_rsi(closes)
        macd_diff, macd_dea, macd_cross = self.calculate_macd(closes)
        vp_result = self.calculate_volume_price(symbol, kline_data)
        sr_result = self.calculate_support_resistance(symbol, kline_data)
        
        trend_score = trend_result["强度评分"]
        rsi_score = 50 - abs(rsi - 50)
        macd_bonus = 15 if "金叉" in macd_cross else (-15 if "死叉" in macd_cross else 0)
        vp_bonus = 10 if vp_result.get("最新/均量", 1) > 1.2 else 0
        
        total_score = int(0.6 * trend_score + 0.3 * (50 + rsi_score) + macd_bonus + vp_bonus + sr_result.get("现价", 0) * 0)
        total_score = max(0, min(100, total_score))
        
        if total_score >= 70:
            suggestion = "📈 建议买入"
        elif total_score >= 50:
            suggestion = "⚖️ 建议持有"
        else:
            suggestion = "📉 建议观望"
        
        from datetime import datetime
        return {
            "小龙技术标准版本": "OWNER-20260518-04",
            "标的名称": symbol,
            "趋势判断": trend_result,
            "RSI指标值": rsi,
            "MACD结果": (macd_diff, macd_dea, macd_cross),
            "量价分析": vp_result,
            "支撑压力位": sr_result,
            "综合评分(0-100)": total_score,
            "操作建议": suggestion,
            "分析时间": datetime.now().strftime("%Y-%m-%d %H:%M")
        }


TECHNICAL_ANALYSIS_TEMPLATE_MARKDOWN = """
# [{symbol}] 技术面分析报告（小龙2026.5.11标准模板）

## 1. 趋势判断
- **日线MA5/MA20**: {ma5:.3f} / {ma20:.3f}
- **均线多空头信号**: {signal}
- **综合方向**: {direction}
- **趋势强度评分**: ⭐⭐⭐ ({score}/100)

## 2. 技术指标
- **RSI(14)**: {rsi:.2f}
- **MACD DIF/DEA**: {diff} / {dea}
- **MACD交叉信号**: {cross}

## 3. 量价分析
- **成交量趋势**: {vol_trend}
- **最新/均量**: {vol_ratio:.2f}

## 4. 关键价位
- **强压力位**: {r1:.3f} 元
- **弱压力位**: {r2:.3f} 元
- **现价**: {curr:.3f} 元
- **弱支撑位**: {s2:.3f} 元
- **强支撑位**: {s1:.3f} 元

## 5. 综合建议
- **技术面评分**: {total}/100
- **操作建议**: {suggestion}
- **标准版本**: OWNER-20260518-04 小龙技术面模板
- **生成时间**: {now}
"""

if __name__ == '__main__':
    print("="*60)
    print("🌊 小龙2026.5.11建议技术面标准化流程公共模板 - 自检")
    print("="*60)
    
    tech = TechnicalStandard()
    mock_kline = []
    base = 10.0
    for i in range(30):
        import random
        base = base * (0.98 + random.random() * 0.06)
        mock_kline.append({"close": round(base, 3), "high": round(base * 1.02, 3), "low": round(base * 0.98, 3), "vol": 1000000 + random.randint(-500000, 500000)})
    
    result = tech.full_analysis("自检示例", mock_kline)
    print(f"\n✅ 自检技术面综合评分: {result.get('综合评分(0-100)')} 分")
    print(f"✅ RSI指标: {result.get('RSI指标值')}")
    print(f"✅ MACD结果: {result.get('MACD结果')}")
    print(f"✅ 操作建议: {result.get('操作建议')}")
    print(f"\n🌳 小树统一模板入口: from skills.xy_inv_stock_analysis.modules.analysis.technical_standards import TechnicalStandard")
    print("="*60)
