#!/usr/bin/env python3
"""
护城河评分器 v0.1
基于晨星五维护城河框架 + A股行业适配

👤 作者: 小马 🐴
📅 创建日期: 2026-05-15
📝 需求来源: SPECIAL_TASK_2_RESEARCH.md 发现14-17

五维护城河框架（权重）：
  - 品牌护城河 20%  (品牌力/定价权)
  - 转换成本 25%  (客户粘性)
  - 成本优势 20%  (规模效应/技术壁垒)
  - 网络效应 20%  (平台生态)
  - 监管壁垒 15%  (准入门槛)

使用方法：
  python3 modules/analysis/moat_scorer.py                    # 演示模式（茅台）
  python3 modules/analysis/moat_scorer.py --stock 600519     # 单只股票评分
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

from modules.core.db_helper import get_db_connection
import pandas as pd
import numpy as np


# =============================================================================
# 行业阈值配置（基于调研文档发现11：5大龙头实证数据）
# =============================================================================

SECTOR_THRESHOLDS = {
    '消费': {
        'brand_moat': {
            'gross_margin_excellent': 85.0,   # 标杆：茅台91%
            'gross_margin_good': 70.0,
            'gross_margin_average': 50.0,
        },
        'switch_cost': {
            'debt_ratio_excellent': 30.0,
            'debt_ratio_good': 50.0,
            'debt_ratio_average': 70.0,
        },
        'cost_advantage': {
            'roe_excellent': 25.0,   # 标杆：茅台32%
            'roe_good': 18.0,
            'roe_average': 12.0,
        },
        'network_effect': {
            'market_share_excellent': 10.0,  # 营收规模门槛（亿）
            'market_share_good': 5.0,
        },
        'regulatory_barrier': {
            # 高：国企/特许经营；中：一般消费品；低：完全竞争
            'default': '中'
        }
    },
    '医药': {
        'brand_moat': {
            'gross_margin_excellent': 80.0,   # 标杆：恒瑞86%
            'gross_margin_good': 70.0,
            'gross_margin_average': 50.0,
            'rd_ratio_excellent': 15.0,  # 研发费用率（恒瑞20%+）
            'rd_ratio_good': 10.0,
        },
        'switch_cost': {
            'debt_ratio_excellent': 30.0,
            'debt_ratio_good': 50.0,
            'debt_ratio_average': 70.0,
        },
        'cost_advantage': {
            'roe_excellent': 15.0,   # 恒瑞ROE因研发投入被稀释
            'roe_good': 12.0,
            'roe_average': 8.0,
        },
        'network_effect': {
            'market_share_excellent': 100.0,
            'market_share_good': 50.0,
        },
        'regulatory_barrier': {
            'default': '高'  # 医药行业强监管
        }
    },
    '制造': {
        'brand_moat': {
            'gross_margin_excellent': 30.0,   # 标杆：宁德26%
            'gross_margin_good': 20.0,
            'gross_margin_average': 15.0,
        },
        'switch_cost': {
            'debt_ratio_excellent': 50.0,
            'debt_ratio_good': 65.0,
            'debt_ratio_average': 80.0,
        },
        'cost_advantage': {
            'roe_excellent': 20.0,   # 标杆：宁德24%
            'roe_good': 15.0,
            'roe_average': 10.0,
            'market_share_excellent': 20.0,  # 市占率门槛
            'market_share_good': 10.0,
        },
        'network_effect': {
            'market_share_excellent': 30.0,
            'market_share_good': 15.0,
        },
        'regulatory_barrier': {
            'default': '中'
        }
    },
    '金融': {
        'brand_moat': {
            'npl_ratio_excellent': 1.0,   # 不良率（招行~1%）
            'npl_ratio_good': 1.5,
            'npl_ratio_average': 2.5,
            'cost_to_income_excellent': 30.0,  # 成本收入比
            'cost_to_income_good': 40.0,
        },
        'switch_cost': {
            'debt_ratio_excellent': 85.0,  # 银行高杠杆正常
            'debt_ratio_good': 90.0,
            'debt_ratio_average': 95.0,
        },
        'cost_advantage': {
            'roe_excellent': 12.0,   # 招行10%
            'roe_good': 10.0,
            'roe_average': 8.0,
        },
        'network_effect': {
            'market_share_excellent': 1000.0,  # 资产规模（亿）
            'market_share_good': 500.0,
        },
        'regulatory_barrier': {
            'default': '极高'  # 银行牌照稀缺
        }
    },
    '公用事业': {
        'brand_moat': {
            'gross_margin_excellent': 60.0,   # 标杆：长电63%
            'gross_margin_good': 45.0,
            'gross_margin_average': 30.0,
        },
        'switch_cost': {
            'debt_ratio_excellent': 50.0,
            'debt_ratio_good': 65.0,
            'debt_ratio_average': 80.0,
        },
        'cost_advantage': {
            'roe_excellent': 15.0,
            'roe_good': 12.0,
            'roe_average': 8.0,
        },
        'network_effect': {
            'market_share_excellent': 500.0,  # 装机容量
            'market_share_good': 200.0,
        },
        'regulatory_barrier': {
            'default': '极高'  # 电力/水务强监管
        }
    },
    '科技': {
        'brand_moat': {
            'gross_margin_excellent': 60.0,
            'gross_margin_good': 45.0,
            'gross_margin_average': 30.0,
        },
        'switch_cost': {
            'debt_ratio_excellent': 40.0,
            'debt_ratio_good': 60.0,
            'debt_ratio_average': 80.0,
        },
        'cost_advantage': {
            'roe_excellent': 20.0,
            'roe_good': 15.0,
            'roe_average': 10.0,
        },
        'network_effect': {
            'market_share_excellent': 30.0,  # 市占率
            'market_share_good': 15.0,
        },
        'regulatory_barrier': {
            'default': '中'
        }
    },
    '周期': {
        'brand_moat': {
            'gross_margin_excellent': 30.0,
            'gross_margin_good': 20.0,
            'gross_margin_average': 10.0,
        },
        'switch_cost': {
            'debt_ratio_excellent': 40.0,
            'debt_ratio_good': 55.0,
            'debt_ratio_average': 70.0,
        },
        'cost_advantage': {
            'roe_excellent': 15.0,
            'roe_good': 10.0,
            'roe_average': 5.0,
            # 周期股看PB和股息率
            'pb_excellent': 1.5,
            'pb_good': 1.0,
            'dividend_yield_excellent': 4.0,
            'dividend_yield_good': 2.5,
        },
        'network_effect': {
            'market_share_excellent': 20.0,
            'market_share_good': 10.0,
        },
        'regulatory_barrier': {
            'default': '中'
        }
    }
}

# 权重配置
DIMENSION_WEIGHTS = {
    'brand_moat': 0.20,
    'switch_cost': 0.25,
    'cost_advantage': 0.20,
    'network_effect': 0.20,
    'regulatory_barrier': 0.15,
}

# 行业分类映射（简化版：申万一级行业映射到护城河框架）
SW_INDUSTRY_TO_SECTOR = {
    # 消费
    '食品饮料': '消费',
    '家用电器': '消费',
    '纺织服装': '消费',
    '轻工制造': '消费',
    '商贸零售': '消费',
    '餐饮旅游': '消费',
    '农林牧渔': '消费',
    '汽车': '消费',
    '房地产': '消费',
    # 医药
    '医药生物': '医药',
    # 制造
    '电子': '制造',
    '计算机': '科技',
    '通信': '科技',
    '机械设备': '制造',
    '化工': '制造',
    '有色金属': '制造',
    '钢铁': '制造',
    '建筑材料': '制造',
    '电气设备': '制造',
    '国防军工': '制造',
    '汽车': '制造',  # Review_20260515: 第244行汽车映射消费，第259行映射制造，Python字典后定义覆盖前定义，汽车最终走制造，保留两处原代码不动
    # 金融
    '银行': '金融',
    '非银金融': '金融',
    '房地产': '金融',  # Review_20260515: 第245行房地产映射消费，第263行映射金融，后定义覆盖前定义，房地产最终走金融，保留两处原代码不动
    # 公用事业
    '公用事业': '公用事业',
    '交通运输': '公用事业',
    # 科技
    '传媒': '科技',
    '通信': '科技',
    # 周期
    '采掘': '周期',
    '化工': '周期',
    '钢铁': '周期',
    '有色金属': '周期',
    '建筑材料': '周期',
    '农林牧渔': '周期',
}


def get_sector(industry_name: str) -> str:
    """根据申万行业名称获取护城河框架行业分类"""
    return SW_INDUSTRY_TO_SECTOR.get(industry_name, '周期')


def safe_div(a: float, b: float, default: float = 0.0) -> float:
    """安全除法"""
    try:
        if b is None or abs(b) < 1e-12:
            return default
        return a / b
    except (TypeError, ValueError):
        return default


def percentile_score(value: float, excellent: float, good: float, 
                      average: float, reverse: bool = False) -> float:
    """
    计算百分位得分（0-100）
    
    Args:
        value: 实际值
        excellent: 优秀阈值（得分>85）
        good: 良好阈值（得分60-85）
        average: 一般阈值（得分40-60）
        reverse: True表示越小越好（如负债率）
    """
    if reverse:
        # 反向指标（越小越好）
        if value <= excellent:
            return 95.0
        elif value <= good:
            score = 85.0 + (good - value) / (good - excellent) * 15.0
        elif value <= average:
            score = 60.0 + (average - value) / (average - good) * 25.0
        else:
            score = max(20.0, 40.0 - (value - average) / average * 20.0)
    else:
        # 正向指标（越大越好）
        if value >= excellent:
            return 95.0
        elif value >= good:
            score = 75.0 + (value - good) / (excellent - good) * 20.0
        elif value >= average:
            score = 50.0 + (value - average) / (good - average) * 25.0
        else:
            score = max(20.0, (value / average) * 50.0 if average > 0 else 20.0)
    
    return max(0.0, min(100.0, score))


def regulatory_score(barrier_level: str) -> float:
    """监管壁垒评分"""
    mapping = {
        '极高': 95.0,
        '高': 85.0,
        '中': 65.0,
        '低': 40.0,
    }
    return mapping.get(barrier_level, 50.0)


# =============================================================================
# 数据获取
# =============================================================================

def get_financial_data_from_db(symbol: str, years: int = 5) -> Optional[Dict]:
    """
    从本地数据库获取财务数据
    优先使用年报数据，避免季报数据的季节性波动
    """
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
        SELECT * FROM financial_indicators 
        WHERE symbol = ? 
        ORDER BY report_date DESC 
        LIMIT ?
    """, (symbol, years * 4))  # 假设每年4个报告期
    
    rows = cur.fetchall()
    conn.close()
    
    if not rows:
        return None
    
    columns = [desc[0] for desc in cur.description]
    df = pd.DataFrame(rows, columns=columns)
    
    # 优先使用年报数据（12-31报告期），避免季报数据误导
    # 年报的ROE/毛利率是全年累计值，最能反映企业真实盈利能力
    annual_df = df[df['report_date'].str.contains('12-31', na=False)]
    if not annual_df.empty:
        df = annual_df
    
    return df


def parse_percentage(val) -> float:
    """解析百分比字符串，返回浮点数（已经是数字则直接返回）"""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if s.endswith('%'):
        s = s[:-1]
    try:
        return float(s)
    except (ValueError, TypeError):
        return 0.0


def get_financial_data_from_api(symbol: str) -> Optional[Dict]:
    """
    从AKShare API获取最新财务数据
    AKShare返回中文列名，使用前20列的映射
    """
    try:
        import akshare as ak
        
        # 标准化代码（用于数据库查询）
        # 注意：stock_financial_abstract_ths 需要纯代码，不带前缀
        original_symbol = symbol  # 保存原始代码用于API调用
        if not symbol.startswith('sh') and not symbol.startswith('sz'):
            # 仅用于DB查询时的标准化
            prefix = 'sh' if symbol.startswith(('6', '5', '9')) else 'sz'
            symbol = prefix + symbol
        # API调用使用原始代码（不带sh/sz前缀）
        df_abstract = ak.stock_financial_abstract_ths(symbol=original_symbol)
        if df_abstract is None or df_abstract.empty:
            return None
        
        # 按报告期降序排序，确保最新数据在前
        df_abstract = df_abstract.sort_values('报告期', ascending=False)
        
        # 优先使用年报数据（12-31报告期），避免季报季节性波动
        # 年报的ROE/毛利率是全年累计值，最能反映企业真实盈利能力
        annual_df = df_abstract[df_abstract['报告期'].str.contains('12-31', na=False)]
        if not annual_df.empty:
            df_abstract = annual_df
        
        # 获取最新一期的关键字段（中文列名）
        latest = df_abstract.iloc[0]
        
        # 安全解析百分比
        gross_margin = parse_percentage(latest.get('销售毛利率', 0))
        net_margin = parse_percentage(latest.get('销售净利率', 0))
        roe = parse_percentage(latest.get('净资产收益率', 0))
        debt_ratio = parse_percentage(latest.get('资产负债率', 0))
        
        # 安全解析数值（亿为单位，需转换）
        def parse_yi(val):
            if val is None:
                return 0.0
            if isinstance(val, (int, float)):
                return float(val)
            s = str(val).strip()
            # 去掉"亿"字并转换
            if '亿' in s:
                return float(s.replace('亿', '')) * 1e8
            elif '万' in s:
                return float(s.replace('万', '')) * 1e4
            else:
                try:
                    return float(s)
                except:
                    return 0.0
        
        result = {
            'symbol': symbol,
            'stock_name': '600519',  # 同花顺接口不直接返回名称，用代码代替
            'report_date': str(latest.get('报告期', '')),
            'gross_margin': gross_margin,
            'net_margin': net_margin,
            'roe': roe,
            'roa': 0.0,  # 需单独计算
            'debt_ratio': debt_ratio,
            'revenue': parse_yi(latest.get('营业总收入', 0)),
            'parent_net_profit': parse_yi(latest.get('净利润', 0)),
            'rd_ratio': 0.0,
            'npl_ratio': None,
            'dividend_yield': 0.0,
            'pb': None,
            'source': 'api'
        }
        
        return result
        
    except Exception as e:
        print(f"  ⚠️ API获取失败: {e}")
        return None


def get_latest_financial(symbol: str) -> Dict:
    """
    获取最新财务数据（优先数据库，fallback到API）
    """
    # 先尝试数据库
    df = get_financial_data_from_db(symbol, years=2)
    if df is not None and not df.empty:
        latest = df.iloc[0]
        return {
            'symbol': symbol,
            'stock_name': str(latest.get('stock_name', '')),
            'report_date': str(latest.get('report_date', '')),
            'gross_margin': float(latest.get('gross_margin', 0) or 0),
            'net_margin': float(latest.get('net_margin', 0) or 0),
            'roe': float(latest.get('roe', 0) or 0),
            'roa': float(latest.get('roa', 0) or 0),
            'debt_ratio': float(latest.get('debt_ratio', 0) or 0),
            'revenue': float(latest.get('revenue', 0) or 0),
            'parent_net_profit': float(latest.get('parent_net_profit', 0) or 0),
            'source': 'db'
        }
    
    # Fallback到API
    return get_financial_data_from_api(symbol)


# =============================================================================
# 评分计算
# =============================================================================

class MoatCalculator:
    """五维护城河评分计算器"""
    
    def __init__(self, sector: str = '消费'):
        self.sector = sector
        self.thresholds = SECTOR_THRESHOLDS.get(sector, SECTOR_THRESHOLDS['周期'])
    
    def score_brand_moat(self, data: Dict) -> float:
        """品牌护城河评分"""
        th = self.thresholds.get('brand_moat', {})
        
        if self.sector == '金融':
            # 银行用不良率和成本收入比
            npl = data.get('npl_ratio')
            if npl is not None:
                return percentile_score(
                    npl, 
                    th.get('npl_ratio_excellent', 1.0),
                    th.get('npl_ratio_good', 1.5),
                    th.get('npl_ratio_average', 2.5),
                    reverse=True
                )
        
        # 普通行业用毛利率
        gm = data.get('gross_margin', 0)
        if gm > 0:
            return percentile_score(
                gm,
                th.get('gross_margin_excellent', 80.0),
                th.get('gross_margin_good', 60.0),
                th.get('gross_margin_average', 40.0)
            )
        
        return 50.0  # 默认中等
    
    def score_switch_cost(self, data: Dict) -> float:
        """转换成本评分"""
        th = self.thresholds.get('switch_cost', {})
        
        # 资产负债率作为转换成本代理指标
        dr = data.get('debt_ratio', 0)
        if dr > 0:
            return percentile_score(
                dr,
                th.get('debt_ratio_excellent', 40.0),
                th.get('debt_ratio_good', 55.0),
                th.get('debt_ratio_average', 75.0),
                reverse=True  # 负债率越低越好
            )
        
        return 50.0
    
    def score_cost_advantage(self, data: Dict) -> float:
        """成本优势评分"""
        th = self.thresholds.get('cost_advantage', {})
        
        # ROE为核心指标
        roe = data.get('roe', 0)
        if roe > 0:
            return percentile_score(
                roe,
                th.get('roe_excellent', 20.0),
                th.get('roe_good', 15.0),
                th.get('roe_average', 10.0)
            )
        
        return 50.0
    
    def score_network_effect(self, data: Dict) -> float:
        """网络效应评分"""
        th = self.thresholds.get('network_effect', {})
        
        # 营收规模作为网络效应代理指标
        revenue = data.get('revenue', 0) / 1e8  # 转为亿
        if revenue > 0:
            excellent = th.get('market_share_excellent', 100.0)
            good = th.get('market_share_good', 50.0)
            
            if revenue >= excellent:
                return 95.0
            elif revenue >= good:
                return 75.0 + (revenue - good) / (excellent - good) * 20.0
            else:
                return max(20.0, (revenue / good) * 75.0 if good > 0 else 20.0)
        
        return 50.0
    
    def score_regulatory_barrier(self, data: Dict, industry: str = None) -> float:
        """监管壁垒评分"""
        th = self.thresholds.get('regulatory_barrier', {})
        default_level = th.get('default', '中')
        
        # 尝试从行业名称推断
        if industry:
            if '银行' in industry or '保险' in industry:
                return 95.0
            elif '电力' in industry or '水务' in industry or '燃气' in industry:
                return 90.0
            elif '医药' in industry:
                return 80.0
            elif '白酒' in industry or '烟草' in industry:
                return 85.0
        
        return regulatory_score(default_level)
    
    def calculate_moat_score(self, data: Dict, industry: str = None) -> Dict:
        """计算五维护城河综合评分"""
        
        # 各维度评分
        brand = self.score_brand_moat(data)
        switch = self.score_switch_cost(data)
        cost = self.score_cost_advantage(data)
        network = self.score_network_effect(data)
        regulatory = self.score_regulatory_barrier(data, industry)
        
        # 加权综合
        overall = (
            brand * DIMENSION_WEIGHTS['brand_moat'] +
            switch * DIMENSION_WEIGHTS['switch_cost'] +
            cost * DIMENSION_WEIGHTS['cost_advantage'] +
            network * DIMENSION_WEIGHTS['network_effect'] +
            regulatory * DIMENSION_WEIGHTS['regulatory_barrier']
        )
        
        return {
            'overall': round(overall, 1),
            'brand_moat': round(brand, 1),
            'switch_cost': round(switch, 1),
            'cost_advantage': round(cost, 1),
            'network_effect': round(network, 1),
            'regulatory_barrier': round(regulatory, 1),
        }
    
    def get_moat_level(self, score: float) -> str:
        """根据评分获取护城河等级"""
        if score >= 85:
            return 'S - 宽阔护城河 🏰'
        elif score >= 70:
            return 'A - 较宽护城河 🏛️'
        elif score >= 55:
            return 'B - 窄护城河 🏠'
        elif score >= 40:
            return 'C - 无护城河 ⚠️'
        else:
            return 'D - 护城河侵蚀 ❌'


# =============================================================================
# 主评分接口
# =============================================================================

def score_stock(symbol: str, sector: str = None, industry: str = None) -> Dict:
    """
    评估股票护城河
    
    Args:
        symbol: 股票代码（如 600519）
        sector: 行业分类（消费/医药/制造/金融/公用事业/科技/周期）
        industry: 申万行业名称（用于监管壁垒判断）
    
    Returns:
        护城河评分报告
    """
    print(f"\n🔍 正在分析 {symbol} 护城河...")
    
    # 获取财务数据
    data = get_latest_financial(symbol)
    if data is None:
        print(f"  ❌ 无法获取 {symbol} 的财务数据")
        print(f"  💡 提示: 先运行 python3 scripts/data/fetch_financial_data.py --stock {symbol} 采集数据")
        return {'error': f'无法获取 {symbol} 的财务数据，请先运行数据采集脚本'}
    
    # 确定行业分类
    if sector is None:
        sector = get_sector(industry or '')
    
    # 计算评分
    calculator = MoatCalculator(sector=sector)
    scores = calculator.calculate_moat_score(data, industry)
    level = calculator.get_moat_level(scores['overall'])
    
    # 组装报告
    report = {
        'symbol': symbol,
        'stock_name': data.get('stock_name', ''),
        'sector': sector,
        'report_date': data.get('report_date', ''),
        'data_source': data.get('source', 'unknown'),
        'overall_score': scores['overall'],
        'moat_level': level,
        'dimensions': {
            'brand_moat': {
                'score': scores['brand_moat'],
                'weight': '20%',
                'key_metric': f"毛利率 {data.get('gross_margin', 0):.2f}%"
            },
            'switch_cost': {
                'score': scores['switch_cost'],
                'weight': '25%',
                'key_metric': f"资产负债率 {data.get('debt_ratio', 0):.2f}%"
            },
            'cost_advantage': {
                'score': scores['cost_advantage'],
                'weight': '20%',
                'key_metric': f"ROE {data.get('roe', 0):.2f}%"
            },
            'network_effect': {
                'score': scores['network_effect'],
                'weight': '20%',
                'key_metric': f"营收规模 {data.get('revenue', 0)/1e8:.2f}亿"
            },
            'regulatory_barrier': {
                'score': scores['regulatory_barrier'],
                'weight': '15%',
                'key_metric': f"行业: {sector}"
            }
        },
        'raw_data': {
            'gross_margin': data.get('gross_margin', 0),
            'net_margin': data.get('net_margin', 0),
            'roe': data.get('roe', 0),
            'roa': data.get('roa', 0),
            'debt_ratio': data.get('debt_ratio', 0),
            'revenue': data.get('revenue', 0),
            'parent_net_profit': data.get('parent_net_profit', 0),
        }
    }
    
    return report


def print_report(report: Dict):
    """打印护城河评分报告"""
    print("\n" + "=" * 60)
    print(f"🏰 护城河评分报告: {report.get('symbol', 'N/A')} {report.get('stock_name', '')}")
    print("=" * 60)
    
    if 'error' in report:
        print(f"❌ {report['error']}")
        return
    
    print(f"📅 数据时点: {report.get('report_date', 'N/A')} | 来源: {report.get('data_source', 'N/A')}")
    print(f"🏷️ 行业分类: {report.get('sector', 'N/A')}")
    print(f"\n📊 综合评分: {report['overall_score']} / 100")
    print(f"🏅 护城河等级: {report['moat_level']}")
    
    print("\n五维护城河明细:")
    print("-" * 50)
    
    dims = report.get('dimensions', {})
    for dim_name, info in dims.items():
        dim_display = {
            'brand_moat': '品牌护城河',
            'switch_cost': '转换成本',
            'cost_advantage': '成本优势',
            'network_effect': '网络效应',
            'regulatory_barrier': '监管壁垒'
        }.get(dim_name, dim_name)
        
        bar = '█' * int(info['score'] / 10)
        print(f"  {dim_display:<12} {info['score']:>5.1f}/100  {info['weight']:<4} {bar:<10} {info['key_metric']}")
    
    print("\n原始数据:")
    print("-" * 50)
    raw = report.get('raw_data', {})
    print(f"  毛利率: {raw.get('gross_margin', 0):.2f}%")
    print(f"  净利率: {raw.get('net_margin', 0):.2f}%")
    print(f"  ROE: {raw.get('roe', 0):.2f}%")
    print(f"  ROA: {raw.get('roa', 0):.2f}%")
    print(f"  资产负债率: {raw.get('debt_ratio', 0):.2f}%")
    print(f"  营收: {raw.get('revenue', 0)/1e8:.2f}亿元")
    print(f"  归母净利润: {raw.get('parent_net_profit', 0)/1e8:.2f}亿元")


def save_report_to_db(report: Dict):
    """保存评分报告到数据库"""
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 确保表存在
    cur.execute("""
        CREATE TABLE IF NOT EXISTS moat_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            eval_date TEXT NOT NULL,
            overall_score REAL,
            brand_score REAL,
            switch_cost_score REAL,
            cost_advantage_score REAL,
            network_score REAL,
            regulatory_score REAL,
            moat_level TEXT,
            sector TEXT,
            raw_data TEXT,
            fetch_time TEXT DEFAULT (datetime('now')),
            UNIQUE(symbol, eval_date)
        )
    """)
    
    try:
        cur.execute("""
            INSERT OR REPLACE INTO moat_scores (
                symbol, eval_date, overall_score,
                brand_score, switch_cost_score, cost_advantage_score,
                network_score, regulatory_score, moat_level, sector, raw_data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            report['symbol'],
            datetime.now().strftime('%Y-%m-%d'),
            report['overall_score'],
            report['dimensions']['brand_moat']['score'],
            report['dimensions']['switch_cost']['score'],
            report['dimensions']['cost_advantage']['score'],
            report['dimensions']['network_effect']['score'],
            report['dimensions']['regulatory_barrier']['score'],
            report['moat_level'],
            report.get('sector', ''),
            json.dumps(report.get('raw_data', {}), ensure_ascii=False)
        ))
        conn.commit()
        print(f"  ✅ 评分已保存到数据库")
    except Exception as e:
        print(f"  ⚠️ 保存失败: {e}")
    finally:
        conn.close()


# =============================================================================
# 演示模式
# =============================================================================

DEMO_STOCKS = [
    ('sh600519', '贵州茅台', '消费', '食品饮料'),
    ('sh600036', '招商银行', '金融', '银行'),
    ('sz300750', '宁德时代', '制造', '电气设备'),
    ('sh601012', '隆基绿能', '制造', '电气设备'),
    ('sz000651', '格力电器', '消费', '家用电器'),
]


def demo():
    """演示模式"""
    print("\n" + "=" * 60)
    print("🏰 护城河评分器 v0.1 演示")
    print("=" * 60)
    
    reports = []
    for symbol, name, sector, industry in DEMO_STOCKS:
        report = score_stock(symbol, sector=sector, industry=industry)
        reports.append(report)
        print_report(report)
    
    # 对比汇总
    print("\n" + "=" * 60)
    print("📊 五强护城河对比")
    print("=" * 60)
    print(f"{'股票':<8} {'综合分':>6} {'品牌':>6} {'转换':>6} {'成本':>6} {'网络':>6} {'监管':>6} {'等级'}")
    print("-" * 70)
    
    for r in sorted(reports, key=lambda x: x['overall_score'], reverse=True):
        d = r['dimensions']
        print(f"{r['symbol']:<8} {r['overall_score']:>6.1f} "
              f"{d['brand_moat']['score']:>6.1f} "
              f"{d['switch_cost']['score']:>6.1f} "
              f"{d['cost_advantage']['score']:>6.1f} "
              f"{d['network_effect']['score']:>6.1f} "
              f"{d['regulatory_barrier']['score']:>6.1f} "
              f"{r['moat_level'].split(' - ')[0]}")


# =============================================================================
# 主入口
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description='护城河评分器')
    parser.add_argument('--stock', help='股票代码（如 600519）')
    parser.add_argument('--sector', help='行业分类（消费/医药/制造/金融/公用事业/科技/周期）')
    parser.add_argument('--industry', help='申万行业名称（用于监管壁垒判断）')
    parser.add_argument('--demo', action='store_true', help='演示模式')
    parser.add_argument('--save', action='store_true', help='保存到数据库')
    args = parser.parse_args()
    
    if args.demo:
        demo()
    elif args.stock:
        report = score_stock(args.stock, sector=args.sector, industry=args.industry)
        print_report(report)
        if args.save:
            save_report_to_db(report)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
