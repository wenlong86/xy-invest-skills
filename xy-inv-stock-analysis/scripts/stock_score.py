#!/usr/bin/env python3
"""
基本面五维度评分模块
从 financial_indicators 表读取多年财报数据，给任意股票计算综合基本面评分（0-100）

👤 作者: 小树 🌳
📅 创建日期: 2026-05-14
📝 需求文档: REQ-004 基本面分析增强 - 小马提的P1需求

评分维度：
  1. 盈利能力：ROE、毛利率、净利率（横向行业对比）
  2. 成长性：营收增速、净利增速（连续正增长）
  3. 财务健康：资产负债率、流动比率（偿债能力）
  4. 现金流质量：自由现金流/净利润比率（利润含金量）
  5. 护城河宽度：毛利率稳定性、ROE稳定性（多年维持）

输出：五维度雷达图数据 + 综合分
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

from modules.core.path_config import configure_path
configure_path()

from modules.core.db_helper import get_db_connection
from modules.core.logger import get_logger

logger = get_logger("stock_score")


def _normalize_score(value, min_val, max_val, inverse=False):
    """将数值标准化为0-100分
    inverse=True表示值越小越好（如资产负债率）
    """
    if value is None:
        return 50
    clamped = max(min_val, min(max_val, value))
    if inverse:
        score = int(100 - (clamped - min_val) / (max_val - min_val) * 100)
    else:
        score = int((clamped - min_val) / (max_val - min_val) * 100)
    return max(0, min(100, score))


def get_financial_data(symbol):
    """从 financial_indicators 表读取某股票的财报数据
    返回：按报告日期倒序排列（最新在前）
    """
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 尝试多种代码格式（带/不带 sh/sz 前缀）
    symbol_variants = [symbol]
    if not symbol.startswith(('sh', 'sz')):
        symbol_variants = [f'sh{symbol}', f'sz{symbol}', symbol]
    
    rows = []
    for sym in symbol_variants:
        cur.execute("""
            SELECT symbol, stock_name, report_date, report_type,
                   roe, gross_margin, net_margin, debt_ratio,
                   operating_cf, free_cf, parent_net_profit,
                   revenue_growth, profit_growth
            FROM financial_indicators
            WHERE symbol LIKE ?
            ORDER BY report_date DESC
        """, (f'%{sym.replace("sh","").replace("sz","")}',))
        rows = cur.fetchall()
        if rows:
            break
    
    if not rows:
        logger.warning(f"未找到 {symbol} 的财务数据")
        return None, []
    
    stock_name = rows[0][1]
    # 转为dict列表
    records = []
    for r in rows:
        records.append({
            'symbol': r[0], 'stock_name': r[1], 'report_date': r[2],
            'report_type': r[3], 'roe': r[4], 'gross_margin': r[5],
            'net_margin': r[6], 'debt_ratio': r[7], 'operating_cf': r[8],
            'free_cf': r[9], 'parent_net_profit': r[10],
            'revenue_growth': r[11], 'profit_growth': r[12]
        })
    
    return stock_name, records


def calc_profitability_score(records):
    """盈利能力评分：ROE、毛利率、净利率（参考REQ-004第43-65行）"""
    if not records:
        return 50, {'reason': '无数据'}
    
    latest = records[0]
    roe = latest.get('roe') or 0
    gross_margin = latest.get('gross_margin') or 0
    net_margin = latest.get('net_margin') or 0
    
    # ROE: 0-40% 映射到0-100分
    roe_score = _normalize_score(roe, 0, 40)
    # 毛利率: 0-80% 映射到0-100分
    gm_score = _normalize_score(gross_margin, 0, 80)
    # 净利率: 0-50% 映射到0-100分
    nm_score = _normalize_score(net_margin, 0, 50)
    
    score = int(roe_score * 0.5 + gm_score * 0.3 + nm_score * 0.2)
    details = {
        'roe': roe, 'gross_margin': gross_margin, 'net_margin': net_margin,
        'roe_score': roe_score, 'gm_score': gm_score, 'nm_score': nm_score
    }
    return score, details


def calc_growth_score(records):
    """成长性评分：营收增速、净利增速（连续3年正增长得高分）"""
    if not records or len(records) < 3:
        return 50, {'reason': '数据不足'}
    
    # 取近3年数据
    recent3 = records[:3]
    rev_growths = [r.get('revenue_growth') or 0 for r in recent3]
    profit_growths = [r.get('profit_growth') or 0 for r in recent3]
    
    # 连续正增长加成
    all_positive_rev = all(g > 0 for g in rev_growths if g is not None)
    all_positive_profit = all(g > 0 for g in profit_growths if g is not None)
    
    avg_rev_growth = sum(rev_growths) / len(rev_growths)
    avg_profit_growth = sum(profit_growths) / len(profit_growths)
    
    base_score = _normalize_score((avg_rev_growth + avg_profit_growth) / 2, -20, 50)
    bonus = 15 if (all_positive_rev and all_positive_profit) else 0
    
    score = min(100, base_score + bonus)
    details = {
        'avg_rev_growth': avg_rev_growth, 'avg_profit_growth': avg_profit_growth,
        'all_positive_rev': all_positive_rev, 'all_positive_profit': all_positive_profit,
        'base_score': base_score, 'bonus': bonus
    }
    return score, details


def calc_health_score(records):
    """财务健康评分：资产负债率（REQ-004第47行，<50%优秀，>80%危险）"""
    if not records:
        return 50, {'reason': '无数据'}
    
    latest = records[0]
    debt_ratio = latest.get('debt_ratio') or 50
    
    # 反向评分：资产负债率越低越好
    # 0% = 100分, 50% = 80分, 80% = 30分, 100% = 0分
    if debt_ratio < 50:
        score = int(100 - debt_ratio * 0.4)
    elif debt_ratio < 80:
        score = int(80 - (debt_ratio - 50) * 1.67)
    else:
        score = int(30 - (debt_ratio - 80) * 1.5)
    
    score = max(0, min(100, score))
    details = {'debt_ratio': debt_ratio}
    return score, details


def calc_cashflow_score(records):
    """现金流质量评分：自由现金流/净利润比率（REQ-004第48行，>100%优秀）"""
    if not records:
        return 50, {'reason': '无数据'}
    
    # 多年平均现金转化率
    cf_ratios = []
    for r in records[:4]:
        free_cf = r.get('free_cf') or 0
        profit = r.get('parent_net_profit') or 1
        if profit and abs(profit) > 1:
            cf_ratios.append(abs(free_cf / profit * 100))
    
    if not cf_ratios:
        return 50, {'reason': '无法计算'}
    
    avg_ratio = sum(cf_ratios) / len(cf_ratios)
    # 0-150% 映射到0-100分
    score = _normalize_score(avg_ratio, 0, 150)
    details = {'avg_cash_conversion': avg_ratio, 'periods': len(cf_ratios)}
    return score, details


def calc_moat_score(records):
    """护城河宽度评分：毛利率稳定性、ROE稳定性（REQ-004第49行，多年维持高ROE=宽护城河）"""
    if not records or len(records) < 3:
        return 50, {'reason': '数据不足'}
    
    roes = [(r.get('roe') or 0) for r in records[:5]]
    gms = [(r.get('gross_margin') or 0) for r in records[:5]]
    
    avg_roe = sum(roes) / len(roes)
    avg_gm = sum(gms) / len(gms)
    roe_std = (sum((x - avg_roe) ** 2 for x in roes) / len(roes)) ** 0.5
    gm_std = (sum((x - avg_gm) ** 2 for x in gms) / len(gms)) ** 0.5
    
    # 高均值 + 低波动 = 深护城河
    base_score = _normalize_score(avg_roe, 0, 35) * 0.6 + _normalize_score(avg_gm, 0, 70) * 0.4
    stability_penalty = int((roe_std + gm_std) / 2)  # 波动大扣分
    
    score = max(0, min(100, int(base_score) - stability_penalty))
    details = {
        'avg_roe': avg_roe, 'avg_gm': avg_gm,
        'roe_stability_std': roe_std, 'gm_stability_std': gm_std,
        'base_score': base_score, 'penalty': stability_penalty
    }
    return score, details


def calculate_stock_score(symbol):
    """计算股票五维度基本面综合评分（REQ-004需求一输出格式）
    
    输出格式完全参考REQ-004第52-66行
    """
    stock_name, records = get_financial_data(symbol)
    
    profitability, p_details = calc_profitability_score(records)
    growth, g_details = calc_growth_score(records)
    health, h_details = calc_health_score(records)
    cashflow, c_details = calc_cashflow_score(records)
    moat, m_details = calc_moat_score(records)
    
    total = int(profitability * 0.25 + growth * 0.2 + health * 0.15 + 
                cashflow * 0.2 + moat * 0.2)
    
    latest = records[0] if records else {}
    result = {
        'symbol': symbol,
        'stock_name': stock_name or symbol,
        'total_score': total,
        'profitability': profitability,
        'growth': growth,
        'health': health,
        'cashflow': cashflow,
        'moat': moat,
        'latest_roe': latest.get('roe'),
        'latest_gross_margin': latest.get('gross_margin'),
        'details': {
            'profitability': p_details,
            'growth': g_details,
            'health': h_details,
            'cashflow': c_details,
            'moat': m_details
        }
    }
    return result


# =============================================================================
# 命令行入口
# =============================================================================

if __name__ == "__main__":
    if len(sys.argv) > 1:
        result = calculate_stock_score(sys.argv[1])
    else:
        result = calculate_stock_score("600519")  # 默认贵州茅台
    
    import json
    print("基本面五维度评分结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))
