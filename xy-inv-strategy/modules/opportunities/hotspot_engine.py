#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
热点与机会挖掘系统核心模块
支持小龙（技术面）和小马（基本面）各自独立挖掘
数据按平台分离存储
核心原则：热点 ≠ 机会
"""

import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod

@dataclass
class Hotspot:
    """热点数据结构"""
    id: str
    name: str
    type: str  # sector, stock, theme
    discovery_time: str
    source: str
    confidence: float  # 0-1
    impact_level: str  # high, medium, low
    stocks: List[str]
    reason: str
    risk_note: str
    tags: List[str]
    is_opportunity: bool = False
    opportunity_note: str = ""

@dataclass
class Opportunity:
    """机会数据结构"""
    id: str
    name: str
    type: str  # undervalued, breakout, reversal, event_driven, growth, sector_rotation
    time_frame: str  # short, medium, long
    stocks: List[str]
    reason: str
    confidence: float
    expected_return: str = ""
    time_horizon: str = ""
    risk_level: str = "medium"  # low, medium, high
    entry_suggestion: str = ""
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []

@dataclass
class DailyData:
    """每日热点与机会记录"""
    date: str
    platform: str
    role: str
    hotspots: List[Hotspot]
    opportunities: List[Opportunity]
    summary: str

@dataclass
class WeeklyReport:
    """每周深度报告 - 支持小马策略复盘和小龙机会分析双视角"""
    week: str  # 周编号，如 "2026-W20"
    platform: str  # 平台标识 "hermes" 或 "openclaw"
    role: str  # 角色昵称
    overview: str  # 本周概述
    top_hotspots: List[Hotspot]  # 本周Top热点列表
    opportunity_analysis: List[Dict]  # 机会分析（按时间维度分类）
    risk_warnings: List[str]  # 风险提示列表
    next_week_outlook: str  # 下周展望

    # ═══ 小马专属字段：历史复盘相关 ═══
    # 这些字段用于小马周报的历史热点追溯和信号复盘追踪
    # 小龙周报不使用这些字段，但仍需初始化避免报错
    trading_signals: List[Dict] = None  # 本周发出的交易信号列表
    signal_performance: List[Dict] = None  # 历史信号的复盘结果（含盈亏追踪）
    historical_review: Dict = None  # 历史热点回顾，包含:
                                    #   - last_week: 上周热点列表
                                    #   - last_month: 本月热点列表

    def __post_init__(self):
        """初始化小马专属字段，避免None导致的访问错误"""
        if self.trading_signals is None:
            self.trading_signals = []
        if self.signal_performance is None:
            self.signal_performance = []
        if self.historical_review is None:
            self.historical_review = {}

class HotspotSource(ABC):
    """热点数据源抽象基类"""
    
    @abstractmethod
    def fetch(self) -> List[Dict]:
        """获取原始数据"""
        pass
    
    @abstractmethod
    def parse(self, raw_data: List[Dict]) -> List[Hotspot]:
        """解析数据为热点对象"""
        pass

class OpportunitySource(ABC):
    """机会数据源抽象基类"""
    
    @abstractmethod
    def fetch(self) -> List[Dict]:
        """获取原始数据"""
        pass
    
    @abstractmethod
    def parse(self, raw_data: List[Dict]) -> List[Opportunity]:
        """解析数据为机会对象"""
        pass

class OpportunityEngine:
    """机会分析器"""
    
    def __init__(self, platform: str):
        self.platform = platform
        self.hotspots = []
        self.opportunities = []
    
    def add_hotspot(self, hotspot: Hotspot):
        """添加热点"""
        self.hotspots.append(hotspot)
    
    def add_opportunity(self, opportunity: Opportunity):
        """添加机会"""
        self.opportunities.append(opportunity)
    
    def calculate_hotspot_score(self, hotspot: Hotspot) -> float:
        """计算热点评分"""
        return hotspot.confidence
    
    def calculate_opportunity_score(self, opportunity: Opportunity) -> float:
        """计算机会评分"""
        # 估值水平: 30%
        # 基本面质量: 25%
        # 技术形态: 20%
        # 催化剂: 15%
        # 风险收益比: 10%
        return opportunity.confidence
    
    def filter_top_hotspots(self, top_n: int = 5) -> List[Hotspot]:
        """筛选Top N热点"""
        sorted_hotspots = sorted(
            self.hotspots, 
            key=lambda x: self.calculate_hotspot_score(x), 
            reverse=True
        )
        return sorted_hotspots[:top_n]
    
    def filter_opportunities_by_timeframe(self, timeframe: str) -> List[Opportunity]:
        """按时间维度筛选机会"""
        return [o for o in self.opportunities if o.time_frame == timeframe]
    
    def filter_opportunities_by_risk(self, max_risk: str = "high") -> List[Opportunity]:
        """按风险等级筛选机会"""
        risk_order = {"low": 0, "medium": 1, "high": 2}
        return [o for o in self.opportunities if risk_order.get(o.risk_level, 2) <= risk_order.get(max_risk, 2)]
    
    def generate_summary(self) -> str:
        """生成摘要"""
        hotspot_summary = ""
        opportunity_summary = ""
        
        if self.hotspots:
            top_hotspots = self.filter_top_hotspots(3)
            hotspot_names = [h.name for h in top_hotspots]
            hotspot_summary = f"今日热点集中在{', '.join(hotspot_names)}等板块"
        
        if self.opportunities:
            short_count = len(self.filter_opportunities_by_timeframe("short"))
            medium_count = len(self.filter_opportunities_by_timeframe("medium"))
            long_count = len(self.filter_opportunities_by_timeframe("long"))
            opportunity_summary = f"发现{short_count}个短期、{medium_count}个中期、{long_count}个长期机会"
        
        if hotspot_summary and opportunity_summary:
            return f"{hotspot_summary}；{opportunity_summary}"
        elif hotspot_summary:
            return hotspot_summary
        elif opportunity_summary:
            return opportunity_summary
        else:
            return "今日暂无明显热点和机会"

class OpportunityStorage:
    """机会数据存储"""

    def __init__(self, platform: str):
        self.platform = platform
        self.base_dir = f"data/{platform}/opportunities"
        self._ensure_dirs()
    
    def _ensure_dirs(self):
        """确保目录存在"""
        os.makedirs(f"{self.base_dir}/daily", exist_ok=True)
        os.makedirs(f"{self.base_dir}/weekly", exist_ok=True)
    
    def save_daily(self, daily_data: DailyData):
        """保存每日数据"""
        date_str = daily_data.date
        filepath = f"{self.base_dir}/daily/{date_str}.json"
        
        data = {
            "date": daily_data.date,
            "platform": daily_data.platform,
            "role": daily_data.role,
            "hotspots": [self._hotspot_to_dict(h) for h in daily_data.hotspots],
            "opportunities": [self._opportunity_to_dict(o) for o in daily_data.opportunities],
            "summary": daily_data.summary
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load_daily(self, date: str) -> Optional[DailyData]:
        """加载每日数据"""
        filepath = f"{self.base_dir}/daily/{date}.json"
        if not os.path.exists(filepath):
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return DailyData(
            date=data['date'],
            platform=data['platform'],
            role=data['role'],
            hotspots=[self._dict_to_hotspot(h) for h in data['hotspots']],
            opportunities=[self._dict_to_opportunity(o) for o in data['opportunities']],
            summary=data['summary']
        )
    
    def save_weekly(self, weekly_report: WeeklyReport):
        """保存周报"""
        filepath = f"{self.base_dir}/weekly/{weekly_report.week}.json"
        
        data = {
            "week": weekly_report.week,
            "platform": weekly_report.platform,
            "role": weekly_report.role,
            "overview": weekly_report.overview,
            "top_hotspots": [self._hotspot_to_dict(h) for h in weekly_report.top_hotspots],
            "opportunity_analysis": weekly_report.opportunity_analysis,
            "risk_warnings": weekly_report.risk_warnings,
            "next_week_outlook": weekly_report.next_week_outlook,
            # ═══ 小马专属字段：复盘相关数据 ═══
            # trading_signals: 本周发出的交易信号列表
            # signal_performance: 历史信号复盘结果（含盈亏）
            # historical_review: 历史热点回顾（上周 + 本月）
            "trading_signals": weekly_report.trading_signals,
            "signal_performance": weekly_report.signal_performance,
            "historical_review": weekly_report.historical_review
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _hotspot_to_dict(self, hotspot: Hotspot) -> Dict:
        """热点对象转字典"""
        return {
            "id": hotspot.id,
            "name": hotspot.name,
            "type": hotspot.type,
            "discovery_time": hotspot.discovery_time,
            "source": hotspot.source,
            "confidence": hotspot.confidence,
            "impact_level": hotspot.impact_level,
            "stocks": hotspot.stocks,
            "reason": hotspot.reason,
            "risk_note": hotspot.risk_note,
            "tags": hotspot.tags,
            "is_opportunity": hotspot.is_opportunity,
            "opportunity_note": hotspot.opportunity_note
        }
    
    def _dict_to_hotspot(self, data: Dict) -> Hotspot:
        """字典转热点对象"""
        return Hotspot(
            id=data['id'],
            name=data['name'],
            type=data['type'],
            discovery_time=data['discovery_time'],
            source=data['source'],
            confidence=data['confidence'],
            impact_level=data['impact_level'],
            stocks=data['stocks'],
            reason=data['reason'],
            risk_note=data.get('risk_note', ''),
            tags=data['tags'],
            is_opportunity=data.get('is_opportunity', False),
            opportunity_note=data.get('opportunity_note', '')
        )
    
    def _opportunity_to_dict(self, opportunity: Opportunity) -> Dict:
        """机会对象转字典"""
        return {
            "id": opportunity.id,
            "name": opportunity.name,
            "type": opportunity.type,
            "time_frame": opportunity.time_frame,
            "stocks": opportunity.stocks,
            "reason": opportunity.reason,
            "confidence": opportunity.confidence,
            "expected_return": opportunity.expected_return,
            "time_horizon": opportunity.time_horizon,
            "risk_level": opportunity.risk_level,
            "entry_suggestion": opportunity.entry_suggestion,
            "tags": opportunity.tags
        }
    
    def _dict_to_opportunity(self, data: Dict) -> Opportunity:
        """字典转机会对象"""
        return Opportunity(
            id=data['id'],
            name=data['name'],
            type=data['type'],
            time_frame=data['time_frame'],
            stocks=data['stocks'],
            reason=data['reason'],
            confidence=data['confidence'],
            expected_return=data.get('expected_return', ''),
            time_horizon=data.get('time_horizon', ''),
            risk_level=data.get('risk_level', 'medium'),
            entry_suggestion=data.get('entry_suggestion', ''),
            tags=data.get('tags', [])
        )

class HermesWeeklyReporter:
    """小马专属周报生成器 - 策略复盘视角"""

    @staticmethod
    def generate_weekly_report(weekly_data: WeeklyReport) -> str:
        """生成小马周报：策略复盘 + 归因分析 + 规则迭代"""
        report = f"【小马策略周报】{weekly_data.week}\n"
        report += f"策略分析师：{weekly_data.role}\n"
        report += "=" * 40 + "\n\n"

        # 一、本周策略有效性复盘
        report += "一、本周策略有效性复盘\n"
        report += "-" * 40 + "\n"

        # 热点质量评估
        if weekly_data.top_hotspots:
            report += "热点质量：\n"
            for h in weekly_data.top_hotspots[:3]:
                stars = '⭐' * min(5, int(h.confidence * 5))
                quality = "高" if h.confidence > 0.7 else "中" if h.confidence > 0.4 else "低"
                report += f"  • {h.name} [{stars}] 置信{h.confidence:.2f} | 质量:{quality}\n"
                if h.is_opportunity:
                    report += f"    → 确认为机会：{h.opportunity_note or '有效'}\n"
                else:
                    report += f"    → 非机会：{h.opportunity_note or '信号弱'}\n"
        else:
            report += "  [本周无热点数据]\n"

        # 机会命中率评估
        if weekly_data.opportunity_analysis:
            total = len(weekly_data.opportunity_analysis)
            short_count = len([a for a in weekly_data.opportunity_analysis if a.get('time_frame') == 'short'])
            medium_count = len([a for a in weekly_data.opportunity_analysis if a.get('time_frame') == 'medium'])
            long_count = len([a for a in weekly_data.opportunity_analysis if a.get('time_frame') == 'long'])

            report += f"\n机会分布：共{total}个机会\n"
            report += f"  • 短期：{short_count}个\n"
            report += f"  • 中期：{medium_count}个\n"
            report += f"  • 长期：{long_count}个\n"
        else:
            report += "\n  [本周无机会数据]\n"

        # 二、因子与规则归因分析
        report += "\n二、因子与规则归因分析\n"
        report += "-" * 40 + "\n"
        report += "[待回测数据补充因子IC和规则有效率]\n"

        # 三、风险回顾
        report += "\n三、风险回顾\n"
        report += "-" * 40 + "\n"
        if weekly_data.risk_warnings:
            for w in weekly_data.risk_warnings:
                report += f"⚠️ {w}\n"
        else:
            report += "[暂无风险提示]\n"

        # 四、下周策略建议
        report += "\n四、下周策略建议\n"
        report += "-" * 40 + "\n"
        report += f"{weekly_data.next_week_outlook}\n"

        # 五、规则迭代记录
        report += "\n五、规则迭代记录\n"
        report += "-" * 40 + "\n"
        report += "[待补充本周规则调整说明]\n"

        # ═══════════════════════════════════════════════════
        # 第六节：历史热点复盘（上上周 + 本月）
        # ═══════════════════════════════════════════════════
        # 目的：回顾之前挖掘的热点是否得到市场验证
        # 数据来源：从 storage.load_daily() 加载历史每日数据
        report += "\n六、历史热点复盘\n"
        report += "-" * 40 + "\n"
        historical_review = weekly_data.historical_review or {}
        # last_week: 上周（上周的上周，即两周前）的热点
        last_week_hotspots = historical_review.get('last_week', [])
        # last_month: 本月以来的热点
        last_month_hotspots = historical_review.get('last_month', [])

        if last_week_hotspots:
            report += "📅 上周热点回顾：\n"
            for h in last_week_hotspots[:5]:
                stars = '⭐' * min(5, int(h.get('confidence', 0) * 5))
                hit = "✅ 已验证" if h.get('verified') else "❓ 待验证"
                report += f"  • {h.get('name', '未知')} [{stars}] {hit}\n"
                if h.get('signal_given'):
                    report += f"    → 信号：{h.get('signal_given')} | 结果：{h.get('result', '待跟踪')}\n"
        else:
            report += "📅 上周热点：[暂无数据]\n"

        if last_month_hotspots:
            report += "\n📆 本月热点回顾：\n"
            for h in last_month_hotspots[:5]:
                stars = '⭐' * min(5, int(h.get('confidence', 0) * 5))
                hit = "✅ 已验证" if h.get('verified') else "❓ 待验证"
                report += f"  • {h.get('name', '未知')} [{stars}] {hit}\n"
                if h.get('signal_given'):
                    report += f"    → 信号：{h.get('signal_given')} | 结果：{h.get('result', '待跟踪')}\n"
        else:
            report += "\n📆 本月热点：[暂无数据]\n"

        # ═══════════════════════════════════════════════════
        # 第七节：信号复盘追踪
        # ═══════════════════════════════════════════════════
        # 目的：追踪历史交易信号的盈亏情况
        # 数据结构：signal_performance 列表，每项包含 stock/signal/buy_price/current_price/profit
        # 状态判断：profit > 0 盈利 | profit < 0 亏损 | profit == 0 进行中
        report += "\n七、信号复盘追踪\n"
        report += "-" * 40 + "\n"
        signal_perf = weekly_data.signal_performance or []
        if signal_perf:
            for sig in signal_perf[:5]:
                # 根据盈亏值判断信号状态
                profit_val = sig.get('profit', 0)
                if profit_val > 0:
                    status = "✅ 盈利"
                elif profit_val < 0:
                    status = "❌ 亏损"
                else:
                    status = "⏳ 进行中"
                report += f"  • {sig.get('stock', '未知')} 信号：{sig.get('signal', 'N/A')} → {status}\n"
                report += f"    买入价：{sig.get('buy_price', 'N/A')} | 当前价：{sig.get('current_price', 'N/A')} | 盈亏：{profit_val:.2f}%\n"
        else:
            report += "  [本周暂无信号或信号跟踪中]\n"

        # ═══════════════════════════════════════════════════
        # 第八节：下周策略建议
        # ═══════════════════════════════════════════════════
        # 基于前七节复盘结论，给出可执行的投资建议
        report += "\n八、下周策略建议\n"
        report += "-" * 40 + "\n"
        report += f"{weekly_data.next_week_outlook}\n"

        report += "\n" + "=" * 40 + "\n"
        report += "报告生成时间：{}\n".format(datetime.now().strftime("%Y-%m-%d %H:%M"))

        return report


class HermesDailyReporter:
    """小马专属日报生成器 - 投资建议视角"""

    @staticmethod
    def generate_daily_report(daily_data: DailyData) -> str:
        """生成小马日报：仓位分析 + 宏观解读 + 操作建议"""
        report = f"【小马投资早报】{daily_data.date}\n"
        report += f"分析师：{daily_data.role}\n"
        report += "=" * 40 + "\n\n"

        # 一、今日热点与机会
        report += "一、今日热点与机会\n"
        report += "-" * 40 + "\n"

        if daily_data.hotspots:
            report += "📈 热点关注：\n"
            for h in daily_data.hotspots[:3]:
                stars = '⭐' * min(5, int(h.confidence * 5))
                report += f"  • {h.name} [{stars}] {h.reason}\n"
                if h.is_opportunity:
                    report += f"    → 机会确认：{h.opportunity_note or '有效信号'}\n"
        else:
            report += "  [暂无热点]\n"

        if daily_data.opportunities:
            short_opps = [o for o in daily_data.opportunities if o.time_frame == "short"]
            medium_opps = [o for o in daily_data.opportunities if o.time_frame == "medium"]
            long_opps = [o for o in daily_data.opportunities if o.time_frame == "long"]

            if short_opps:
                report += "\n🚀 短期机会：\n"
                for o in short_opps[:2]:
                    report += f"  • {', '.join(o.stocks)}：{o.reason}\n"
                    report += f"    风险等级：{o.risk_level} | 入场建议：{o.entry_suggestion or '[待定]'}\n"

            if medium_opps:
                report += "\n📊 中期机会：\n"
                for o in medium_opps[:2]:
                    report += f"  • {', '.join(o.stocks)}：{o.reason}\n"
                    report += f"    预期收益：{o.expected_return or '[待定]'} | 时间：{o.time_horizon}\n"

            if long_opps:
                report += "\n💎 长期机会：\n"
                for o in long_opps[:2]:
                    report += f"  • {', '.join(o.stocks)}：{o.reason}\n"
        else:
            report += "\n[暂无机会信号]\n"

        # 二、宏观与市场情绪
        report += "\n二、宏观与市场情绪\n"
        report += "-" * 40 + "\n"
        report += "[待结合宏观数据补充]\n"

        # 三、操作建议
        report += "\n三、操作建议\n"
        report += "-" * 40 + "\n"
        report += "[待结合市场分析输出具体建议]\n"

        report += "\n" + "=" * 40 + "\n"
        report += f"报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}\n"

        return report


class OpportunityReporter:
    """小龙专属日报生成器 - 数据推送视角"""

    @staticmethod
    def generate_daily_report(daily_data: DailyData) -> str:
        """生成日报摘要"""
        report = f"【机会速递】{daily_data.date}\n\n"
        
        # 热点部分
        if daily_data.hotspots:
            report += "📈 今日热点：\n"
            for i, hotspot in enumerate(daily_data.hotspots[:3], 1):
                stars = '⭐' * min(5, int(hotspot.confidence * 5))
                report += f"{i}. {hotspot.name} (热度: {stars}) - {hotspot.reason}\n"
                if hotspot.risk_note:
                    report += f"   → ⚠️ {hotspot.risk_note}\n"
        
        # 机会部分
        if daily_data.opportunities:
            report += "\n💡 今日机会：\n"
            
            short_opps = [o for o in daily_data.opportunities if o.time_frame == "short"]
            medium_opps = [o for o in daily_data.opportunities if o.time_frame == "medium"]
            long_opps = [o for o in daily_data.opportunities if o.time_frame == "long"]
            
            if short_opps:
                for opp in short_opps[:2]:
                    report += f"【短期】{', '.join(opp.stocks)} - {opp.reason}\n"
            
            if medium_opps:
                for opp in medium_opps[:2]:
                    report += f"【中期】{', '.join(opp.stocks)} - {opp.reason}\n"
            
            if long_opps:
                for opp in long_opps[:2]:
                    report += f"【长期】{', '.join(opp.stocks)} - {opp.reason}\n"
        
        report += f"\n📊 分析师：{daily_data.role}\n"
        
        return report
    
    @staticmethod
    def generate_weekly_report(weekly_data: WeeklyReport) -> str:
        """生成周报深度分析"""
        report = f"【机会深度分析】{weekly_data.week}\n\n"
        report += f"分析师：{weekly_data.role}\n\n"
        
        # 本周热点回顾
        report += "一、本周热点回顾\n"
        report += f"{weekly_data.overview}\n\n"
        
        # 热点持续性分析
        report += "二、热点持续性分析\n"
        report += "| 热点 | 置信度 | 评级 | 是否机会 |\n"
        report += "|------|--------|------|----------|\n"
        for hotspot in weekly_data.top_hotspots[:5]:
            stars = '⭐' * min(5, int(hotspot.confidence * 5))
            is_opp = "是" if hotspot.is_opportunity else f"否（{hotspot.opportunity_note}）" if hotspot.opportunity_note else "否"
            report += f"| {hotspot.name} | {hotspot.confidence:.2f} | {stars} | {is_opp} |\n"
        
        # 机会分类分析
        report += "\n三、机会分类分析\n"
        
        # 按时间维度分组
        short_analysis = [a for a in weekly_data.opportunity_analysis if a.get('time_frame') == 'short']
        medium_analysis = [a for a in weekly_data.opportunity_analysis if a.get('time_frame') == 'medium']
        long_analysis = [a for a in weekly_data.opportunity_analysis if a.get('time_frame') == 'long']
        
        if short_analysis:
            report += "\n【短期机会】\n"
            report += "| 标的 | 类型 | 理由 |\n"
            report += "|------|------|------|\n"
            for analysis in short_analysis[:3]:
                report += f"| {analysis.get('sector', '')} | {analysis.get('type', '')} | {analysis.get('analysis', '')[:30]}... |\n"
        
        if medium_analysis:
            report += "\n【中期机会】\n"
            report += "| 标的 | 类型 | 预期收益 | 时间 |\n"
            report += "|------|------|----------|------|\n"
            for analysis in medium_analysis[:3]:
                report += f"| {analysis.get('sector', '')} | {analysis.get('type', '')} | {analysis.get('expected_return', '')} | {analysis.get('time_horizon', '')} |\n"
        
        if long_analysis:
            report += "\n【长期机会】\n"
            report += "| 标的 | 类型 | 预期收益 | 时间 |\n"
            report += "|------|------|----------|------|\n"
            for analysis in long_analysis[:3]:
                report += f"| {analysis.get('sector', '')} | {analysis.get('type', '')} | {analysis.get('expected_return', '')} | {analysis.get('time_horizon', '')} |\n"
        
        # 风险提示
        if weekly_data.risk_warnings:
            report += "\n四、风险提示\n"
            for warning in weekly_data.risk_warnings:
                report += f"⚠️ {warning}\n"
        
        # 下周展望
        report += f"\n五、下周展望\n{weekly_data.next_week_outlook}\n"
        
        return report

def generate_hotspot_id() -> str:
    """生成唯一热点ID"""
    return f"hotspot_{int(datetime.now().timestamp())}"

def generate_opportunity_id() -> str:
    """生成唯一机会ID"""
    return f"opp_{int(datetime.now().timestamp())}"

def get_current_week() -> str:
    """获取当前周（ISO格式）"""
    return datetime.now().strftime("%Y-W%W")

def get_current_date() -> str:
    """获取当前日期"""
    return datetime.now().strftime("%Y-%m-%d")

def get_timeframe_label(timeframe: str) -> str:
    """获取时间维度标签"""
    labels = {
        "short": "短期",
        "medium": "中期",
        "long": "长期"
    }
    return labels.get(timeframe, timeframe)

def get_risk_label(risk_level: str) -> str:
    """获取风险等级标签"""
    labels = {
        "low": "🟢 低风险",
        "medium": "🟡 中风险",
        "high": "🔴 高风险"
    }
    return labels.get(risk_level, risk_level)

if __name__ == "__main__":
    # 测试代码
    engine = OpportunityEngine("openclaw")

    # 添加示例热点
    hotspot = Hotspot(
        id=generate_hotspot_id(),
        name="AI芯片",
        type="sector",
        discovery_time=datetime.now().isoformat(),
        source="板块涨幅排行",
        confidence=0.85,
        impact_level="high",
        stocks=["北方华创", "澜起科技"],
        reason="英伟达发布新芯片",
        risk_note="短期涨幅较大",
        tags=["AI", "半导体"],
        is_opportunity=False,
        opportunity_note="涨幅已高，暂不建议追入"
    )
    engine.add_hotspot(hotspot)

    # 添加示例机会
    opportunity = Opportunity(
        id=generate_opportunity_id(),
        name="低位股挖掘",
        type="undervalued",
        time_frame="medium",
        stocks=["XXX股票", "YYY股票"],
        reason="基本面改善，估值处于低位",
        confidence=0.75,
        expected_return="15-20%",
        time_horizon="1-2个月",
        risk_level="medium",
        entry_suggestion="回调至XX元附近可关注",
        tags=["价值投资", "低位布局"]
    )
    engine.add_opportunity(opportunity)

    # 生成摘要
    print(engine.generate_summary())

    # 保存数据
    storage = OpportunityStorage("openclaw")
    daily = DailyData(
        date=get_current_date(),
        platform="openclaw",
        role="小龙",
        hotspots=[hotspot],
        opportunities=[opportunity],
        summary=engine.generate_summary()
    )
    storage.save_daily(daily)
    print("Daily data saved!")