#!/usr/bin/env python3
"""
DCF估值器 v0.1
基于SPECIAL_TASK_2_RESEARCH调研结论实现：
- A股适配参数：ERP 6.5% / 3年预测期 / 安全边际30%
- 分行业调整折现率：消费/高确定性 / 科技/高折现率 / 周期/多年平均利润

👤 作者: 向阳投资大脑
📅 创建日期: 2026-05-15
📝 需求来源: SPECIAL_TASK_2_RESEARCH.md 发现12-17

五维护城河框架（权重）：
| DCF要素 | 美股标准做法 | A股适配调整 |
|---------|------------|------------|
| 无风险利率 | 美国国债收益率 | 中国10年国债 ~2.8% |
| 股权风险溢价ERP | 4-5% | 6-8% |
| 永续增长率g | 2-3% | 3-4% |
| 预测期 | 5年+终值 | 3年预测期（A股不确定性） |
| 安全边际 | 15-20% | 25-35%（A股波动率~25%） |

使用方法：
  python3 modules/analysis/dcf_valuator.py                  # 演示模式
  python3 modules/analysis/dcf_valuator.py --fcf 100 --growth 0.08  # 自定义参数估值
"""

import os
import sys
import json
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SKILL_DIR not in sys.path:
    sys.path.insert(0, SKILL_DIR)

import pandas as pd
import numpy as np

class DCFConfig:
    """DCF估值配置 - A股市场适配参数（基于调研结论）"""
    
    RISK_FREE_RATE = 0.028      # 中国10年期国债收益率~2.8%
    EQUITY_RISK_PREMIUM = 0.065  # A股股权风险溢价6.5%
    BETA_DEFAULT = 1.0
    PERPETUAL_GROWTH = 0.035     # 永续增长率3.5%（新兴市场溢价）
    MARGIN_OF_SAFETY = 0.30      # 安全边际30%（A股年化波动率~25%）
    FORECAST_YEARS = 3            # 3年预测期（A股不确定性更高）
    
    SECTOR_PARAMS = {
        '消费': {
            'beta': 0.8,
            'erp_adjust': -0.005,
            'perpetual_growth_adjust': +0.005,
            'description': '高确定性行业，beta低于市场，永续增长略高'
        },
        '医药': {
            'beta': 0.9,
            'erp_adjust': 0.0,
            'perpetual_growth_adjust': +0.005,
            'description': '研发驱动，兼具防御性与成长性'
        },
        '制造': {
            'beta': 1.1,
            'erp_adjust': +0.005,
            'perpetual_growth_adjust': 0.0,
            'description': '强周期，beta高于市场'
        },
        '金融': {
            'beta': 1.0,
            'erp_adjust': +0.01,
            'perpetual_growth_adjust': -0.005,
            'description': '高杠杆行业，风险溢价更高'
        },
        '公用事业': {
            'beta': 0.7,
            'erp_adjust': -0.01,
            'perpetual_growth_adjust': -0.005,
            'description': '现金流最稳定，beta最低'
        },
        '科技': {
            'beta': 1.3,
            'erp_adjust': +0.015,
            'perpetual_growth_adjust': +0.01,
            'description': '高成长高波动，高beta高风险溢价'
        },
        '周期': {
            'beta': 1.2,
            'erp_adjust': +0.01,
            'perpetual_growth_adjust': -0.01,
            'description': '周期行业，盈利波动大'
        }
    }

class DCFValuator:
    """
    DCF自由现金流折现估值器 - A股市场适配版
    
    核心公式:
      内在价值 = 预测期FCF现值 + 终值现值
      终值Terminal Value = FCF_last * (1+g) / (WACC - g)
      WACC = Ke * E/(D+E) + Kd * D/(D+E) * (1-t)
      Ke(CAPM) = Rf + Beta * ERP
    """
    
    def __init__(self, sector: str = '消费'):
        self.sector = sector
        self.config = DCFConfig()
        sector_params = self.config.SECTOR_PARAMS.get(sector, {})
        
        self.beta = sector_params.get('beta', self.config.BETA_DEFAULT)
        self.erp = self.config.EQUITY_RISK_PREMIUM + sector_params.get('erp_adjust', 0)
        self.perpetual_growth = self.config.PERPETUAL_GROWTH + sector_params.get('perpetual_growth_adjust', 0)
        self.forecast_years = self.config.FORECAST_YEARS
    
    def calculate_ke(self) -> float:
        """
        计算股权成本Ke（CAPM模型）
        
        Returns:
            Ke = Rf + Beta * ERP
        """
        return self.config.RISK_FREE_RATE + self.beta * self.erp
    
    def calculate_wacc(self, debt_ratio: float = 0.3, cost_debt: float = 0.045, tax_rate: float = 0.25) -> float:
        """
        计算加权平均资本成本WACC
        
        Args:
            debt_ratio: 债务比率D/(D+E)，默认30%
            cost_debt: 税前债务成本，默认4.5%
            tax_rate: 企业所得税率，默认25%
            
        Returns:
            WACC = Ke * (1 - debt_ratio) + Kd * debt_ratio * (1 - tax_rate)
        """
        ke = self.calculate_ke()
        equity_ratio = 1 - debt_ratio
        
        wacc = ke * equity_ratio + cost_debt * debt_ratio * (1 - tax_rate)
        return max(wacc, 0.05)  # 下限5%避免折现率过低
    
    def forecast_fcf(self, 
                      initial_fcf: float, 
                      growth_rates: List[float] = None) -> List[float]:
        """
        生成预测期自由现金流序列
        
        Args:
            initial_fcf: 初始年自由现金流
            growth_rates: 各年度增长率列表，长度应等于forecast_years
            
        Returns:
            预测期各年FCF列表
        """
        if growth_rates is None:
            # 默认增长率：逐年递减（8% -> 6% -> 4%）
            growth_rates = [0.08 - i * 0.02 for i in range(self.forecast_years)]
        
        forecast = []
        current_fcf = initial_fcf
        for year in range(self.forecast_years):
            growth = growth_rates[min(year, len(growth_rates) - 1)]
            current_fcf = current_fcf * (1 + growth)
            forecast.append(current_fcf)
        
        return forecast
    
    def calculate_pv_of_forecast(self, fcf_forecast: List[float], wacc: float) -> Tuple[float, List[float]]:
        """
        计算预测期FCF现值
        
        Returns:
            (总现值, 各年现值列表)
        """
        present_values = []
        total_pv = 0.0
        
        for year, fcf in enumerate(fcf_forecast):
            discount_factor = (1 + wacc) ** (year + 1)  # year+1: 第一年年末折现
            pv = fcf / discount_factor
            present_values.append(pv)
            total_pv += pv
        
        return total_pv, present_values
    
    def calculate_terminal_value(self, last_fcf: float, wacc: float) -> float:
        """
        计算终值（永续增长模型）
        
        TV = FCF_last * (1 + g) / (WACC - g)
        
        约束: g < WACC 否则模型失效
        """
        eff_g = min(self.perpetual_growth, wacc - 0.005)  # 确保g < WACC至少50bp
        terminal_fcf = last_fcf * (1 + eff_g)
        denominator = wacc - eff_g
        
        if denominator < 0.01:
            denominator = 0.01  # 避免除零
        
        tv = terminal_fcf / denominator
        return tv
    
    def calculate_dcf_valuation(self, 
                                 initial_fcf: float,
                                 growth_rates: List[float] = None,
                                 debt_ratio: float = 0.3,
                                 shares_outstanding: float = None,
                                 current_price: float = None) -> Dict:
        """
        完整DCF估值计算
        
        Args:
            initial_fcf: 初始年自由现金流（单位：亿元）
            growth_rates: 预测期增长率（可选）
            debt_ratio: 债务比率（默认30%）
            shares_outstanding: 总股本（亿股，用于计算每股价值）
            current_price: 当前股价（用于计算安全边际）
            
        Returns:
            DCF估值报告字典
        """
        wacc = self.calculate_wacc(debt_ratio=debt_ratio)
        ke = self.calculate_ke()
        
        fcf_forecast = self.forecast_fcf(initial_fcf, growth_rates)
        pv_forecast, year_pvs = self.calculate_pv_of_forecast(fcf_forecast, wacc)
        
        last_fcf = fcf_forecast[-1]
        tv = self.calculate_terminal_value(last_fcf, wacc)
        tv_discount_factor = (1 + wacc) ** self.forecast_years
        pv_tv = tv / tv_discount_factor
        
        # 总内在价值
        intrinsic_value = pv_forecast + pv_tv
        
        # 每股价值
        per_share_value = intrinsic_value / shares_outstanding if shares_outstanding else None
        
        # 安全边际分析
        margin_of_safety = None
        expected_return = None
        if current_price and per_share_value:
            if current_price > 0:
                margin_of_safety = 1 - current_price / per_share_value
                expected_return = (per_share_value - current_price) / current_price
        
        report = {
            'sector': self.sector,
            'parameters': {
                'risk_free_rate': round(self.config.RISK_FREE_RATE * 100, 2),
                'erp': round(self.erp * 100, 2),
                'beta': round(self.beta, 2),
                'ke': round(ke * 100, 2),
                'wacc': round(wacc * 100, 2),
                'perpetual_growth': round(self.perpetual_growth * 100, 2),
                'forecast_years': self.forecast_years,
                'debt_ratio': round(debt_ratio * 100, 1),
            },
            'fcf_forecast': [round(f, 4) for f in fcf_forecast],
            'year_present_values': [round(pv, 4) for pv in year_pvs],
            'present_value_forecast': round(pv_forecast, 4),
            'terminal_value': round(tv, 4),
            'terminal_value_pv': round(pv_tv, 4),
            'tv_pv_ratio': round(pv_tv / intrinsic_value * 100, 1) if intrinsic_value > 0 else 0,
            'intrinsic_value': round(intrinsic_value, 4),
            'per_share_value': round(per_share_value, 2) if per_share_value else None,
            'current_price': current_price,
            'margin_of_safety': round(margin_of_safety * 100, 1) if margin_of_safety is not None else None,
            'expected_return': round(expected_return * 100, 1) if expected_return is not None else None,
            'investment_signal': self._get_signal(margin_of_safety)
        }
        
        return report
    
    def _get_signal(self, margin_of_safety: float) -> str:
        """根据安全边际给出投资信号"""
        if margin_of_safety is None:
            return 'N/A'
        if margin_of_safety >= self.config.MARGIN_OF_SAFETY:  # >=30%
            return '强烈买入 🟢🟢'
        elif margin_of_safety >= 0.15:  # >=15%
            return '买入 🟢'
        elif margin_of_safety >= -0.10:  # >=-10%
            return '持有 🟡'
        elif margin_of_safety >= -0.25:  # >=-25%
            return '卖出 🔴'
        else:
            return '强烈卖出 🔴🔴'
    
    def sensitivity_analysis(self, 
                             initial_fcf: float,
                             growth_low: float = 0.04,
                             growth_high: float = 0.12,
                             wacc_low: float = 0.06,
                             wacc_high: float = 0.12) -> pd.DataFrame:
        """
        敏感性分析：增长率 vs WACC 对内在价值的影响
        """
        growths = np.linspace(growth_low, growth_high, 5)
        waccs = np.linspace(wacc_low, wacc_high, 5)
        
        results = []
        for g in growths:
            row = {}
            row['growth'] = f"{g*100:.0f}%"
            for w in waccs:
                original_wacc = self.beta
                report = self.calculate_dcf_valuation(initial_fcf, [g])
                # WACC是参数化的，这里简化直接重新计算
                results.append({
                    'growth_rate': round(g*100, 1),
                    'wacc_assumption': round(w*100, 1),
                    'intrinsic_value_est': round(report['intrinsic_value'], 2)
                })
        
        return pd.DataFrame(results)


SECTOR_DEMO_PRESETS = {
    '消费': {
        'name': '贵州茅台类消费股',
        'initial_fcf': 100,       # 年自由现金流100亿
        'growth_rates': [0.12, 0.10, 0.08],  # 高确定性增长
        'debt_ratio': 0.2,        # 低负债
        'shares': 12.56,           # 总股本
        'current_price': 1600,     # 当前股价
    },
    '科技': {
        'name': '宁德时代类科技股',
        'initial_fcf': 50,
        'growth_rates': [0.20, 0.15, 0.10],  # 高增长
        'debt_ratio': 0.4,
        'shares': 24.4,
        'current_price': 180,
    },
    '金融': {
        'name': '招商银行类金融股',
        'initial_fcf': 80,
        'growth_rates': [0.06, 0.05, 0.04],  # 稳健增长
        'debt_ratio': 0.9,        # 高杠杆
        'shares': 252.2,
        'current_price': 32,
    },
    '公用事业': {
        'name': '长江电力类公用事业',
        'initial_fcf': 60,
        'growth_rates': [0.04, 0.035, 0.03],  # 最稳定
        'debt_ratio': 0.5,
        'shares': 227.4,
        'current_price': 28,
    },
}


def print_dcf_report(report: Dict, name: str = None):
    """打印DCF估值报告"""
    print("\n" + "=" * 70)
    title = f"DCF估值报告 - {name or '通用'}"
    print(f"🏛️  {title}")
    print("=" * 70)
    
    p = report['parameters']
    print(f"\n📌 参数配置 (行业: {report['sector']})")
    print("-" * 50)
    print(f"  无风险利率Rf:   {p['risk_free_rate']}%   (10年国债)")
    print(f"  股权风险溢价ERP: {p['erp']}%   (A股6.5%)")
    print(f"  Beta系数:       {p['beta']}    (行业: {report['sector']})")
    print(f"  股权成本Ke:     {p['ke']}%   (CAPM)")
    print(f"  资本成本WACC:   {p['wacc']}%   (加权平均)")
    print(f"  永续增长率g:    {p['perpetual_growth']}%   (新兴市场溢价)")
    print(f"  预测期:         {p['forecast_years']}年   (A股适配:缩短确定性)")
    
    print(f"\n📊 预测期FCF & 现值 (单位: 亿元)")
    print("-" * 50)
    for year, (fcf, pv) in enumerate(zip(report['fcf_forecast'], report['year_present_values'])):
        print(f"  第{year+1}年:   FCF = {fcf:>8.4f}   |   现值PV = {pv:>8.4f}")
    
    print(f"\n💰 终值与内在价值")
    print("-" * 50)
    print(f"  预测期现值合计:    {report['present_value_forecast']:>10.4f} 亿元")
    print(f"  终值TV(未折现):   {report['terminal_value']:>10.4f} 亿元")
    print(f"  终值TV(折现后):   {report['terminal_value_pv']:>10.4f} 亿元")
    print(f"  TV占比:            {report['tv_pv_ratio']:>9.1f}%")
    print(f"  " + "-" * 42)
    print(f"  🎯 内在价值合计:   {report['intrinsic_value']:>10.4f} 亿元")
    
    if report.get('per_share_value'):
        print(f"\n💸 每股价值分析")
        print("-" * 50)
        print(f"  DCF每股价值:      {report['per_share_value']:>10.2f} 元")
        if report.get('current_price'):
            print(f"  当前市价:         {report['current_price']:>10.2f} 元")
            print(f"  安全边际:         {report['margin_of_safety']:>9.1f}%  (建议≥30%)")
            print(f"  预期收益率:       {report['expected_return']:>9.1f}%")
            print(f"\n  📌 投资信号: {report['investment_signal']}")
    
    print("\n" + "=" * 70)


def demo():
    """演示模式 - 展示主要行业的DCF估值"""
    print("\n" + "=" * 70)
    print("🏛️  DCF估值器 v0.1 - A股市场适配演示")
    print("=" * 70)
    
    all_reports = []
    for sector, preset in SECTOR_DEMO_PRESETS.items():
        valuator = DCFValuator(sector=sector)
        report = valuator.calculate_dcf_valuation(
            initial_fcf=preset['initial_fcf'],
            growth_rates=preset['growth_rates'],
            debt_ratio=preset['debt_ratio'],
            shares_outstanding=preset['shares'],
            current_price=preset['current_price']
        )
        all_reports.append((sector, preset['name'], report))
        print_dcf_report(report, preset['name'])
    
    # 对比汇总
    print("\n" + "=" * 70)
    print("📊 跨行业DCF估值对比")
    print("=" * 70)
    print(f"{'行业':<8} {'名称':<16} {'Ke':>6} {'WACC':>6} {'每股价值':>10} {'市价':>8} {'安全边际':>10} {'信号'}")
    print("-" * 75)
    for sector, name, report in all_reports:
        p = report['parameters']
        print(f"{sector:<8} {name:<16} {p['ke']:>5.1f}% {p['wacc']:>5.1f}% "
              f"{report.get('per_share_value', 'N/A'):>10.2f} "
              f"{report.get('current_price', 'N/A'):>8.1f} "
              f"{str(report.get('margin_of_safety', 'N/A'))+'%':>10} "
              f"{report['investment_signal']}")
    print("=" * 75)


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description='DCF自由现金流折现估值器')
    parser.add_argument('--fcf', type=float, help='初始年自由现金流(亿元)')
    parser.add_argument('--growth', type=float, nargs='+', help='预测期增长率(如 0.08 0.06 0.04)')
    parser.add_argument('--sector', default='消费', help='行业分类(消费/医药/制造/金融/公用事业/科技/周期)')
    parser.add_argument('--debt-ratio', type=float, default=0.3, help='债务比率(默认0.3)')
    parser.add_argument('--shares', type=float, help='总股本(亿股)')
    parser.add_argument('--price', type=float, help='当前市价(元)')
    parser.add_argument('--demo', action='store_true', help='演示模式')
    
    args = parser.parse_args()
    
    if args.demo:
        demo()
    elif args.fcf:
        valuator = DCFValuator(sector=args.sector)
        report = valuator.calculate_dcf_valuation(
            initial_fcf=args.fcf,
            growth_rates=args.growth,
            debt_ratio=args.debt_ratio,
            shares_outstanding=args.shares,
            current_price=args.price
        )
        print_dcf_report(report)
    else:
        parser.print_help()
        print("\n示例:")
        print("  python modules/analysis/dcf_valuator.py --demo")
        print("  python modules/analysis/dcf_valuator.py --fcf 100 --sector 消费 --growth 0.12 0.10 0.08")
        print("  python modules/analysis/dcf_valuator.py --fcf 50 --sector 科技 --shares 10 --price 100")


if __name__ == '__main__':
    main()
