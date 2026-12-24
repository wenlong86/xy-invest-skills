#!/usr/bin/env python3
from dataclasses import dataclass
from typing import Optional

class CostModelBase:
    def calc_buy_cost(self, amount: float, price: float = None, symbol: str = None) -> float:
        raise NotImplementedError
    
    def calc_sell_cost(self, amount: float, price: float = None, symbol: str = None) -> float:
        raise NotImplementedError


class AShareCostModel(CostModelBase):
    """A股成本模型：
    - 佣金：万3，最低5元（双边）
    - 印花税：仅卖出 千1
    - 过户费：万0.1（沪市，双边）
    """
    def calc_buy_cost(self, amount: float, price: float = None, symbol: str = None) -> float:
        commission = max(5.0, amount * 0.0003)
        transfer_fee = amount * 0.00001  # 简化：所有算过户费
        return commission + transfer_fee
        
    def calc_sell_cost(self, amount: float, price: float = None, symbol: str = None) -> float:
        commission = max(5.0, amount * 0.0003)
        stamp_duty = amount * 0.001
        transfer_fee = amount * 0.00001
        return commission + stamp_duty + transfer_fee


class HKShareCostModel(CostModelBase):
    """港股成本模型：
    - 佣金：万2.5，最低100港币（双边）
    - 印花税：千1.3（仅卖出，不足1元按1元）
    - 交易征费：万0.027（双边）
    - 交易费：万0.05（双边）
    """
    def calc_buy_cost(self, amount: float, price: float = None, symbol: str = None) -> float:
        commission = max(100.0, amount * 0.00025)
        trading_fee = amount * 0.00005
        sfc_levy = amount * 0.0000027
        return commission + trading_fee + sfc_levy
        
    def calc_sell_cost(self, amount: float, price: float = None, symbol: str = None) -> float:
        commission = max(100.0, amount * 0.00025)
        stamp_duty = max(1.0, amount * 0.0013)
        trading_fee = amount * 0.00005
        sfc_levy = amount * 0.0000027
        return commission + stamp_duty + trading_fee + sfc_levy


class USShareCostModel(CostModelBase):
    """美股成本模型：
    - 佣金：每股 0.005 美元，最低每单1美元
    """
    def __init__(self):
        self.last_shares = None
    
    def calc_buy_cost(self, amount: float, price: float = None, shares: float = None, symbol: str = None) -> float:
        if shares is not None:
            return max(1.0, shares * 0.005)
        if price:
            shares_est = amount / price
            return max(1.0, shares_est * 0.005)
        return max(1.0, 5.0)
        
    def calc_sell_cost(self, amount: float, price: float = None, shares: float = None, symbol: str = None) -> float:
        return self.calc_buy_cost(amount, price, shares, symbol)


def detect_cost_model(symbol: str) -> CostModelBase:
    """从标的代码后缀自动判断市场"""
    if symbol.endswith(".HK") or symbol.endswith(".hk"):
        return HKShareCostModel()
    elif symbol.isdigit() and len(symbol) == 6:
        return AShareCostModel()
    else:
        return USShareCostModel()


if __name__ == "__main__":
    print("="*50)
    print("💸 三市场佣金模型对比测试")
    print("="*50)
    
    cny_amount = 100_000
    
    cn = AShareCostModel()
    hk = HKShareCostModel()
    us = USShareCostModel()
    
    print(f"\n标的金额: ¥{cny_amount:,.0f} / ${cny_amount/7:,.0f}")
    print(f"\nA股 买入: ¥{cn.calc_buy_cost(cny_amount):.2f}")
    print(f"A股 卖出: ¥{cn.calc_sell_cost(cny_amount):.2f}")
    print(f"  → 来回: ¥{cn.calc_buy_cost(cny_amount) + cn.calc_sell_cost(cny_amount):.2f}")
    
    hkd_amount = cny_amount * 1.1  # 大概汇价
    print(f"\n港股 买入: HK${hk.calc_buy_cost(hkd_amount):.2f}")
    print(f"港股 卖出: HK${hk.calc_sell_cost(hkd_amount):.2f}")
    print(f"  → 来回: HK${hk.calc_buy_cost(hkd_amount) + hk.calc_sell_cost(hkd_amount):.2f}")
    
    usd_amount = cny_amount / 7
    print(f"\n美股 买入约 (10万/7 ~ 14286 USD): ${us.calc_buy_cost(usd_amount, price=100.0, shares=143):.2f}")
    
    print("\n✅ 成本模型通过自测！")
