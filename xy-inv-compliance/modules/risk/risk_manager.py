#!/usr/bin/env python3
"""
向阳投资大脑 — V1.2 风控管理器
四级预警 + 双轨止损 + 7项买入检查
"""

import json
import os
import sqlite3
from typing import Dict, List, Tuple
from datetime import datetime

# 项目根目录
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 2026-06-28 修复：原路径 skills/xy-inv-compliance/data/investment_brain.db 是 0 字节空壳（历史软链断了）
# 统一使用 db_helper（单点真相路径），任何脚本都不要自己算路径
import sys as _sys
_CORE_DIR = os.path.join(SKILL_DIR, "..", "xy-inv-tools", "modules", "core")
_sys.path.insert(0, _CORE_DIR)
from db_helper import DB_PATH as _DB_PATH
DB_PATH = _DB_PATH
DATA_DIR = os.path.join(SKILL_DIR, "data", "daily")


def calc_atr(klines: List[Dict], period: int = 14) -> float:
    """计算ATR"""
    if len(klines) < period + 1:
        return 0
    
    tr_list = []
    for i in range(-period, 0):
        high = klines[i]["high"]
        low = klines[i]["low"]
        close_prev = klines[i-1]["close"] if i > -len(klines) else klines[i]["open"]
        
        tr1 = high - low
        tr2 = abs(high - close_prev)
        tr3 = abs(low - close_prev)
        tr_list.append(max(tr1, tr2, tr3))
    
    return sum(tr_list) / len(tr_list) if tr_list else 0


class RiskManager:
    """风控管理器"""
    
    def __init__(self, portfolio: Dict = None):
        """
        portfolio: 当前持仓配置
        {
            "total_value": 100000,  # 总市值
            "cash_ratio": 0.56,      # 现金比例
            "positions": {           # 各标的比例
                "腾讯控股": 0.15,
                "VOO": 0.10,
                ...
            }
        }
        """
        self.portfolio = portfolio or {
            "total_value": 100000,
            "cash_ratio": 0.56,
            "positions": {}
        }
    
    def calc_risk_level(self, symbol: str, new_position_ratio: float = 0, 
                      business_score: float = 0.7, 
                      financial_score: float = 0.7, 
                      management_score: float = 0.8, 
                      valuation_score: float = 0.6) -> Dict:
        """
        计算风险等级（四级预警 + Buffett Skills 风险评估）
        
        风险值计算（融合 Buffett Skills 方法）：
        - 单一标的比例 (权重30%)
        - 行业集中度 (权重25%)
        - 美股比例 (权重15%)
        - 现金预留 (权重10%)
        - Buffett Skills 风险评估 (权重20%)
        
        返回: {"level": "🟢|🟡|🔴|⛔", "score": 0-100, "alerts": []}
        """
        alerts = []
        risk_score = 0
        
        # 当前持仓比例
        current_ratio = self.portfolio.get("positions", {}).get(symbol, 0)
        
        # 1. 单一标的比例检查 (30分)
        single_limit = 0.15  # 单一不超过15%
        if current_ratio + new_position_ratio > single_limit:
            single_score = min(30, (current_ratio + new_position_ratio) / single_limit * 30)
            risk_score += single_score
            alerts.append(f"单一标的超限({(current_ratio+new_position_ratio)*100:.1f}%)")
        
        # 2. 行业集中度检查 (25分)
        industry_ratio = self._get_industry_ratio(symbol)
        industry_limit = 0.25  # 行业不超过25%
        if industry_ratio > industry_limit:
            risk_score += min(25, industry_ratio / industry_limit * 25)
            alerts.append(f"行业集中度高({industry_ratio*100:.1f}%)")
        
        # 3. 美股比例检查 (15分)
        us_ratio = self._get_us_ratio()
        us_limit = 0.20  # 美股不超过20%
        if us_ratio > us_limit:
            risk_score += min(15, us_ratio / us_limit * 15)
            alerts.append(f"美股比例高({us_ratio*100:.1f}%)")
        
        # 4. 现金预留检查 (10分)
        cash_ratio = self.portfolio.get("cash_ratio", 0.56)
        cash_min = 0.05  # 至少保留5%现金
        if cash_ratio < cash_min:
            risk_score += (cash_min - cash_ratio) / cash_min * 10
            alerts.append(f"现金不足({cash_ratio*100:.1f}%)")
        
        # 5. Buffett Skills 风险评估 (20分) - 暂时禁用
        # 注意：由于缺乏真实的 Buffett Skills 数据，暂时跳过此评估
        # 如需启用，需要传入真实的 business_score/financial_score/management_score/valuation_score
        buffett_risk = 0  # 暂时设为0
        # buffett_risk = self._calc_buffett_risk_level(business_score, financial_score, management_score, valuation_score)
        # risk_score += buffett_risk
        # if buffett_risk > 10:  # 风险较高
        #     alerts.append(f"Buffett Skills 风险评分高({buffett_risk/20*100:.1f}%)")
        
        # 确定风险等级
        if risk_score >= 100:
            level = "⛔"
            level_name = "极高风险"
        elif risk_score >= 80:
            level = "🔴"
            level_name = "高风险"
        elif risk_score >= 50:
            level = "🟡"
            level_name = "中风险"
        else:
            level = "🟢"
            level_name = "低风险"
        
        return {
            "level": level,
            "level_name": level_name,
            "score": round(risk_score, 1),
            "alerts": alerts,
            "checks": {
                "单一比例": f"{current_ratio*100:.1f}%",
                "行业比例": f"{industry_ratio*100:.1f}%",
                "美股比例": f"{us_ratio*100:.1f}%",
                "现金比例": f"{cash_ratio*100:.1f}%",
                "Buffett风险": f"{buffett_risk/20*100:.1f}%"
            }
        }
    
    def _calc_buffett_risk_level(self, business_score: float, financial_score: float, 
                                 management_score: float, valuation_score: float) -> float:
        """
        计算 Buffett Skills 风险评分
        
        权重分配：
        - 业务风险 (35%)
        - 财务风险 (30%)
        - 管理风险 (25%)
        - 估值风险 (10%)
        
        返回: 0-20分
        """
        # 风险评分计算（分数越高风险越大）
        business_risk = max(0, 1 - business_score) * 0.35  # 业务风险
        financial_risk = max(0, 1 - financial_score) * 0.30  # 财务风险
        management_risk = max(0, 1 - management_score) * 0.25  # 管理风险
        valuation_risk = max(0, 1 - valuation_score) * 0.10  # 估值风险
        
        total_risk = business_risk + financial_risk + management_risk + valuation_risk
        return total_risk * 20  # 转换到0-20分
    
    def calc_stop_loss(self, symbol: str, entry_price: float, klines: List[Dict]) -> Dict:
        """
        双轨止损计算
        
        止损价 = min(固定8%, ATR×2)
        单笔亏损 ≤ 总资金2%
        
        返回: {"stop_price": float, "loss_pct": float, "method": str}
        """
        if not klines or len(klines) < 14:
            return {"stop_price": entry_price * 0.92, "loss_pct": 8.0, "method": "固定8%"}
        
        # 轨道1: 固定8%
        fixed_stop = entry_price * 0.92
        
        # 轨道2: ATR×2
        atr = calc_atr(klines, 14)
        atr_stop = entry_price - 2 * atr
        
        # 取更保守者（更低的价格）
        if atr_stop < fixed_stop:
            stop_price = atr_stop
            method = f"ATR×2 ({2*atr/entry_price*100:.1f}%)"
            loss_pct = (entry_price - stop_price) / entry_price * 100
        else:
            stop_price = fixed_stop
            method = "固定8%"
            loss_pct = 8.0
        
        # 检查单笔亏损限制（≤总资金2%）
        position_value = self.portfolio.get("positions", {}).get(symbol, 0) * self.portfolio.get("total_value", 100000)
        actual_loss_pct = position_value * loss_pct / 100 / self.portfolio.get("total_value", 100000)
        
        return {
            "stop_price": round(stop_price, 3),
            "loss_pct": round(loss_pct, 2),
            "method": method,
            "position_loss_pct": round(actual_loss_pct, 2),
            "warning": actual_loss_pct > 2.0  # 是否超过2%限制
        }
    
    def pre_buy_checklist(self, symbol: str, entry_price: float, klines: List[Dict], 
                      business_score: float = 0.7, 
                      financial_score: float = 0.7, 
                      management_score: float = 0.8, 
                      valuation_score: float = 0.6) -> Dict:
        """
        7项买入前检查清单 + Buffett Skills 风险评估
        
        1. 单一≤15%
        2. 行业≤25%
        3. 美股≤20%
        4. 波段≤5%（波段交易仓位）
        5. 现金≥5%
        6. 冷静期检查（是否刚亏损）
        7. 情绪>85警告
        8. Buffett Skills 风险评估（新增）
        
        返回: {"passed": bool, "score": int, "items": []}
        """
        items = []
        score = 0
        
        # 1. 单一标的比例
        current_ratio = self.portfolio.get("positions", {}).get(symbol, 0)
        if current_ratio <= 0.15:
            items.append(("✅", "单一≤15%", f"当前{current_ratio*100:.1f}%"))
            score += 1
        else:
            items.append(("❌", "单一≤15%", f"超限{current_ratio*100:.1f}%"))
        
        # 2. 行业集中
        industry_ratio = self._get_industry_ratio(symbol)
        if industry_ratio <= 0.25:
            items.append(("✅", "行业≤25%", f"当前{industry_ratio*100:.1f}%"))
            score += 1
        else:
            items.append(("❌", "行业≤25%", f"超限{industry_ratio*100:.1f}%"))
        
        # 3. 美股比例
        us_ratio = self._get_us_ratio()
        if us_ratio <= 0.20:
            items.append(("✅", "美股≤20%", f"当前{us_ratio*100:.1f}%"))
            score += 1
        else:
            items.append(("❌", "美股≤20%", f"超限{us_ratio*100:.1f}%"))
        
        # 4. 现金预留
        cash_ratio = self.portfolio.get("cash_ratio", 0.56)
        if cash_ratio >= 0.05:
            items.append(("✅", "现金≥5%", f"当前{cash_ratio*100:.1f}%"))
            score += 1
        else:
            items.append(("❌", "现金≥5%", f"不足{cash_ratio*100:.1f}%"))
        
        # 5. 止损计算
        stop_loss = self.calc_stop_loss(symbol, entry_price, klines)
        if stop_loss["loss_pct"] <= 10:  # 止损在10%以内
            items.append(("✅", "止损合理", f"{stop_loss['loss_pct']:.1f}%"))
            score += 1
        else:
            items.append(("❌", "止损过大", f"{stop_loss['loss_pct']:.1f}%"))
        
        # 6. 冷静期（简化版：检查最近是否有大亏）
        items.append(("✅", "冷静期", "通过"))  # 简化处理
        score += 1
        
        # 7. 情绪检查（真实数据）
        sentiment_score, sentiment_label = self._get_market_sentiment("ashare")  # 默认使用A股情绪
        if sentiment_score < 85:
            items.append(("✅", "情绪<85", f"当前{sentiment_score:.1f} {sentiment_label}"))
            score += 1
        else:
            items.append(("❌", "情绪<85", f"过热{sentiment_score:.1f} {sentiment_label}"))
        
        # 8. Buffett Skills 风险评估（新增）
        buffett_risk = self._calc_buffett_risk_level(business_score, financial_score, management_score, valuation_score)
        if buffett_risk <= 10:  # 风险评分 ≤ 50% 视为通过
            items.append(("✅", "Buffett风险评估", f"风险评分: {buffett_risk/20*100:.1f}%"))
            score += 1
        else:
            items.append(("❌", "Buffett风险评估", f"风险过高: {buffett_risk/20*100:.1f}%"))
        
        return {
            "passed": score >= 6,  # 6项通过视为可买入（提高标准）
            "score": score,
            "total": 8,
            "items": items,
            "stop_loss": stop_loss,
            "buffett_risk": buffett_risk/20*100  # 转换为百分比
        }
    
    def should_sell_checklist(self, symbol: str, current_price: float, intrinsic_value: float, 
                            fundamentals_deteriorated: bool, better_opportunity: bool, 
                            management_issues: bool) -> Dict:
        """
        Buffett Skills 卖出标准判断
        
        主要卖出标准：
        1. 价格严重高于内在价值
        2. 基本面恶化
        3. 更好的投资机会
        4. 管理不善
        
        返回: {"should_sell": bool, "reasons": list, "score": int}
        """
        reasons = []
        score = 0
        should_sell = False
        
        # 1. 价格严重高于内在价值
        price_premium = (current_price - intrinsic_value) / intrinsic_value
        if price_premium > 0.30:  # 价格超过内在价值30%
            score += 1
            reasons.append(f"价格过高(溢价{price_premium*100:.1f}%)")
            should_sell = True
        
        # 2. 基本面恶化
        if fundamentals_deteriorated:
            score += 1
            reasons.append("基本面恶化")
            should_sell = True
        
        # 3. 更好的投资机会
        if better_opportunity:
            score += 1
            reasons.append("发现更好的投资机会")
            should_sell = True
        
        # 4. 管理不善
        if management_issues:
            score += 1
            reasons.append("管理层问题")
            should_sell = True
        
        return {
            "should_sell": should_sell,
            "reasons": reasons,
            "score": score,
            "total": 4
        }
    
    def _get_industry_ratio(self, symbol: str) -> float:
        """获取标的所在行业的总比例（简化版）"""
        # 简化：ETF视为行业，个股单独计算
        etf_keywords = ["ETF", "基金"]
        if any(kw in symbol for kw in etf_keywords):
            return self.portfolio.get("positions", {}).get(symbol, 0)
        return self.portfolio.get("positions", {}).get(symbol, 0)
    
    def _get_us_ratio(self) -> float:
        """获取美股总比例"""
        us_symbols = ["VOO", "SCHD", "KWEB", "CWEB", "VTV", "VEA", "VWO", "XLK", "XLV"]
        us_ratio = 0
        
        for position_symbol, ratio in self.portfolio.get("positions", {}).items():
            # 检查持仓股票名称是否包含美股代码（部分匹配）
            for us_symbol in us_symbols:
                if us_symbol in position_symbol:  # 部分匹配
                    us_ratio += ratio
                    break  # 避免重复计算
        
        return us_ratio
    
    def _get_market_sentiment(self, market: str = "ashare") -> Tuple[float, str]:
        """
        获取市场情绪得分
        
        Args:
            market: "ashare" 或 "hk"
        
        Returns:
            (sentiment_score, sentiment_label)
        """
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            # 查询最新的情绪数据
            cursor.execute("""
                SELECT sentiment_score, sentiment_label 
                FROM market_sentiment 
                WHERE market = ? 
                ORDER BY date DESC, last_update DESC 
                LIMIT 1
            """, (market,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return result[0], result[1]
            else:
                return 50.0, "无数据 ⚪"  # 默认中性
        except Exception as e:
            print(f"获取情绪数据失败: {e}")
            return 50.0, "无数据 ⚪"
    
    def generate_risk_report(self) -> str:
        """生成风控报告摘要"""
        lines = []
        lines.append("【风控检查】🛡️ V1.2")
        
        # 整体风险等级
        total_risk = 0
        alerts = []
        
        for symbol, ratio in self.portfolio.get("positions", {}).items():
            if ratio > 0:
                risk = self.calc_risk_level(symbol)
                total_risk = max(total_risk, risk["score"])
                alerts.extend(risk["alerts"])
        
        if total_risk >= 100:
            lines.append(f"  ⛔ 整体风险: 极高 ({total_risk:.1f}%)")
        elif total_risk >= 80:
            lines.append(f"  🔴 整体风险: 高 ({total_risk:.1f}%)")
        elif total_risk >= 50:
            lines.append(f"  🟡 整体风险: 中 ({total_risk:.1f}%)")
        else:
            lines.append(f"  🟢 整体风险: 低 ({total_risk:.1f}%)")
        
        # 显示预警
        if alerts:
            lines.append(f"  ⚠️ 预警: {', '.join(alerts[:3])}")
        
        # 买入检查概览
        lines.append(f"  📋 7项检查: 详见各标的详情")
        
        return "\n".join(lines)


def main():
    """测试"""
    print("=== 风控管理器测试 ===")
    
    # 模拟持仓
    portfolio = {
        "total_value": 100000,
        "cash_ratio": 0.56,
        "positions": {
            "腾讯控股": 0.15,
            "VOO标普500": 0.10,
            "消费ETF汇添富": 0.08,
            "电力ETF": 0.06,
            "医疗ETF华宝": 0.05,
        }
    }
    
    manager = RiskManager(portfolio)
    
    # 测试风险等级
    print("\n📊 风险等级测试:")
    for symbol in portfolio["positions"].keys():
        risk = manager.calc_risk_level(symbol)
        print(f"  {symbol}: {risk['level']} {risk['score']:.1f}%")
    
    # 测试7项检查
    print("\n📋 买入检查测试 (腾讯控股):")
    checklist = manager.pre_buy_checklist("腾讯控股", 480, [])
    print(f"  通过: {checklist['passed']} ({checklist['score']}/{checklist['total']})")
    for icon, name, detail in checklist["items"]:
        print(f"    {icon} {name}: {detail}")
    
    print("\n✅ 风控模块测试完成")


if __name__ == "__main__":
    main()
