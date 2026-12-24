#!/usr/bin/env python3
"""
回测数据质量控制体系
"""

import sys
import os
# 添加正确的模块导入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_market_data.modules.data.backtest_data_quality import BacktestDataQualityController

def main():
    """主函数"""
    print("📊 开始建立回测数据质量控制体系...")
    
    try:
        # 初始化回测数据质量控制器
        quality_controller = BacktestDataQualityController()
        
        # 检查回测数据质量
        print("🔍 检查回测数据质量...")
        quality_result = quality_controller.check_backtest_quality()
        
        if quality_result['status'] == 'success':
            print("✅ 回测数据质量检查完成")
        else:
            print(f"❌ 回测数据质量检查失败: {quality_result['message']}")
        
        # 建立质量标识系统
        print("🏷️ 建立回测数据质量标识系统...")
        quality_controller.tag_backtest_data_quality()
        
        print("✅ 回测数据质量控制体系建立完成！")
        
        return True
        
    except Exception as e:
        print(f"❌ 建立失败: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
