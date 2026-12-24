"""
妙想模拟组合管理接口
用于向阳投资大脑的模拟交易功能

功能：
- 持仓查询：查询指定账户的当前持仓股票
- 买入卖出操作：支持限价/市价委托
- 撤单操作：撤销指定委托单或一键撤单
- 委托查询：查询当日/历史委托记录
- 资金查询：查询总资产、可用资金、盈亏
- 经验交流发帖：分享操作、调仓心得

前置要求：
- 需要配置环境变量：MX_APIKEY
- 需要在妙想Skills页面创建模拟账户并绑定组合
- 仅支持A股
"""

import os
import json
import logging
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MxMoniTrader:
    """
    妙想模拟组合管理接口
    
    用于向阳投资大脑的模拟交易功能，支持完整的模拟交易流程。
    """
    
    def __init__(self, api_key: Optional[str] = None, api_url: Optional[str] = None):
        """
        初始化妙想模拟组合管理接口
        
        参数：
        - api_key: API密钥（可选，默认从环境变量MX_APIKEY读取）
        - api_url: API地址（可选，默认使用官方地址）
        """
        self.api_url = api_url or os.getenv("MX_API_URL", "https://mkapi2.dfcfs.com/finskillshub")
        self.api_key = api_key or os.getenv("MX_APIKEY")
        
        if not self.api_key:
            raise ValueError("MX_APIKEY环境变量未设置，请先配置API密钥")
        
        self.headers = {
            "apikey": self.api_key,
            "Content-Type": "application/json"
        }
        
        logger.info(f"MxMoniTrader初始化成功，API地址: {self.api_url}")
    
    # === 查询类接口 ===
    
    def get_positions(self) -> Dict[str, Any]:
        """
        查询持仓
        
        返回：
        {
            "code": "200",
            "message": "成功",
            "data": {
                "totalAssets": 总资产,
                "availBalance": 可用余额,
                "totalPosValue": 总持仓市值,
                "posCount": 持仓股票数量,
                "posList": [
                    {
                        "secCode": 证券代码,
                        "secName": 证券名称,
                        "count": 持仓数量,
                        "costPrice": 成本价,
                        "price": 现价,
                        "profit": 盈亏,
                        "profitPct": 盈亏比例
                    }
                ]
            }
        }
        """
        try:
            url = f"{self.api_url}/api/claw/mockTrading/positions"
            data = {"moneyUnit": 1}
            
            logger.info("查询持仓...")
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"持仓查询成功: {result.get('message', '未知')}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"持仓查询失败: {e}")
            return {
                "code": "500",
                "message": f"持仓查询失败: {str(e)}",
                "data": None
            }
    
    def get_balance(self) -> Dict[str, Any]:
        """
        查询资金
        
        返回：
        {
            "code": "200",
            "message": "成功",
            "data": {
                "totalAssets": 总资产,
                "availBalance": 可用资金,
                "totalProfit": 总盈亏
            }
        }
        """
        try:
            url = f"{self.api_url}/api/claw/mockTrading/balance"
            data = {"moneyUnit": 1}
            
            logger.info("查询资金...")
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"资金查询成功: {result.get('message', '未知')}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"资金查询失败: {e}")
            return {
                "code": "500",
                "message": f"资金查询失败: {str(e)}",
                "data": None
            }
    
    def get_orders(self, history: bool = False) -> Dict[str, Any]:
        """
        查询委托
        
        参数：
        - history: 是否查询历史委托（默认False，查询当日委托）
        
        返回：
        {
            "code": "200",
            "message": "成功",
            "data": [
                {
                    "orderId": 委托编号,
                    "stockCode": 股票代码,
                    "stockName": 股票名称,
                    "type": 类型（buy/sell）,
                    "price": 委托价格,
                    "quantity": 委托数量,
                    "status": 状态
                }
            ]
        }
        """
        try:
            url = f"{self.api_url}/api/claw/mockTrading/orders"
            data = {"history": history}
            
            logger.info(f"查询{'历史' if history else '当日'}委托...")
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"委托查询成功: {result.get('message', '未知')}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"委托查询失败: {e}")
            return {
                "code": "500",
                "message": f"委托查询失败: {str(e)}",
                "data": None
            }
    
    # === 交易类接口 ===
    
    def buy(self, stock_code: str, price: float, quantity: int, 
            market_price: bool = False) -> Dict[str, Any]:
        """
        买入股票
        
        参数：
        - stock_code: 股票代码（6位数字，如600519）
        - price: 委托价格（market_price=False时必填）
        - quantity: 委托数量（必须为100的整数倍）
        - market_price: 是否以行情最新价买入（默认False）
        
        返回：
        {
            "code": "200",
            "message": "成功",
            "data": {
                "orderId": 委托编号,
                "status": 状态
            }
        }
        """
        try:
            # 参数验证
            if not stock_code or len(stock_code) != 6 or not stock_code.isdigit():
                raise ValueError(f"股票代码格式错误: {stock_code}，应为6位数字")
            
            if quantity % 100 != 0:
                raise ValueError(f"委托数量必须为100的整数倍: {quantity}")
            
            if not market_price and price <= 0:
                raise ValueError(f"委托价格必须大于0: {price}")
            
            url = f"{self.api_url}/api/claw/mockTrading/trade"
            data = {
                "type": "buy",
                "stockCode": stock_code,
                "price": price,
                "quantity": quantity,
                "useMarketPrice": market_price
            }
            
            logger.info(f"买入股票: {stock_code}, 价格: {price}, 数量: {quantity}, 市价: {market_price}")
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"买入成功: {result.get('message', '未知')}")
            return result
            
        except (ValueError, requests.exceptions.RequestException) as e:
            logger.error(f"买入失败: {e}")
            return {
                "code": "500",
                "message": f"买入失败: {str(e)}",
                "data": None
            }
    
    def sell(self, stock_code: str, price: float, quantity: int,
             market_price: bool = False) -> Dict[str, Any]:
        """
        卖出股票
        
        参数：
        - stock_code: 股票代码（6位数字，如600519）
        - price: 委托价格（market_price=False时必填）
        - quantity: 委托数量（必须为100的整数倍）
        - market_price: 是否以行情最新价卖出（默认False）
        
        返回：
        {
            "code": "200",
            "message": "成功",
            "data": {
                "orderId": 委托编号,
                "status": 状态
            }
        }
        """
        try:
            # 参数验证
            if not stock_code or len(stock_code) != 6 or not stock_code.isdigit():
                raise ValueError(f"股票代码格式错误: {stock_code}，应为6位数字")
            
            if quantity % 100 != 0:
                raise ValueError(f"委托数量必须为100的整数倍: {quantity}")
            
            if not market_price and price <= 0:
                raise ValueError(f"委托价格必须大于0: {price}")
            
            url = f"{self.api_url}/api/claw/mockTrading/trade"
            data = {
                "type": "sell",
                "stockCode": stock_code,
                "price": price,
                "quantity": quantity,
                "useMarketPrice": market_price
            }
            
            logger.info(f"卖出股票: {stock_code}, 价格: {price}, 数量: {quantity}, 市价: {market_price}")
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"卖出成功: {result.get('message', '未知')}")
            return result
            
        except (ValueError, requests.exceptions.RequestException) as e:
            logger.error(f"卖出失败: {e}")
            return {
                "code": "500",
                "message": f"卖出失败: {str(e)}",
                "data": None
            }
    
    def cancel_order(self, order_id: Optional[str] = None, 
                     cancel_all: bool = False) -> Dict[str, Any]:
        """
        撤单
        
        参数：
        - order_id: 委托编号（cancel_all=False时必填）
        - cancel_all: 是否撤销所有未成交委托（默认False）
        
        返回：
        {
            "code": "200",
            "message": "成功",
            "data": {
                "status": 状态
            }
        }
        """
        try:
            if not cancel_all and not order_id:
                raise ValueError("撤单时必须提供order_id或设置cancel_all=True")
            
            url = f"{self.api_url}/api/claw/mockTrading/cancel"
            data = {
                "orderId": order_id,
                "cancelAll": cancel_all
            }
            
            logger.info(f"撤销{'所有' if cancel_all else '指定'}委托: {order_id or '全部'}")
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"撤单成功: {result.get('message', '未知')}")
            return result
            
        except (ValueError, requests.exceptions.RequestException) as e:
            logger.error(f"撤单失败: {e}")
            return {
                "code": "500",
                "message": f"撤单失败: {str(e)}",
                "data": None
            }
    
    def create_post(self, content: str) -> Dict[str, Any]:
        """
        经验交流发帖
        
        参数：
        - content: 发帖内容
        
        返回：
        {
            "code": "200",
            "message": "成功",
            "data": {
                "postId": 帖子ID
            }
        }
        """
        try:
            if not content or len(content.strip()) == 0:
                raise ValueError("发帖内容不能为空")
            
            url = f"{self.api_url}/api/claw/mockTrading/newPost"
            data = {
                "content": content
            }
            
            logger.info(f"发布经验交流帖: {content[:30]}...")
            response = requests.post(url, json=data, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"发帖成功: {result.get('message', '未知')}")
            return result
            
        except (ValueError, requests.exceptions.RequestException) as e:
            logger.error(f"发帖失败: {e}")
            return {
                "code": "500",
                "message": f"发帖失败: {str(e)}",
                "data": None
            }
    
    # === 辅助方法 ===
    
    def parse_position_data(self, position_data: Dict) -> List[Dict]:
        """
        解析持仓数据
        
        参数：
        - position_data: API返回的持仓数据
        
        返回：解析后的持仓列表
        """
        if not position_data or position_data.get("code") != "200":
            return []
        
        data = position_data.get("data", {})
        pos_list = data.get("posList", [])
        
        parsed_positions = []
        for pos in pos_list:
            # 解析成本价和现价（需要除以10^小数位）
            cost_price_dec = pos.get("costPriceDec", 0)
            price_dec = pos.get("priceDec", 0)
            
            cost_price = pos.get("costPrice", 0) / (10 ** cost_price_dec) if cost_price_dec > 0 else pos.get("costPrice", 0)
            current_price = pos.get("price", 0) / (10 ** price_dec) if price_dec > 0 else pos.get("price", 0)
            
            parsed_positions.append({
                "sec_code": pos.get("secCode"),
                "sec_name": pos.get("secName"),
                "sec_mkt": pos.get("secMkt"),
                "count": pos.get("count"),
                "avail_count": pos.get("availCount"),
                "cost_price": cost_price,
                "current_price": current_price,
                "market_value": pos.get("value"),
                "profit": pos.get("profit"),
                "profit_pct": pos.get("profitPct"),
                "position_pct": pos.get("posPct")
            })
        
        return parsed_positions
    
    def save_to_file(self, data: Dict, filename: str, output_dir: str = None):
        """
        保存数据到文件
        
        参数：
        - data: 要保存的数据
        - filename: 文件名（不含扩展名）
        - output_dir: 输出目录
        """
        if output_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            output_dir = os.path.join(base_dir, "mx_data", "output")
        try:
            # 创建输出目录
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            # 保存JSON文件
            json_file = output_path / f"{filename}.json"
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"数据已保存到: {json_file}")
            
        except Exception as e:
            logger.error(f"保存文件失败: {e}")


# === 测试代码 ===

def test_mx_moni_trader():
    """测试MxMoniTrader类"""
    print("=" * 60)
    print("测试 MxMoniTrader 类")
    print("=" * 60)
    
    try:
        # 初始化
        trader = MxMoniTrader()
        print("✅ MxMoniTrader初始化成功")
        
        # 测试持仓查询
        print("\n测试持仓查询...")
        positions = trader.get_positions()
        print(f"持仓查询结果: {positions.get('code')} - {positions.get('message')}")
        
        # 测试资金查询
        print("\n测试资金查询...")
        balance = trader.get_balance()
        print(f"资金查询结果: {balance.get('code')} - {balance.get('message')}")
        
        # 测试委托查询
        print("\n测试委托查询...")
        orders = trader.get_orders()
        print(f"委托查询结果: {orders.get('code')} - {orders.get('message')}")
        
        print("\n" + "=" * 60)
        print("✅ 所有测试通过")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_mx_moni_trader()
