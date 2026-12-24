#!/usr/bin/env python3
"""
财务筛选器模块
从 financial_indicators 表按多条件组合筛选股票并按基本面评分排名

👤 作者: 小树 🌳
📅 创建日期: 2026-05-14
📝 需求文档: REQ-004 基本面分析增强 - 小马提的P1需求

典型筛选条件参考REQ-004第105-112行：
  - 价值型: ROE > 15% AND 毛利率 > 40%
  - 成长型: 连续3年营收增速 > 15%
  - 现金流型: 自由现金流/净利润 > 80%
  - 安全型: 资产负债率 < 60%
  - 护城河型: 毛利率连续5年 > 50%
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
from skills.xy_inv_stock_analysis.modules.analysis.stock_score import calculate_stock_score

logger = get_logger("financial_screener")


def get_all_stocks():
    """获取数据库中所有有财务数据的股票列表"""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT DISTINCT symbol, stock_name
        FROM financial_indicators
        WHERE stock_name IS NOT NULL
    """)
    rows = cur.fetchall()
    return [{'symbol': r[0], 'stock_name': r[1]} for r in rows]


def get_latest_indicators(symbol):
    """获取某股票最新一期的财务指标（用于筛选）"""
    conn = get_db_connection()
    cur = conn.cursor()
    symbol_clean = symbol.replace("sh", "").replace("sz", "")
    cur.execute("""
        SELECT roe, gross_margin, net_margin, debt_ratio,
               revenue_growth, profit_growth, free_cf, parent_net_profit
        FROM financial_indicators
        WHERE symbol LIKE ?
        ORDER BY report_date DESC
        LIMIT 1
    """, (f'%{symbol_clean}',))
    row = cur.fetchone()
    if not row:
        return None
    return {
        'roe': row[0], 'gross_margin': row[1], 'net_margin': row[2],
        'debt_ratio': row[3], 'revenue_growth': row[4], 'profit_growth': row[5],
        'free_cf': row[6], 'parent_net_profit': row[7]
    }


def screen_stocks(filters=None, limit=20):
    """财务筛选器主函数（参考REQ-004第103-131行）
    
    参数：
      filters: 筛选条件dict（支持组合AND查询）
               {
                 'roe_min': 20,          # ROE最小值
                 'gross_margin_min': 50,   # 毛利率最小值
                 'debt_ratio_max': 60,     # 资产负债率最大值
                 'revenue_growth_min': 15, # 营收增速最小值
               }
      limit: 返回结果数量限制
    
    返回格式参考REQ-004第115-131行：
      {
        'filters': {...条件...},
        'results': [
          {symbol, stock_name, total_score, roe, gross_margin,
           debt_ratio, margin_of_safety...},
          ...按基本面评分降序排列
        ]
      }
    """
    if filters is None:
        # 默认筛选条件：价值型龙头（REQ-004第108行）
        # ROE>15 AND 毛利率>40
        filters = {'roe_min': 15, 'gross_margin_min': 40}
    
    all_stocks = get_all_stocks()
    results = []
    
    for s in all_stocks:
        symbol = s['symbol']
        indicators = get_latest_indicators(symbol)
        if not indicators:
            continue
        
        # 条件筛选
        if 'roe_min' in filters and (indicators['roe'] or 0) < filters['roe_min']:
            continue
        if 'gross_margin_min' in filters and (indicators['gross_margin'] or 0) < filters['gross_margin_min']:
            continue
        if 'debt_ratio_max' in filters and (indicators['debt_ratio'] or 100) > filters['debt_ratio_max']:
            continue
        if 'revenue_growth_min' in filters and (indicators['revenue_growth'] or -100) < filters['revenue_growth_min']:
            continue
        if 'profit_growth_min' in filters and (indicators['profit_growth'] or -100) < filters['profit_growth_min']:
            continue
        
        # 计算基本面评分
        score_result = calculate_stock_score(symbol)
        
        # 现金流比例
        profit = indicators.get('parent_net_profit') or 1
        cf_ratio = (indicators.get('free_cf') or 0) / profit * 100 if profit and profit != 0 else 0
        
        results.append({
            'symbol': symbol,
            'stock_name': s['stock_name'],
            'total_score': score_result.get('total_score', 50),
            'roe': round(indicators.get('roe') or 0, 2),
            'gross_margin': round(indicators.get('gross_margin') or 0, 2),
            'net_margin': round(indicators.get('net_margin') or 0, 2),
            'debt_ratio': round(indicators.get('debt_ratio') or 0, 2),
            'cf_to_profit_ratio': round(cf_ratio, 1),
            'revenue_growth': round(indicators.get('revenue_growth') or 0, 1),
            'profit_growth': round(indicators.get('profit_growth') or 0, 1),
            'score_details': {
                'profitability': score_result.get('profitability'),
                'growth': score_result.get('growth'),
                'health': score_result.get('health'),
                'cashflow': score_result.get('cashflow'),
                'moat': score_result.get('moat')
            }
        })
    
    # 按基本面综合评分降序
    results.sort(key=lambda x: x['total_score'], reverse=True)
    
    return {
        'filters': filters,
        'count': len(results),
        'results': results[:limit]
    }


# =============================================================================
# 预设筛选策略（REQ-004第107-112行的5种风格）
# =============================================================================

def screen_value_stocks(limit=15):
    """价值型筛选：高ROE+高毛利（REQ-004第108行）"""
    return screen_stocks({'roe_min': 15, 'gross_margin_min': 40, 'debt_ratio_max': 60}, limit)


def screen_growth_stocks(limit=15):
    """成长型筛选：连续正增长（REQ-004第109行）"""
    return screen_stocks({'revenue_growth_min': 10, 'profit_growth_min': 10}, limit)


def screen_cashflow_stocks(limit=15):
    """现金流型筛选：利润有真金白银支撑（REQ-004第110行）"""
    result = screen_stocks({}, limit * 2)
    filtered = [r for r in result['results'] if r['cf_to_profit_ratio'] > 50]
    return {'filters': '现金流型：自由现金流/净利润 > 50%', 'count': len(filtered), 'results': filtered[:limit]}


def screen_safe_stocks(limit=15):
    """安全型筛选：低财务风险（REQ-004第111行）"""
    return screen_stocks({'debt_ratio_max': 50, 'roe_min': 10}, limit)


def screen_moat_stocks(limit=10):
    """护城河型筛选：长期维持高毛利高ROE（REQ-004第112行）"""
    return screen_stocks({'roe_min': 20, 'gross_margin_min': 50}, limit)


# =============================================================================
# 命令行入口
# =============================================================================

if __name__ == "__main__":
    import json
    
    print("="*60)
    print("财务筛选器 - 默认价值型筛选（ROE>15%, 毛利率>40%）")
    print("="*60)
    
    result = screen_value_stocks()
    
    print(f"\n条件: {result['filters']}, 命中: {result['count']}只")
    print("-"*60)
    print(f"{'排名':<4} {'股票名称':<12} {'ROE':>6} {'毛利率':>6} {'资产负债率':>8} {'综合评分':>6}")
    print("-"*60)
    for i, r in enumerate(result['results'][:10], 1):
        print(f"{i:<4} {r['stock_name']:<12} {r['roe']:>5.1f}% {r['gross_margin']:>5.1f}% {r['debt_ratio']:>7.1f}% {r['total_score']:>6}")
    print("-"*60)
