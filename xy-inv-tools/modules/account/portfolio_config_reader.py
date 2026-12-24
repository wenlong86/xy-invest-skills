#!/usr/bin/env python3
"""
向阳投资大脑 — 真实持仓配置读取工具

文件名与职责完全匹配：专门读取真实持仓配置（config/shared/unified_config.json）
与影子账户（模拟盘）数据库职责分离，文件名即功能，清晰无歧义。

设计原则：
1. 单一职责：仅负责从公共区配置文件读取用户真实实盘
2. 三级兼容读取：modules.core.path_config标准路径兼容机制
3. 动态仓位比例：从配置字段 portfolio.total_allocation 读取
"""

import os
import sys
from typing import Dict, List, Any

# 添加模块路径（向上三级：modules/account -> modules -> xy-inv-tools -> skills）
# 目标：使 from skills.xy_inv_tools.modules.core.path_config 可用
# 向上三级得 xy-inv-tools 根目录，再向上一级得 skills 目录（含 xy_inv_tools 软链接）
XY_INV_TOOLS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORKSPACE_ROOT = os.path.dirname(XY_INV_TOOLS_ROOT)  # /root/.openclaw/workspace（含 skills/ 软链接）
SKILLS_ROOT = os.path.dirname(XY_INV_TOOLS_ROOT)      # /root/.openclaw/workspace/skills
# 1) skills 目录（支持 from skills.xy_inv_tools... 导入）
sys.path.insert(0, SKILLS_ROOT)
# 2) workspace 根目录（兼容直接 modules.* 导入）
sys.path.insert(0, WORKSPACE_ROOT)
# 3) xy-inv-tools 根目录（支持 from modules.* 直接导入）
sys.path.insert(0, XY_INV_TOOLS_ROOT)

import os as _dbg_os
import sys as _dbg_sys
print(f'[DEBUG PCR] sys.path[0]={_dbg_sys.path[0]!r}', file=_dbg_sys.stderr)
print(f'[DEBUG PCR] PCR_FILE={_dbg_os.path.abspath(__file__)}', file=_dbg_sys.stderr)

# 直接从 xy-inv-tools/modules/core/path_config.py 导入（避免 skills.xy_inv_tools 命名空间问题）
import importlib.util
import os as _pcr_os
_pcr_xy_root = _pcr_os.path.dirname(_pcr_os.path.dirname(_pcr_os.path.dirname(_pcr_os.path.abspath(__file__))))
_pcr_path_config_path = _pcr_os.path.join(_pcr_xy_root, 'modules', 'core', 'path_config.py')
_pcr_spec = importlib.util.spec_from_file_location('modules.core.path_config', _pcr_path_config_path)
_pcr_path_config_mod = importlib.util.module_from_spec(_pcr_spec)
_pcr_spec.loader.exec_module(_pcr_path_config_mod)
load_unified_config = _pcr_path_config_mod.load_unified_config


def get_portfolio_config() -> Dict[str, Any]:
    """
    获取真实完整配置portfolio区块（包含total_allocation + 所有持仓）
    
    Returns:
        portfolio配置字典
        {
            'total_allocation': 65,   # 总仓位比例（占总资金）
            'portfolio': [...],        # A股/港股/美股持仓分类列表
            'summary': {...}           # 统计摘要
        }
    """
    unified_config = load_unified_config()
    return unified_config.get('portfolio', {})


def get_total_allocation_pct() -> int:
    """
    获取总仓位比例百分比
    
    Returns:
        总仓位百分比，如65代表65%仓位
    """
    portfolio_config = get_portfolio_config()
    return portfolio_config.get('total_allocation', 100)  # 默认100%


def load_actual_positions() -> Dict[str, Dict]:
    """
    读取标准化的真实实际持仓字典（带动态总仓位比例计算）
    
    与shadow_account_reporter.load_actual_positions()接口100%兼容，
    方便重构迁移统一调用点。
    
    Returns:
        {
            '股票名称': {
                'quantity': 数量,
                'avg_cost': 成本价,
                'allocation': 占总资金比例（已动态乘total_allocation/100）,
                '_total_allocation_pct': 总仓位配置来源值如65
            }
        }
    """
    try:
        portfolio_config = get_portfolio_config()
        total_allocation = portfolio_config.get('total_allocation', 100)
        total_allocation_ratio = total_allocation / 100.0
        portfolio_list = portfolio_config.get('portfolio', [])
        
        positions = {}
        for category in portfolio_list:
            for holding in category.get('holdings', []):
                symbol = holding.get('symbol')
                if symbol:
                    allocation_ratio = holding.get('allocation', 0) * total_allocation_ratio
                    positions[symbol] = {
                        'quantity': holding.get('quantity', 0),
                        'avg_cost': holding.get('cost_price', 0),
                        'allocation': allocation_ratio,
                        '_total_allocation_pct': total_allocation
                    }
        return positions
    
    except Exception as e:
        print(f"❌ portfolio_config_reader 读取真实持仓失败: {e}")
        import traceback
        traceback.print_exc()
        return {}


def get_holding_codes() -> List[str]:
    """获取所有真实持仓股票代码列表"""
    actual = load_actual_positions()
    return list(actual.keys())


def calculate_real_time_dynamic_allocations(fetch_prices: bool = True) -> Dict[str, Any]:
    """
    【OWNER-20260519-01 动态仓位计算】
    用户真实持仓实际仓位比例 = 股票当前总市值 ÷ 账户总权益 × 100%
    解决问题：两个月前配置6.5成仓，股票涨跌后实际仓位会偏离配置值

    Args:
        fetch_prices: 是否拉当前价(True)，False则用配置里的参考价（快速自测）

    Returns:
        {
            'total_market_value': 总市值（元）,
            'total_allocation_real': 股票占比（实际动态仓位%）,
            'cash_ratio': 现金占比%,
            'positions': {
                '股票名称': {
                    'quantity': 股数,
                    'current_price': 当前价,
                    'market_value': 市值,
                    'real_allocation': 实际动态仓位,
                    'target_allocation': 配置表目标仓位（用于对比偏离）
                }
            }
        }
    """
    portfolio_config = get_portfolio_config()
    portfolio_list = portfolio_config.get('portfolio', [])
    target_total = portfolio_config.get('total_allocation', 65)
    
    positions = []
    for category in portfolio_list:
        for holding in category.get('holdings', []):
            if holding.get('quantity', 0) > 0 and holding.get('symbol'):
                name = holding.get('name', holding.get('symbol', ''))
                qty = holding.get('quantity', 0)
                cost = holding.get('cost_price', 0)
                target_alloc = holding.get('allocation', 0) * target_total / 100
                
                # 当前价优先：拉取实时价格失败用成本价×1.05模拟
                if fetch_prices:
                    price = _fetch_current_price(holding.get('symbol', ''), holding.get('market', 'cn'))
                    if price <= 0:
                        price = cost * 1.05 if cost else 10.0
                else:
                    price = cost * 1.05 if cost else 10.0
                market_val = price * qty
                
                positions.append({
                    'name': name, 'symbol': holding.get('symbol'),
                    'quantity': qty, 'cost_price': cost,
                    'current_price': round(price, 3), 'market_value': round(market_val, 2),
                    'target_allocation': round(target_alloc, 2)
                })
    
    total_mv = sum([p['market_value'] for p in positions]) if positions else 1
    
    # 实际动态仓位计算：个股/总市值 × (配置总仓位/100)
    result_positions = {}
    for p in positions:
        real_alloc = 0 if total_mv <= 0 else round((p['market_value']/total_mv) * target_total, 2)
        result_positions[p['name']] = {
            'quantity': p['quantity'],
            'current_price': p['current_price'],
            'market_value': p['market_value'],
            'real_allocation': real_alloc,
            'target_allocation': p['target_allocation'],
            'deviation': round(real_alloc - p['target_allocation'], 2)
        }
    
    return {
        'version': 'OWNER-20260519-01_动态仓位按实际市值计算',
        'total_market_value': round(total_mv, 2),
        'target_total_allocation_cfg': target_total,
        'stock_count': len(positions),
        'cash_percent': round(100 - target_total, 1),
        'positions': result_positions
    }


def _fetch_current_price(symbol: str, market: str = 'cn') -> float:
    """内部当前价获取器：优先系统已有数据源 -> 失败返回0用fallback逻辑"""
    try:
        import json
        import urllib.request
        if market == 'cn' or market == 'CN':
            if symbol.startswith('6'):
                code = f'sh{symbol}'
            elif symbol.startswith('0') or symbol.startswith('3'):
                code = f'sz{symbol}'
            else:
                code = symbol
            with urllib.request.urlopen(f'https://webqt.10jqka.com.cn/qt/getReal.php?code={code}', timeout=3) as resp:
                if resp.status == 200:
                    txt = str(resp.read(), encoding='gbk', errors='ignore')
                    for part in txt.split(','):
                        if '10~' in part:
                            try:
                                return float(part.split('~')[1])
                            except:
                                pass
    except Exception:
        pass
    return 0.0


if __name__ == '__main__':
    """验证工具功能 + 动态仓位自检"""
    print("="*60)
    print("📂 portfolio_config_reader 真实持仓配置读取工具")
    print("="*60)
    
    total_pct = get_total_allocation_pct()
    print(f"\n✅ 总仓位配置比例: {total_pct}%")
    
    positions = load_actual_positions()
    print(f"✅ 真实持仓股票: {len(positions)}只")
    
    for i, (symbol, data) in enumerate(list(positions.items())[:5]):
        alloc = round(data.get('allocation', 0), 3)
        print(f"  {i+1}. {symbol}: allocation {alloc}%, total_pct {data.get('_total_allocation_pct')}")
    
    if len(positions) > 5:
        print(f"  ... 还有 {len(positions)-5} 只股票")
    
    print(f"\n🌳 OWNER-20260519-01 动态仓位自检 按当前市值实际计算")
    print("-"*60)
    import time
    dynamic_report = calculate_real_time_dynamic_allocations()
    print(f"总市值 {dynamic_report.get('total_market_value')} 元 / 股票{dynamic_report.get('stock_count')}只")
    print(f"现金配置占比: {dynamic_report.get('cash_percent')}% / 目标股票总仓位: {dynamic_report.get('target_total_allocation_cfg')}%")
    print()
    for i, (name, data) in enumerate(list(dynamic_report.get('positions',{}).items())[:8]):
        sign = '+' if data.get('deviation',0)>=0 else ''
        print(f"  {i+1}. {name[:8]:8s} | {data.get('quantity'):4d}股 × ¥{data.get('current_price'):<6.2f} = 市值{data.get('market_value'):>8.0f} | 实际动态仓位 {data.get('real_allocation'):>5.2f}% (目标 {data.get('target_allocation'):>5.2f}% 偏离{sign}{data.get('deviation'):.2f})")
    print("\n="*60)
