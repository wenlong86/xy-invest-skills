#!/usr/bin/env python3
#持仓引擎：组合回测引擎（由小树创建）
#用途：多标的组合仓位管理、净值计算、订单撮合，支持max_positions上限控制
#依赖模块：modules/strategy/portfolio_cost_models.py
#为什么不能删：组合回测的核心引擎，小树重构backtest_runner.py的依赖根基
#注意事项：重构前通知小树，确认backtest_runner.py的依赖关系已更新
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

@dataclass
class Position:
    symbol: str
    shares: float
    avg_cost: float
    entry_date: str
    latest_price: float = 0.0
    
    def market_value(self, current_price: float = None) -> float:
        p = current_price if current_price is not None else self.latest_price
        return self.shares * p
    
    def unrealized_pnl(self, current_price: float = None) -> float:
        p = current_price if current_price is not None else self.latest_price
        return self.shares * (p - self.avg_cost)


@dataclass
class Order:
    date: str
    symbol: str
    direction: str
    shares: float
    price: float
    status: str
    reason: str = ""


class PortfolioAccount:
    def __init__(self, initial_capital: float = 1_000_000, enable_t1: bool = True):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions: Dict[str, Position] = {}
        self.enable_t1 = enable_t1
    
    def total_equity(self, current_prices: Dict[str, float] = None) -> float:
        equity = self.cash
        prices = current_prices or {}
        for sym, pos in self.positions.items():
            equity += pos.market_value(prices.get(sym, pos.latest_price))
        return equity
    
    def position_count(self) -> int:
        return len(self.positions)
    
    def has_position(self, symbol: str) -> bool:
        return symbol in self.positions and self.positions[symbol].shares > 0
    
    def can_sell_on_date(self, symbol: str, sell_date: str) -> bool:
        if not self.enable_t1:
            return True
        if symbol not in self.positions:
            return False
        return self.positions[symbol].entry_date < sell_date
    
    def buy(self, symbol: str, shares: float, price: float, trade_date: str):
        amount = shares * price
        # [小马 fix-B1] 资金不足时返回False而非抛异常，让调用方生成rejected订单
        if self.cash < amount:
            return False
        self.cash -= amount
        
        if symbol in self.positions:
            old_pos = self.positions[symbol]
            total_shares = old_pos.shares + shares
            total_cost = old_pos.shares * old_pos.avg_cost + amount
            self.positions[symbol] = Position(
                symbol=symbol,
                shares=total_shares,
                avg_cost=total_cost / total_shares,
                entry_date=trade_date
            )
        else:
            self.positions[symbol] = Position(
                symbol=symbol,
                shares=shares,
                avg_cost=price,
                entry_date=trade_date
            )
    
    def sell(self, symbol: str, shares: float, price: float):
        # [小马 fix-B1] 用rejected订单代替assert抛异常，调用方负责生成记录
        if symbol not in self.positions:
            return False
        pos = self.positions[symbol]
        if pos.shares < shares:
            return False

        self.cash += shares * price
        remaining = pos.shares - shares
        
        if remaining <= 0:
            del self.positions[symbol]
        else:
            pos.shares = remaining


class PortfolioBacktestEngine:
    def __init__(self, config: Dict):
        self.config = config
        self.max_positions = config.get("max_positions", 5)
        self.account = PortfolioAccount(
            initial_capital=config.get("initial_capital", 1_000_000),
            enable_t1=config.get("enable_t1", True)
        )
        self.filled_orders: List[Order] = []
        self.rejected_orders: List[Order] = []
        self.equity_curve: Dict[str, float] = {}
        self.position_curve: Dict[str, List[str]] = {}
    
    def run(self, date_to_symbol_to_klines: Dict, signal_func) -> Dict:
        sorted_dates = sorted(date_to_symbol_to_klines.keys())
        
        for date in sorted_dates:
            day_klines = date_to_symbol_to_klines[date]
            
            current_prices = {sym: day_klines[sym].get("close", 0) for sym in day_klines}
            current_positions = list(self.account.positions.keys())
            
            raw_signals = signal_func(date, current_prices, current_positions)
            
            sell_signals = [(s, sc) for (d, s, sc) in raw_signals if d == "SELL" and s in current_positions]
            buy_signals = [(s, sc) for (d, s, sc) in raw_signals if d == "BUY" and s not in current_positions]
            
            for symbol, _ in sell_signals:
                close_price = current_prices.get(symbol, 0)
                if close_price <= 0:
                    self.rejected_orders.append(Order(date, symbol, "SELL", 0, 0, "REJECTED", "无收盘价"))
                    continue
                if not self.account.can_sell_on_date(symbol, date):
                    self.rejected_orders.append(Order(date, symbol, "SELL", 0, 0, "REJECTED", "T+1锁仓不可卖"))
                    continue
                
                pos = self.account.positions[symbol]
                sell_shares = pos.shares
                self.account.sell(symbol, sell_shares, close_price)
                self.filled_orders.append(Order(date, symbol, "SELL", sell_shares, close_price, "FILLED", ""))
            
            buy_signals_sorted = sorted(buy_signals, key=lambda x: -x[1])
            
            current_equity = self.account.total_equity(current_prices)
            per_position_alloc = current_equity / self.max_positions
            
            for symbol, _ in buy_signals_sorted:
                close_price = current_prices.get(symbol, 0)
                if close_price <= 0:
                    self.rejected_orders.append(Order(date, symbol, "BUY", 0, 0, "REJECTED", "无收盘价"))
                    continue
                
                current_pos_count = self.account.position_count()
                if current_pos_count >= self.max_positions:
                    self.rejected_orders.append(Order(date, symbol, "BUY", 0, 0, "REJECTED", "max_positions 已达上限"))
                    continue
                
                alloc_amount = min(per_position_alloc, self.account.cash)
                if alloc_amount < close_price:
                    self.rejected_orders.append(Order(date, symbol, "BUY", 0, 0, "REJECTED", "资金不足买1手"))
                    continue
                
                # [小马 fix-B2] 用math.floor替代int()：资金碎片留在账户不参与下次分配
                buy_shares = math.floor(alloc_amount / close_price)
                if buy_shares >= 1:
                    self.account.buy(symbol, buy_shares, close_price, date)
                    self.filled_orders.append(Order(date, symbol, "BUY", buy_shares, close_price, "FILLED", ""))
            
            eod_prices = {sym: day_klines[sym].get("close", 0) for sym in day_klines}
            self.equity_curve[date] = self.account.total_equity(eod_prices)
            self.position_curve[date] = list(self.account.positions.keys())
        
        return {
            "filled_orders": [o.__dict__ for o in self.filled_orders],
            "rejected_orders": [o.__dict__ for o in self.rejected_orders],
            "equity_curve": self.equity_curve,
            "position_curve": self.position_curve,
            "final_equity": self.account.total_equity()
        }


def detect_market(symbol: str) -> str:
    if symbol.isdigit() and len(symbol) == 6:
        return "CN"
    elif symbol.upper().endswith(".HK"):
        return "HK"
    else:
        return "US"


@dataclass
class MarketSinglePool:
    name: str
    target_ratio: float
    max_positions: int
    initial_cash: float = 0
    cash: float = 0
    positions: Dict[str, Position] = field(default_factory=dict)
    
    def total_equity(self, current_prices: Dict[str, float] = None):
        equity = self.cash
        prices = current_prices or {}
        for sym, pos in self.positions.items():
            equity += pos.market_value(prices.get(sym, pos.latest_price))
        return equity
    
    def position_count(self):
        return len(self.positions)
    
    def has_position(self, symbol):
        return symbol in self.positions and self.positions[symbol].shares > 0


class MultiMarketPortfolioAccount:
    DEFAULT_MARKET_CONFIG = {
        "CN": {"ratio": 0.50, "max_positions": 3},
        "HK": {"ratio": 0.30, "max_positions": 2},
        "US": {"ratio": 0.20, "max_positions": 2},
    }
    
    def __init__(self, total_initial_capital: float = 1_000_000, enable_t1: bool = True, market_config: Dict = None):
        self.total_initial_capital = total_initial_capital
        self.enable_t1 = enable_t1
        cfg = market_config or self.DEFAULT_MARKET_CONFIG
        self.market_pools: Dict[str, MarketSinglePool] = {}
        for mkt, mcfg in cfg.items():
            self.market_pools[mkt] = MarketSinglePool(
                name=mkt,
                target_ratio=mcfg["ratio"],
                max_positions=mcfg["max_positions"],
                cash=total_initial_capital * mcfg["ratio"]
            )
    
    def pool(self, symbol_or_market: str) -> MarketSinglePool:
        if symbol_or_market in self.market_pools:
            return self.market_pools[symbol_or_market]
        return self.market_pools[detect_market(symbol_or_market)]
    
    def total_equity(self, current_prices: Dict[str, float] = None) -> float:
        return sum(p.total_equity(current_prices) for p in self.market_pools.values())
    
    def can_sell_on_date(self, symbol: str, trade_date: str) -> bool:
        if not self.enable_t1:
            return True
        pool = self.pool(symbol)
        if symbol not in pool.positions:
            return False
        return pool.positions[symbol].entry_date < trade_date
    
    def buy(self, symbol: str, shares: float, price: float, trade_date: str):
        pool = self.pool(symbol)
        amount = shares * price
        # [小马 fix-B1] 多市场版：资金不足返回False而非assert抛异常
        if pool.cash < amount:
            return False
        pool.cash -= amount
        if symbol in pool.positions:
            old_pos = pool.positions[symbol]
            total_shares = old_pos.shares + shares
            total_cost = old_pos.shares * old_pos.avg_cost + amount
            pool.positions[symbol] = Position(symbol, total_shares, total_cost/total_shares, trade_date)
        else:
            pool.positions[symbol] = Position(symbol, shares, price, trade_date)
    
    def sell(self, symbol: str, shares: float, price: float):
        pool = self.pool(symbol)
        # [小马 fix-B1] 多市场版：用rejected订单代替assert抛异常
        if symbol not in pool.positions:
            return False
        pos = pool.positions[symbol]
        if pos.shares < shares:
            return False
        pool.cash += shares * price
        remaining = pos.shares - shares
        if remaining <= 0:
            del pool.positions[symbol]
        else:
            pos.shares = remaining


class MultiMarketPortfolioBacktestEngine:
    def __init__(self, config: Dict = None):
        self.config = config or {}
        total_cap = self.config.get("initial_capital", 1_000_000)
        market_cfg = self.config.get("market_config")
        self.account = MultiMarketPortfolioAccount(total_cap, self.config.get("enable_t1", True), market_cfg)
        self.filled_orders: List[Order] = []
        self.rejected_orders: List[Order] = []
        self.equity_curve: Dict[str, float] = {}
        self.position_curve: Dict[str, List[str]] = {}
        self.pool_equity_curves: Dict[str, Dict[str, float]] = {"CN": {}, "HK": {}, "US": {}}
    
    def run(self, date_to_symbol_to_klines: Dict, signal_func) -> Dict:
        sorted_dates = sorted(date_to_symbol_to_klines.keys())
        for date in sorted_dates:
            day_klines = date_to_symbol_to_klines[date]
            current_prices = {sym: day_klines[sym].get("close", 0) for sym in day_klines}
            current_positions = []
            for pool in self.account.market_pools.values():
                current_positions.extend(list(pool.positions.keys()))
            raw_signals = signal_func(date, current_prices, current_positions)
            
            sell_signals = [(s, sc) for (d, s, sc) in raw_signals if d == "SELL" and any(
                self.account.pool(m).has_position(s) for m in self.account.market_pools)]
            buy_signals = [(s, sc) for (d, s, sc) in raw_signals if d == "BUY" and not any(
                self.account.pool(m).has_position(s) for m in self.account.market_pools)]
            
            for symbol, _ in sell_signals:
                close_price = current_prices.get(symbol, 0)
                pool = self.account.pool(symbol)
                if close_price <= 0:
                    self.rejected_orders.append(Order(date, symbol, "SELL", 0, 0, "REJECTED", "无收盘价"))
                    continue
                if not self.account.can_sell_on_date(symbol, date):
                    self.rejected_orders.append(Order(date, symbol, "SELL", 0, 0, "REJECTED", "T+1锁仓不可卖"))
                    continue
                pos = pool.positions[symbol]
                sell_shares = pos.shares
                self.account.sell(symbol, sell_shares, close_price)
                self.filled_orders.append(Order(date, symbol, "SELL", sell_shares, close_price, "FILLED", ""))
            
            buy_signals_sorted = sorted(buy_signals, key=lambda x: -x[1])
            for symbol, _ in buy_signals_sorted:
                close_price = current_prices.get(symbol, 0)
                pool = self.account.pool(symbol)
                if close_price <= 0:
                    self.rejected_orders.append(Order(date, symbol, "BUY", 0, 0, "REJECTED", "无收盘价"))
                    continue
                if pool.position_count() >= pool.max_positions:
                    self.rejected_orders.append(Order(date, symbol, "BUY", 0, 0, "REJECTED", f"{pool.name} 市场已达{pool.max_positions}只上限"))
                    continue
                per_position_alloc = pool.total_equity(current_prices) / pool.max_positions if pool.max_positions > 0 else 0
                alloc_amount = min(per_position_alloc, pool.cash)
                if alloc_amount < close_price:
                    self.rejected_orders.append(Order(date, symbol, "BUY", 0, 0, "REJECTED", f"{pool.name} 市场资金不足 cash={pool.cash:.0f}"))
                    continue
                # [小马 fix-B2] 用math.floor替代int()：资金碎片留在账户不参与下次分配
                buy_shares = math.floor(alloc_amount / close_price)
                if buy_shares >= 1:
                    self.account.buy(symbol, buy_shares, close_price, date)
                    self.filled_orders.append(Order(date, symbol, "BUY", buy_shares, close_price, "FILLED", ""))
            
            eod_prices = {sym: day_klines[sym].get("close", 0) for sym in day_klines}
            self.equity_curve[date] = self.account.total_equity(eod_prices)
            all_positions = []
            for pool_name, pool_obj in self.account.market_pools.items():
                all_positions.extend(list(pool_obj.positions.keys()))
                self.pool_equity_curves[pool_name][date] = pool_obj.total_equity(eod_prices)
            self.position_curve[date] = list(all_positions)
        
        pool_final_eqs = {n: p.total_equity() for n, p in self.account.market_pools.items()}
        return {
            "filled_orders": [o.__dict__ for o in self.filled_orders],
            "rejected_orders": [o.__dict__ for o in self.rejected_orders],
            "equity_curve": self.equity_curve,
            "position_curve": self.position_curve,
            "pool_equity_curves": self.pool_equity_curves,
            "final_equity": self.account.total_equity(),
            "pool_final_equity": pool_final_eqs,
        }
