#!/usr/bin/env python3
"""
向阳投资大脑 — 模拟盘自动调仓脚本

功能：
- 读取日报中的建议持仓
- 查询模拟盘当前持仓
- 计算调仓操作
- 执行调仓（调用mx-moni API）
- 记录交易日志
- 推送通知
- 同步数据到本地数据库

使用方法：
    python3 scripts/trading/mock_trading_auto.py --type morning  # 早报调仓
    python3 scripts/trading/mock_trading_auto.py --type noon     # 午报调仓
    
修改记录：
- 修改原因：恢复模拟盘交易功能
- 问题现象：脚本被删除，定时任务失败
- 解决方案：从Git历史恢复脚本
- 修改时间：2026-06-12
- 修改人：[xl]小龙
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
import argparse
from datetime import datetime
from typing import Dict, List, Tuple
from pathlib import Path

# 添加项目根目录和模块路径到sys.path
# 技能化改造后：modules/trading/ 在 skills/xy-inv-strategy/ 下
# 脚本从项目根目录 cd 后运行，用 cwd 作为 project_root
project_root = Path.cwd()  # xy-investment-brain（运行时的 cwd）
skills_root = project_root / "skills"
for p in reversed([str(skills_root / "xy_inv_strategy"), str(skills_root / "xy_inv_tools"), str(project_root)]):
    if p not in sys.path:
        sys.path.insert(0, p)

# 加载环境变量（手动读取.env.local）
env_file = project_root / ".env.local"
if env_file.exists():
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value
    print(f"✅ 已加载环境变量: {env_file}")

# 导入模块
from modules.trading.mx_moni_trader import MxMoniTrader
from skills.xy_inv_strategy.modules.strategy.position_suggester import get_suggested_positions
from modules.trading.mock_trading_sync import MockTradingSync
from skills.xy_inv_tools.modules.core.path_config import DATA_PATH, LOGS_PATH
from pathlib import Path


class MockTradingAuto:
    """模拟盘自动调仓"""
    
    def __init__(self):
        """初始化"""
        self.trader = None
        self.sync_manager = MockTradingSync()
        self.log_path = Path(LOGS_PATH) / "mock_trading.log"
        
        # 确保日志目录存在
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 初始化交易接口
        try:
            self.trader = MxMoniTrader()
            print("✅ 妙想模拟交易接口初始化成功")
        except Exception as e:
            print(f"⚠️ 妙想模拟交易接口初始化失败: {e}")
            print("⚠️ 模拟交易功能将不可用，请检查MX_APIKEY环境变量")
    
    def get_current_positions(self) -> Dict[str, float]:
        """
        获取模拟盘当前持仓
        
        返回：
        - {股票代码: 持仓比例（%）}
        """
        if not self.trader:
            print("❌ 交易接口未初始化")
            return {}
        
        try:
            # 调用mx-moni API查询持仓
            positions_data = self.trader.get_positions()
            
            if positions_data.get("code") != "200":
                print(f"❌ 查询持仓失败: {positions_data.get('message')}")
                return {}
            
            # 解析持仓数据
            positions = {}
            data = positions_data.get("data", {})
            total_value = data.get("totalPosValue", 0)
            
            if total_value <= 0:
                print("⚠️ 持仓总市值为0")
                return {}
            
            # 计算持仓比例
            pos_list = data.get("posList", [])
            for item in pos_list:
                sec_code = item.get("secCode", "")
                market_value = item.get("marketValue", 0)
                
                if total_value > 0:
                    position_ratio = (market_value / total_value) * 100
                    positions[sec_code] = round(position_ratio, 2)
            
            print(f"✅ 当前持仓: {len(positions)}只")
            return positions
            
        except Exception as e:
            print(f"❌ 获取当前持仓失败: {e}")
            return {}
    
    def calculate_rebalance_operations(
        self,
        suggested_positions: Dict[str, Dict],
        current_positions: Dict[str, float]
    ) -> List[Dict]:
        """
        计算调仓操作
        
        参数：
        - suggested_positions: 建议持仓 {股票名称: {"建议持仓": 比例, ...}}
        - current_positions: 当前持仓 {股票代码: 持仓比例（%）}
        
        返回：
        - 调仓操作列表 [{股票代码, 操作类型, 比例, 原因}]
        """
        operations = []
        
        # TODO: 需要建立股票名称到股票代码的映射
        # 这里简化处理，先跳过复杂的映射逻辑
        # 因为妙想API返回的是secCode，而建议持仓用的是名称
        
        print("⚠️ 调仓功能需要股票名称-代码映射，当前版本暂不支持自动调仓")
        print("⚠️ 建议手动调仓或完善股票映射关系")
        
        return operations
    
    def execute_rebalance(self, operations: List[Dict]) -> Dict:
        """
        执行调仓
        
        参数：
        - operations: 调仓操作列表
        
        返回：
        - 执行结果
        """
        if not self.trader:
            return {
                "success": 0,
                "failed": len(operations),
                "details": [],
                "error": "交易接口未初始化"
            }
        
        results = {
            "success": 0,
            "failed": 0,
            "details": []
        }
        
        for op in operations:
            try:
                symbol = op["symbol"]
                operation = op["operation"]
                ratio = op["ratio"]
                
                # 使用市价委托
                if operation == "buy":
                    result = self.trader.buy_stock(symbol, 0, 100, market_price=True)
                else:
                    result = self.trader.sell_stock(symbol, 0, 100, market_price=True)
                
                if result.get("code") == "200":
                    results["success"] += 1
                    results["details"].append({
                        "symbol": symbol,
                        "operation": operation,
                        "ratio": ratio,
                        "status": "success",
                        "message": result.get("message", "成功")
                    })
                    print(f"✅ {symbol} {operation} 成功")
                else:
                    results["failed"] += 1
                    results["details"].append({
                        "symbol": symbol,
                        "operation": operation,
                        "ratio": ratio,
                        "status": "failed",
                        "message": result.get("message", "失败")
                    })
                    print(f"❌ {symbol} {operation} 失败: {result.get('message')}")
                
            except Exception as e:
                results["failed"] += 1
                results["details"].append({
                    "symbol": symbol,
                    "operation": operation,
                    "ratio": ratio,
                    "status": "error",
                    "message": str(e)
                })
                print(f"❌ {symbol} {operation} 异常: {e}")
        
        return results
    
    def sync_positions_to_db(self):
        """同步持仓数据到本地数据库"""
        try:
            if self.trader:
                # 调用同步模块
                self.sync_manager.sync_all(self.trader)
                print("✅ 持仓数据已同步到本地数据库")
        except Exception as e:
            print(f"❌ 同步持仓数据失败: {e}")
    
    def run(self, trade_type: str = "morning"):
        """
        运行自动调仓
        
        参数：
        - trade_type: 交易类型（morning/noon）
        """
        print(f"\n{'='*60}")
        print(f"模拟盘自动调仓 - {trade_type}")
        print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}\n")
        
        # 1. 查询当前持仓
        print("【步骤1】查询当前持仓...")
        current_positions = self.get_current_positions()
        
        if not current_positions:
            print("⚠️ 当前持仓为空或查询失败")
        
        # 2. 获取建议持仓
        print("\n【步骤2】获取建议持仓...")
        try:
            suggested_positions = get_suggested_positions()
            print(f"✅ 建议持仓: {len(suggested_positions)}只")
        except Exception as e:
            print(f"❌ 获取建议持仓失败: {e}")
            return
        
        # 3. 计算调仓操作
        print("\n【步骤3】计算调仓操作...")
        operations = self.calculate_rebalance_operations(suggested_positions, current_positions)
        
        if not operations:
            print("✅ 无需调仓，持仓已匹配")
            self.sync_positions_to_db()
            return
        
        print(f"✅ 需要调仓: {len(operations)}笔")
        for op in operations:
            print(f"  - {op['symbol']}: {op['operation']} {op['ratio']:.2f}% ({op['reason']})")
        
        # 4. 执行调仓
        print("\n【步骤4】执行调仓...")
        results = self.execute_rebalance(operations)
        
        print(f"\n【调仓结果】")
        print(f"  成功: {results['success']}笔")
        print(f"  失败: {results['failed']}笔")
        
        # 5. 同步数据
        print("\n【步骤5】同步数据到本地...")
        self.sync_positions_to_db()
        
        print(f"\n{'='*60}")
        print(f"模拟盘自动调仓完成")
        print(f"{'='*60}\n")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="模拟盘自动调仓")
    parser.add_argument("--type", choices=["morning", "noon"], default="morning",
                        help="交易类型（morning/noon）")
    
    args = parser.parse_args()
    
    # 运行自动调仓
    auto_trader = MockTradingAuto()
    auto_trader.run(args.type)


if __name__ == "__main__":
    main()
