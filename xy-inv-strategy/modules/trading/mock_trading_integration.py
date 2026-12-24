"""
mx-moni模拟交易集成模块

功能：
- 集成mx-moni模拟交易到向阳投资大脑
- 提供策略验证的模拟交易功能
- 提供报告生成的交易数据
- 提供L3技术择时的自动执行功能

使用场景：
1. 策略验证：使用模拟盘验证策略有效性
2. 报告生成：生成模拟交易报告
3. 择时执行：自动执行择时信号
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import logging
import sqlite3
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

# 导入mx-moni交易接口
from modules.trading.mx_moni_trader import MxMoniTrader

# 获取日志记录器
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MockTradingIntegration:
    """
    mx-moni模拟交易集成类
    
    用于向阳投资大脑与mx-moni模拟交易系统的集成
    """
    
    def __init__(self):
        """初始化模拟交易集成"""
        self.db_path = Path(__file__).parent.parent.parent / "data" / "investment_brain.db"
        self.trader = None
        
        # 初始化交易接口
        try:
            self.trader = MxMoniTrader()
            logger.info("mx-moni模拟交易接口初始化成功")
        except Exception as e:
            logger.warning(f"mx-moni模拟交易接口初始化失败: {e}")
            logger.warning("模拟交易功能将不可用")
    
    # === 策略验证集成 ===
    
    def validate_strategy_with_mock_trading(
        self, 
        strategy_name: str,
        signals: List[Dict],
        initial_capital: float = 1000000
    ) -> Dict[str, Any]:
        """
        使用模拟交易验证策略
        
        参数：
        - strategy_name: 策略名称
        - signals: 策略信号列表
        - initial_capital: 初始资金
        
        返回：
        - 验证结果
        """
        logger.info(f"使用模拟交易验证策略: {strategy_name}")
        
        if not self.trader:
            logger.error("模拟交易接口未初始化")
            return {
                "status": "error",
                "message": "模拟交易接口未初始化"
            }
        
        try:
            # 查询当前资金
            balance = self.trader.get_balance()
            if balance.get("code") != "200":
                return {
                    "status": "error",
                    "message": f"查询资金失败: {balance.get('message')}"
                }
            
            current_capital = balance["data"]["totalAssets"]
            logger.info(f"当前资金: {current_capital}")
            
            # 执行策略信号
            executed_signals = []
            for signal in signals:
                stock_code = signal.get("stock_code")
                signal_type = signal.get("type")  # buy/sell
                price = signal.get("price", 0)
                quantity = signal.get("quantity", 100)
                
                # 执行交易
                if signal_type == "buy":
                    result = self.trader.buy(stock_code, price, quantity, market_price=(price == 0))
                elif signal_type == "sell":
                    result = self.trader.sell(stock_code, price, quantity, market_price=(price == 0))
                else:
                    continue
                
                executed_signals.append({
                    "stock_code": stock_code,
                    "type": signal_type,
                    "price": price,
                    "quantity": quantity,
                    "result": result
                })
            
            # 查询最终持仓
            positions = self.trader.get_positions()
            
            # 计算收益
            final_capital = balance["data"]["totalAssets"]
            profit = final_capital - current_capital
            profit_pct = (profit / current_capital) * 100 if current_capital > 0 else 0
            
            return {
                "status": "success",
                "strategy_name": strategy_name,
                "initial_capital": current_capital,
                "final_capital": final_capital,
                "profit": profit,
                "profit_pct": profit_pct,
                "executed_signals": executed_signals,
                "positions": positions.get("data", {})
            }
            
        except Exception as e:
            logger.error(f"策略验证失败: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    # === 报告生成集成 ===
    
    def generate_trading_report(self, report_type: str = "daily") -> Dict[str, Any]:
        """
        生成模拟交易报告
        
        参数：
        - report_type: 报告类型（daily/weekly/monthly）
        
        返回：
        - 报告数据
        """
        logger.info(f"生成模拟交易报告: {report_type}")
        
        if not self.trader:
            logger.error("模拟交易接口未初始化")
            return {
                "status": "error",
                "message": "模拟交易接口未初始化"
            }
        
        try:
            # 查询持仓
            positions = self.trader.get_positions()
            
            # 查询资金
            balance = self.trader.get_balance()
            
            # 查询委托
            orders = self.trader.get_orders(history=(report_type != "daily"))
            
            # 同步到数据库
            self._sync_to_database(positions, balance, orders)
            
            # 生成报告
            report = {
                "report_type": report_type,
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "balance": balance.get("data", {}),
                "positions": positions.get("data", {}),
                "orders": orders.get("data", [])
            }
            
            return report
            
        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    # === 择时执行集成 ===
    
    def execute_timing_signal(
        self,
        stock_code: str,
        signal_type: str,
        price: float = 0,
        quantity: int = 100
    ) -> Dict[str, Any]:
        """
        执行择时信号
        
        参数：
        - stock_code: 股票代码
        - signal_type: 信号类型（buy/sell）
        - price: 委托价格（0表示市价）
        - quantity: 委托数量
        
        返回：
        - 执行结果
        """
        logger.info(f"执行择时信号: {stock_code} {signal_type}")
        
        if not self.trader:
            logger.error("模拟交易接口未初始化")
            return {
                "status": "error",
                "message": "模拟交易接口未初始化"
            }
        
        try:
            # 执行交易
            if signal_type == "buy":
                result = self.trader.buy(stock_code, price, quantity, market_price=(price == 0))
            elif signal_type == "sell":
                result = self.trader.sell(stock_code, price, quantity, market_price=(price == 0))
            else:
                return {
                    "status": "error",
                    "message": f"未知的信号类型: {signal_type}"
                }
            
            # 记录到数据库
            self._record_trade_to_db(result, stock_code, signal_type, price, quantity)
            
            return {
                "status": "success",
                "result": result
            }
            
        except Exception as e:
            logger.error(f"执行择时信号失败: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    # === 数据库操作 ===
    
    def _sync_to_database(self, positions: Dict, balance: Dict, orders: Dict):
        """
        同步数据到数据库
        
        参数：
        - positions: 持仓数据
        - balance: 资金数据
        - orders: 委托数据
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 同步资金数据
            if balance.get("code") == "200":
                data = balance.get("data", {})
                cursor.execute("""
                    INSERT OR REPLACE INTO mock_balance 
                    (id, total_assets, avail_balance, total_profit, updated_at)
                    VALUES (1, ?, ?, ?, ?)
                """, (
                    data.get("totalAssets", 0),
                    data.get("availBalance", 0),
                    data.get("totalProfit", 0),
                    datetime.now()
                ))
            
            # 同步持仓数据
            if positions.get("code") == "200":
                data = positions.get("data", {})
                pos_list = data.get("posList", [])
                
                # 清空现有持仓
                cursor.execute("DELETE FROM mock_positions")
                
                # 插入新持仓
                for pos in pos_list:
                    cursor.execute("""
                        INSERT INTO mock_positions 
                        (sec_code, sec_name, sec_mkt, count, avail_count, 
                         cost_price, current_price, market_value, profit, 
                         profit_pct, position_pct, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        pos.get("secCode"),
                        pos.get("secName"),
                        pos.get("secMkt"),
                        pos.get("count"),
                        pos.get("availCount"),
                        pos.get("costPrice"),
                        pos.get("price"),
                        pos.get("value"),
                        pos.get("profit"),
                        pos.get("profitPct"),
                        pos.get("posPct"),
                        datetime.now()
                    ))
            
            # 同步委托数据
            if orders.get("code") == "200":
                order_list = orders.get("data", [])
                
                for order in order_list:
                    cursor.execute("""
                        INSERT OR REPLACE INTO mock_orders 
                        (order_id, stock_code, stock_name, type, price, 
                         quantity, filled_quantity, status, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        order.get("orderId"),
                        order.get("stockCode"),
                        order.get("stockName"),
                        order.get("type"),
                        order.get("price"),
                        order.get("quantity"),
                        order.get("filledQuantity", 0),
                        order.get("status"),
                        datetime.now()
                    ))
            
            conn.commit()
            conn.close()
            
            logger.info("数据同步成功")
            
        except Exception as e:
            logger.error(f"数据同步失败: {e}")
    
    def _record_trade_to_db(self, result: Dict, stock_code: str, 
                           signal_type: str, price: float, quantity: int):
        """
        记录交易到数据库
        
        参数：
        - result: 交易结果
        - stock_code: 股票代码
        - signal_type: 信号类型
        - price: 委托价格
        - quantity: 委托数量
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if result.get("code") == "200":
                data = result.get("data", {})
                cursor.execute("""
                    INSERT INTO mock_orders 
                    (order_id, stock_code, stock_name, type, price, 
                     quantity, filled_quantity, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    data.get("orderId"),
                    stock_code,
                    "",  # 股票名称需要查询
                    signal_type,
                    price,
                    quantity,
                    0,  # 成交数量
                    data.get("status", "submitted"),
                    datetime.now(),
                    datetime.now()
                ))
                
                conn.commit()
            
            conn.close()
            
        except Exception as e:
            logger.error(f"记录交易失败: {e}")


# === 使用示例 ===

def example_usage():
    """使用示例"""
    print("=" * 60)
    print("mx-moni模拟交易集成示例")
    print("=" * 60)
    
    # 初始化集成模块
    integration = MockTradingIntegration()
    
    # 示例1：策略验证
    print("\n示例1：策略验证")
    signals = [
        {"stock_code": "600519", "type": "buy", "price": 1780, "quantity": 100},
        {"stock_code": "000001", "type": "buy", "price": 15.5, "quantity": 100}
    ]
    result = integration.validate_strategy_with_mock_trading("test_strategy", signals)
    print(f"验证结果: {result}")
    
    # 示例2：生成报告
    print("\n示例2：生成报告")
    report = integration.generate_trading_report("daily")
    print(f"报告: {report}")
    
    # 示例3：执行择时信号
    print("\n示例3：执行择时信号")
    result = integration.execute_timing_signal("600519", "buy", price=1780, quantity=100)
    print(f"执行结果: {result}")


if __name__ == "__main__":
    example_usage()
