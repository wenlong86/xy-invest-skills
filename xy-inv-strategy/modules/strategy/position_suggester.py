"""
向阳投资大脑 — 建议持仓算法模块

功能：
- 根据策略信号计算建议持仓比例
- 只对A股生成建议持仓（mx-moni模拟盘只支持A股）
- 支持港股和美股的标记（不支持模拟交易）

设计原则：
- 基于综合信号和综合评分计算建议持仓
- 考虑L2仓位配置（总仓位）
- 限制单只股票最大持仓比例
"""

import os
import sys
import json
from typing import Dict, List, Optional
from datetime import datetime

# 添加项目根目录到sys.path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 导入策略信号模块
from skills.xy_inv_strategy.modules.strategy.strategy_signals import generate_strategy_signals

# A股ETF和个股列表（支持模拟交易）
# 注意：此列表必须与 config/shared/unified_config.json 中的持仓配置保持一致
A_STOCK_LIST = [
    # A股ETF（从持仓配置文件同步）
    "A500ETF南方", "科创50ETF华夏", "医疗ETF易方达", "消费ETF汇添富",
    "电网设备ETF易方达", "红利低波ETF易方达", "自由现金流ETF华夏", "港股消费ETF易方达",
    # A股个股
    "平安银行", "海尔智家"
]

# 港股和美股列表（不支持模拟交易）
NON_A_STOCK_LIST = [
    # 港股
    "腾讯控股", "盈富基金", "小米集团-W", "安硕恒生科技", "XL二南方恒科",
    # 美股
    "CWEB", "KWEB"
]

# 默认配置
DEFAULT_MAX_POSITION = 30  # 单只股票最大持仓比例（%）
DEFAULT_MIN_POSITION = 5   # 单只股票最小持仓比例（%）


def calculate_suggested_position(
    symbol: str,
    signal: str,
    score: float,
    max_position: float = DEFAULT_MAX_POSITION,
    min_position: float = DEFAULT_MIN_POSITION
) -> float:
    """
    计算建议持仓比例
    
    参数：
    - symbol: 股票名称
    - signal: 综合信号（强烈买入/偏多/观望/偏空）
    - score: 综合评分（0-100）
    - max_position: 最大持仓比例（默认30%）
    - min_position: 最小持仓比例（默认5%）
    
    返回：
    - 建议持仓比例（%）
    """
    # 港股和美股不支持模拟交易
    if symbol in NON_A_STOCK_LIST:
        return 0.0
    
    # 根据综合信号和评分计算建议持仓
    if "强烈买入" in signal:
        # 强烈买入：15%-30%
        position = min(max_position, 15 + (score - 60) * 0.5)
    elif "偏多" in signal:
        # 偏多：10%-24%
        position = min(24, 10 + (score - 40) * 0.35)
    elif "观望" in signal:
        # 观望：5%-14%
        position = max(min_position, min(14, score * 0.15))
    else:  # 偏空
        # 偏空：0%-4%
        position = max(0, min(4, score * 0.05))
    
    return round(position, 1)


def get_suggested_positions(
    stock_list: Optional[List[str]] = None,
    total_position: float = 65.0
) -> Dict[str, Dict]:
    """
    获取所有股票的建议持仓
    
    参数：
    - stock_list: 股票列表（默认使用A股列表）
    - total_position: 总仓位比例（默认65%）
    
    返回：
    - {股票名称: {"综合信号": ..., "综合评分": ..., "建议持仓": ..., "支持模拟": ...}}
    """
    if stock_list is None:
        stock_list = A_STOCK_LIST + NON_A_STOCK_LIST
    
    results = {}
    
    for symbol in stock_list:
        try:
            # 判断是否支持模拟交易
            support_mock = symbol in A_STOCK_LIST
            
            # 港股和美股不计算建议持仓
            if not support_mock:
                results[symbol] = {
                    "综合信号": "不支持模拟",
                    "综合评分": 0,
                    "建议持仓": 0.0,
                    "支持模拟": False,
                    "说明": "mx-moni模拟盘只支持A股"
                }
                continue
            
            # 生成策略信号
            signal_data = generate_strategy_signals(symbol)
            
            # 提取综合信号和评分
            signal = signal_data.get("综合信号", "观望")
            score = signal_data.get("综合评分", 0)
            
            # 计算建议持仓
            suggested_position = calculate_suggested_position(symbol, signal, score)
            
            results[symbol] = {
                "综合信号": signal,
                "综合评分": score,
                "建议持仓": suggested_position,
                "支持模拟": support_mock,
                "策略明细": signal_data.get("策略明细", {})
            }
            
        except Exception as e:
            results[symbol] = {
                "综合信号": "错误",
                "综合评分": 0,
                "建议持仓": 0.0,
                "支持模拟": symbol in A_STOCK_LIST,
                "错误": str(e)
            }
    
    return results


def generate_position_report(
    stock_list: Optional[List[str]] = None,
    total_position: float = 65.0
) -> str:
    """
    生成建议持仓报告（Markdown格式）
    
    参数：
    - stock_list: 股票列表
    - total_position: 总仓位比例
    
    返回：
    - Markdown格式的报告
    """
    positions = get_suggested_positions(stock_list, total_position)
    
    report = []
    report.append("## 📊 建议持仓报告\n")
    report.append(f"**总仓位**: {total_position}%\n")
    report.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    report.append("\n### A股建议持仓（支持模拟交易）\n")
    report.append("| 股票名称 | 综合信号 | 综合评分 | 建议持仓 |")
    report.append("|---------|---------|---------|----------|")
    
    a_stock_count = 0
    a_stock_total_position = 0
    
    for symbol, data in positions.items():
        if data.get("支持模拟", False):
            a_stock_count += 1
            a_stock_total_position += data["建议持仓"]
            report.append(
                f"| {symbol} | {data['综合信号']} | {data['综合评分']} | {data['建议持仓']}% |"
            )
    
    report.append(f"\n**A股建议持仓总计**: {a_stock_total_position}%（{a_stock_count}只）\n")
    
    report.append("\n### 港股/美股（不支持模拟交易）\n")
    report.append("| 股票名称 | 说明 |")
    report.append("|---------|------|")
    
    for symbol, data in positions.items():
        if not data.get("支持模拟", False):
            report.append(f"| {symbol} | {data.get('说明', 'mx-moni模拟盘只支持A股')} |")
    
    return "\n".join(report)


# === 测试代码 ===

def test_position_suggester():
    """测试建议持仓算法"""
    print("=" * 60)
    print("测试建议持仓算法")
    print("=" * 60)
    
    # 测试单个股票
    print("\n测试单个股票：")
    test_symbols = ["腾讯控股", "海尔智家", "CWEB", "A500ETF国泰"]
    
    for symbol in test_symbols:
        signal_data = generate_strategy_signals(symbol)
        signal = signal_data.get("综合信号", "观望")
        score = signal_data.get("综合评分", 0)
        
        position = calculate_suggested_position(symbol, signal, score)
        support_mock = symbol in A_STOCK_LIST
        
        print(f"\n{symbol}:")
        print(f"  综合信号: {signal}")
        print(f"  综合评分: {score}")
        print(f"  建议持仓: {position}%")
        print(f"  支持模拟: {support_mock}")
    
    # 测试所有股票
    print("\n" + "=" * 60)
    print("测试所有股票建议持仓")
    print("=" * 60)
    
    positions = get_suggested_positions()
    
    print(f"\n共 {len(positions)} 只股票")
    
    a_count = sum(1 for p in positions.values() if p.get("支持模拟", False))
    non_a_count = len(positions) - a_count
    
    print(f"A股（支持模拟）: {a_count} 只")
    print(f"港股/美股（不支持模拟）: {non_a_count} 只")
    
    # 生成报告
    print("\n" + "=" * 60)
    print("生成建议持仓报告")
    print("=" * 60)
    
    report = generate_position_report()
    print(report)


if __name__ == "__main__":
    test_position_suggester()
