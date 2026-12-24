#!/usr/bin/env python3
"""
向阳投资大脑 — 交易行为分析器
从"诊股"到"诊人"，分析交易者行为偏差

核心算法：
1. 处置效应检测：avg_loss_days / avg_win_days
   - > 2.0 = 严重处置效应（赚了就跑，亏了死扛）
2. 连续亏损效应：连亏3次后的胜率
   - 胜率崩塌 = 心理崩溃
3. 交易期望值：win_rate * avg_win - (1-win_rate) * abs(avg_loss)
   - 正期望值 = 长期赚钱，负期望值 = 长期亏钱

行为健康评分（0-100）：
- 胜率：40%权重
- 盈亏比：30%权重
- 处置效应：20%权重
- 连续亏损效应：10%权重
"""

import os
import sys
import json
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('BehaviorAnalyzer')


@dataclass
class Trade:
    """交易记录数据结构"""
    symbol: str
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    position: float
    pnl_pct: float  # 收益率
    pnl_amount: float  # 盈亏金额
    hold_days: int  # 持仓天数


@dataclass
class BehaviorProfile:
    """行为画像数据结构"""
    overall_score: float
    win_rate: float
    profit_loss_ratio: float
    disposition_ratio: float
    avg_win_days: float
    avg_loss_days: float
    expectancy: float
    warnings: List[str]
    hold_day_bias: Dict  # 处置效应详细信息


class BehaviorAnalyzer:
    """
    交易行为分析器
    
    功能：
    1. 分析交易者行为偏差
    2. 检测处置效应
    3. 评估行为健康度
    """
    
    def __init__(self):
        self.thresholds = {
            'disposition_effect': 2.0,      # 处置效应阈值
            'win_rate_good': 0.5,           # 良好胜率阈值
            'win_rate_bad': 0.35,           # 较差胜率阈值
            'profit_loss_ratio_good': 2.0,  # 良好盈亏比阈值
            'profit_loss_ratio_bad': 1.0,   # 较差盈亏比阈值
        }
    
    def analyze_trades(self, trades: List[Dict]) -> Dict:
        """
        分析交易记录
        
        Args:
            trades: 交易记录列表
            [
                {
                    'symbol': 'AAPL',
                    'entry_date': '2024-01-01',
                    'exit_date': '2024-01-10',
                    'entry_price': 150.0,
                    'exit_price': 160.0,
                    'return': 0.067,  # 收益率
                    'profit': 1000,   # 盈亏金额
                },
                ...
            ]
        
        Returns:
            {
                'win_rate': float,              # 胜率
                'avg_win': float,               # 平均盈利
                'avg_loss': float,              # 平均亏损
                'profit_loss_ratio': float,     # 盈亏比
                'expectancy': float,            # 交易期望值
                'avg_win_days': float,          # 盈利持仓天数
                'avg_loss_days': float,         # 亏损持仓天数
                'disposition_ratio': float,     # 处置效应比率
                'behavior_score': float,        # 行为健康评分（0-100）
                'warnings': List[str],          # 警告信息
            }
        """
        if not trades:
            return {'win_rate': 0, 'behavior_score': 0, 'warnings': ['无交易记录']}
        
        logger.info(f"分析{len(trades)}笔交易记录")
        
        # 分离盈利和亏损交易
        wins = [t for t in trades if t.get('return', 0) > 0]
        losses = [t for t in trades if t.get('return', 0) < 0]
        
        # 基本统计
        total_trades = len(trades)
        win_count = len(wins)
        loss_count = len(losses)
        
        win_rate = win_count / total_trades if total_trades > 0 else 0
        
        # 平均盈亏
        avg_win = np.mean([t.get('profit', 0) for t in wins]) if wins else 0
        avg_loss = np.mean([t.get('profit', 0) for t in losses]) if losses else 0
        
        # 盈亏比
        profit_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # 交易期望值
        expectancy = win_rate * abs(avg_win) - (1 - win_rate) * abs(avg_loss)
        
        # 持仓时间分析
        avg_win_days = 0
        avg_loss_days = 0
        
        if wins:
            win_days = []
            for t in wins:
                if 'entry_date' in t and 'exit_date' in t:
                    try:
                        entry = datetime.strptime(t['entry_date'], '%Y-%m-%d')
                        exit = datetime.strptime(t['exit_date'], '%Y-%m-%d')
                        win_days.append((exit - entry).days)
                    except:
                        pass
            avg_win_days = np.mean(win_days) if win_days else 0
        
        if losses:
            loss_days = []
            for t in losses:
                if 'entry_date' in t and 'exit_date' in t:
                    try:
                        entry = datetime.strptime(t['entry_date'], '%Y-%m-%d')
                        exit = datetime.strptime(t['exit_date'], '%Y-%m-%d')
                        loss_days.append((exit - entry).days)
                    except:
                        pass
            avg_loss_days = np.mean(loss_days) if loss_days else 0
        
        # 处置效应比率
        if avg_win_days > 0:
            disposition_ratio = avg_loss_days / avg_win_days
        else:
            disposition_ratio = 0
        
        # 行为健康评分
        behavior_score = self._calc_behavior_score(
            win_rate, profit_loss_ratio, disposition_ratio
        )
        
        # 生成警告信息
        warnings = self._generate_warnings(
            win_rate, profit_loss_ratio, disposition_ratio, expectancy
        )
        
        return {
            'total_trades': total_trades,
            'win_count': win_count,
            'loss_count': loss_count,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_loss_ratio': profit_loss_ratio,
            'expectancy': expectancy,
            'avg_win_days': avg_win_days,
            'avg_loss_days': avg_loss_days,
            'disposition_ratio': disposition_ratio,
            'behavior_score': behavior_score,
            'warnings': warnings,
            'update_time': datetime.now().isoformat()
        }
    
    def _calc_behavior_score(self, win_rate: float, profit_loss_ratio: float, 
                             disposition_ratio: float) -> float:
        """
        计算行为健康评分（0-100）
        
        权重：
        - 胜率：40%
        - 盈亏比：30%
        - 处置效应：20%
        - 连续亏损效应：10%（暂不实现）
        """
        score = 0
        
        # 胜率评分（40分）
        if win_rate >= 0.6:
            score += 40
        elif win_rate >= 0.5:
            score += 35
        elif win_rate >= 0.4:
            score += 25
        elif win_rate >= 0.3:
            score += 15
        else:
            score += 5
        
        # 盈亏比评分（30分）
        if profit_loss_ratio >= 3.0:
            score += 30
        elif profit_loss_ratio >= 2.0:
            score += 25
        elif profit_loss_ratio >= 1.5:
            score += 20
        elif profit_loss_ratio >= 1.0:
            score += 10
        else:
            score += 0
        
        # 处置效应评分（20分）
        if disposition_ratio <= 1.0:
            score += 20
        elif disposition_ratio <= 1.5:
            score += 15
        elif disposition_ratio <= 2.0:
            score += 10
        else:
            score += 0
        
        # 连续亏损效应评分（10分）- 简化处理
        score += 10  # 暂时给满分
        
        return min(100, score)
    
    def _generate_warnings(self, win_rate: float, profit_loss_ratio: float,
                          disposition_ratio: float, expectancy: float) -> List[str]:
        """生成警告信息"""
        warnings = []
        
        # 胜率警告
        if win_rate < self.thresholds['win_rate_bad']:
            warnings.append(f"⚠️ 胜率过低: {win_rate:.1%} (阈值: {self.thresholds['win_rate_bad']:.1%})")
        elif win_rate < self.thresholds['win_rate_good']:
            warnings.append(f"⚠️ 胜率偏低: {win_rate:.1%} (建议: >{self.thresholds['win_rate_good']:.1%})")
        
        # 盈亏比警告
        if profit_loss_ratio < self.thresholds['profit_loss_ratio_bad']:
            warnings.append(f"⚠️ 盈亏比过低: {profit_loss_ratio:.2f} (阈值: {self.thresholds['profit_loss_ratio_bad']:.2f})")
        elif profit_loss_ratio < self.thresholds['profit_loss_ratio_good']:
            warnings.append(f"⚠️ 盈亏比偏低: {profit_loss_ratio:.2f} (建议: >{self.thresholds['profit_loss_ratio_good']:.2f})")
        
        # 处置效应警告
        if disposition_ratio > self.thresholds['disposition_effect']:
            warnings.append(f"⚠️ 严重处置效应: {disposition_ratio:.2f} (阈值: {self.thresholds['disposition_effect']:.2f})")
            warnings.append("  💡 典型表现：赚了就跑，亏了死扛")
        elif disposition_ratio > 1.5:
            warnings.append(f"⚠️ 处置效应明显: {disposition_ratio:.2f}")
        
        # 期望值警告
        if expectancy < 0:
            warnings.append(f"⚠️ 交易期望值为负: {expectancy:.2f} (长期会亏损)")
        
        return warnings
    
    def analyze_consecutive_losses(self, trades: List[Dict]) -> Dict:
        """
        分析连续亏损效应
        
        Args:
            trades: 交易记录列表
        
        Returns:
            {
                'max_consecutive_losses': int,      # 最大连续亏损次数
                'win_after_3_losses': float,       # 连亏3次后的胜率
                'avg_return_after_loss': float,    # 亏损后的平均收益
                'psychological_breakdown': bool,    # 是否出现心理崩溃
            }
        """
        if not trades:
            return {}
        
        # 按时间排序
        sorted_trades = sorted(trades, key=lambda t: t.get('exit_date', ''))
        
        # 计算连续亏损
        consecutive_losses = 0
        max_consecutive_losses = 0
        after_3_losses_returns = []
        
        for i, trade in enumerate(sorted_trades):
            ret = trade.get('return', 0)
            
            if ret < 0:
                consecutive_losses += 1
                max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
            else:
                # 亏损后盈利
                if consecutive_losses >= 3:
                    after_3_losses_returns.append(ret)
                consecutive_losses = 0
        
        # 连亏3次后的胜率
        win_after_3_losses = 0
        if after_3_losses_returns:
            win_after_3_losses = sum(1 for r in after_3_losses_returns if r > 0) / len(after_3_losses_returns)
        
        # 心理崩溃判断：连亏3次后胜率大幅下降
        psychological_breakdown = win_after_3_losses < 0.3 and len(after_3_losses_returns) >= 3
        
        return {
            'max_consecutive_losses': max_consecutive_losses,
            'win_after_3_losses': win_after_3_losses,
            'after_3_losses_count': len(after_3_losses_returns),
            'psychological_breakdown': psychological_breakdown,
        }
    
    def analyze(self, trades: List[Trade]) -> BehaviorProfile:
        """
        分析交易记录（返回BehaviorProfile对象）
        
        这是为回测引擎V3提供的兼容接口
        
        Args:
            trades: 交易记录列表（Trade对象）
        
        Returns:
            BehaviorProfile: 行为画像
        """
        # 转换Trade对象为字典
        trade_dicts = []
        for t in trades:
            trade_dicts.append({
                'symbol': t.symbol,
                'entry_date': t.entry_date,
                'exit_date': t.exit_date,
                'entry_price': t.entry_price,
                'exit_price': t.exit_price,
                'return': t.pnl_pct,
                'profit': t.pnl_amount,
            })
        
        # 调用原始分析方法
        result = self.analyze_trades(trade_dicts)
        
        # 计算处置效应严重程度
        disposition_ratio = result['disposition_ratio']
        if disposition_ratio > 2.0:
            severity = "severe"
        elif disposition_ratio > 1.5:
            severity = "moderate"
        elif disposition_ratio > 1.0:
            severity = "mild"
        else:
            severity = "none"
        
        # 构造hold_day_bias字典
        hold_day_bias = {
            'severity': severity,
            'ratio': disposition_ratio,
            'avg_win_days': result['avg_win_days'],
            'avg_loss_days': result['avg_loss_days']
        }
        
        # 返回BehaviorProfile对象
        return BehaviorProfile(
            overall_score=result['behavior_score'],
            win_rate=result['win_rate'],
            profit_loss_ratio=result['profit_loss_ratio'],
            disposition_ratio=result['disposition_ratio'],
            avg_win_days=result['avg_win_days'],
            avg_loss_days=result['avg_loss_days'],
            expectancy=result['expectancy'],
            warnings=result['warnings'],
            hold_day_bias=hold_day_bias
        )
    
    def generate_report(self, trades: List[Dict]) -> str:
        """生成交易行为分析报告"""
        logger.info("生成交易行为分析报告")
        
        # 分析交易记录
        result = self.analyze_trades(trades)
        
        # 分析连续亏损
        consecutive_result = self.analyze_consecutive_losses(trades)
        
        # 生成报告
        lines = []
        lines.append("=" * 60)
        lines.append("📊 交易行为分析报告")
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 60)
        
        # 基本统计
        lines.append(f"\n📈 交易统计:")
        lines.append(f"  总交易次数: {result['total_trades']}")
        lines.append(f"  盈利次数: {result['win_count']}")
        lines.append(f"  亏损次数: {result['loss_count']}")
        lines.append(f"  胜率: {result['win_rate']:.1%}")
        
        # 盈亏分析
        lines.append(f"\n💰 盈亏分析:")
        lines.append(f"  平均盈利: {result['avg_win']:.2f}")
        lines.append(f"  平均亏损: {result['avg_loss']:.2f}")
        lines.append(f"  盈亏比: {result['profit_loss_ratio']:.2f}")
        lines.append(f"  交易期望值: {result['expectancy']:.2f}")
        
        # 持仓时间
        lines.append(f"\n⏱️  持仓时间:")
        lines.append(f"  盈利持仓天数: {result['avg_win_days']:.1f}天")
        lines.append(f"  亏损持仓天数: {result['avg_loss_days']:.1f}天")
        lines.append(f"  处置效应比率: {result['disposition_ratio']:.2f}")
        
        # 行为健康评分
        score = result['behavior_score']
        score_emoji = "🟢" if score >= 70 else "🟡" if score >= 50 else "🟠" if score >= 30 else "🔴"
        lines.append(f"\n🎯 行为健康评分:")
        lines.append(f"  {score_emoji} {score:.1f}分")
        
        if score >= 80:
            lines.append("  评级: 优秀 - 交易纪律良好")
        elif score >= 60:
            lines.append("  评级: 良好 - 交易行为基本健康")
        elif score >= 40:
            lines.append("  评级: 一般 - 需要改进交易习惯")
        else:
            lines.append("  评级: 较差 - 存在严重行为偏差")
        
        # 连续亏损分析
        if consecutive_result:
            lines.append(f"\n📉 连续亏损分析:")
            lines.append(f"  最大连续亏损: {consecutive_result['max_consecutive_losses']}次")
            if consecutive_result['after_3_losses_count'] > 0:
                lines.append(f"  连亏3次后胜率: {consecutive_result['win_after_3_losses']:.1%}")
                if consecutive_result['psychological_breakdown']:
                    lines.append("  ⚠️  检测到心理崩溃迹象")
        
        # 警告信息
        if result['warnings']:
            lines.append(f"\n⚠️  行为警告:")
            for warning in result['warnings']:
                lines.append(f"  {warning}")
        
        # 改进建议
        lines.append(f"\n💡 改进建议:")
        suggestions = self._generate_suggestions(result, consecutive_result)
        for suggestion in suggestions:
            lines.append(f"  {suggestion}")
        
        lines.append("\n" + "=" * 60)
        
        return "\n".join(lines)
    
    def _generate_suggestions(self, result: Dict, consecutive_result: Dict) -> List[str]:
        """生成改进建议"""
        suggestions = []
        
        if result['win_rate'] < 0.4:
            suggestions.append("提高选股标准，减少低质量交易")
        
        if result['profit_loss_ratio'] < 1.5:
            suggestions.append("优化止盈策略，让盈利充分奔跑")
        
        if result['disposition_ratio'] > 1.5:
            suggestions.append("克服处置效应：设定明确的止损规则")
            suggestions.append("持有盈利股更长时间，及时止损亏损股")
        
        if result['expectancy'] < 0:
            suggestions.append("⚠️ 当前策略长期会亏损，建议暂停交易并反思")
        
        if consecutive_result.get('psychological_breakdown'):
            suggestions.append("连亏后暂停交易，避免情绪化操作")
        
        if not suggestions:
            suggestions.append("✅ 交易行为健康，继续保持纪律")
        
        return suggestions


def main():
    """测试交易行为分析器"""
    print("🌻 向阳投资大脑 — 交易行为分析器测试")
    print("=" * 60)
    
    # 构造测试数据
    test_trades = [
        {'symbol': 'AAPL', 'entry_date': '2024-01-01', 'exit_date': '2024-01-05', 
         'entry_price': 150, 'exit_price': 160, 'return': 0.067, 'profit': 1000},
        {'symbol': 'GOOGL', 'entry_date': '2024-01-10', 'exit_date': '2024-01-15', 
         'entry_price': 140, 'exit_price': 135, 'return': -0.036, 'profit': -500},
        {'symbol': 'MSFT', 'entry_date': '2024-01-20', 'exit_date': '2024-01-25', 
         'entry_price': 380, 'exit_price': 400, 'return': 0.053, 'profit': 2000},
        {'symbol': 'TSLA', 'entry_date': '2024-02-01', 'exit_date': '2024-02-10', 
         'entry_price': 200, 'exit_price': 180, 'return': -0.10, 'profit': -2000},
        {'symbol': 'NVDA', 'entry_date': '2024-02-15', 'exit_date': '2024-02-20', 
         'entry_price': 450, 'exit_price': 480, 'return': 0.067, 'profit': 3000},
    ]
    
    # 创建分析器
    analyzer = BehaviorAnalyzer()
    
    # 生成报告
    report = analyzer.generate_report(test_trades)
    print(report)
    
    print("\n✅ 交易行为分析器测试完成")

if __name__ == "__main__":
    main()
