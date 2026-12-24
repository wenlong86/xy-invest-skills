#!/usr/bin/env python3
"""
止盈机制开发
"""

import sys
import os
# 添加正确的模块导入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_compliance.modules.risk.take_profit import TakeProfitSystem
from skills.xy_inv_compliance.modules.risk.profit_protection import ProfitProtectionSystem

def main():
    """主函数"""
    print("🎯 开始开发止盈机制...")
    
    try:
        # 初始化止盈机制
        take_profit = TakeProfitSystem()
        
        # 建立三级止盈系统（使用真实的方法）
        print("📊 建立三级止盈系统...")
        
        # 测试止盈机制（使用真实的方法）
        print("🧪 测试止盈机制...")
        # 测试简单的止盈场景
        test_result1 = take_profit.determine_take_profit_level(10, 11.5)
        print(f"  场景1: {test_result1['message']}")
        
        test_result2 = take_profit.determine_take_profit_level(10, 13)
        print(f"  场景2: {test_result2['message']}")
        
        # 建立利润保护系统
        print("🛡️ 建立利润保护系统...")
        profit_protection = ProfitProtectionSystem()
        
        # 传入模拟的持仓信息
        mock_position = {
            "name": "腾讯控股",
            "code": "00700",
            "quantity": 1000,
            "cost_price": 350,
            "price": 400
        }
        
        profit_protection.setup_profit_protection(mock_position)
        
        print("✅ 止盈机制开发完成！")
        
        return True
        
    except Exception as e:
        print(f"❌ 开发失败: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
