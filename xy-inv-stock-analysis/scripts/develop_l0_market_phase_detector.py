#!/usr/bin/env python3
"""
L0市场阶段识别器开发
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import sys
import os
# 添加正确的模块导入路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.market.phase_detector import MarketPhaseDetector

def main():
    """主函数"""
    print("🎯 开始开发L0市场阶段识别器...")
    
    try:
        # 初始化市场阶段检测器
        phase_detector = MarketPhaseDetector()
        
        # 训练市场阶段识别模型
        print("🧠 训练市场阶段识别模型...")
        phase_detector.train_market_phase_model()
        
        # 测试阶段识别器
        print("🧪 测试L0市场阶段识别器...")
        phase_detector.test_phase_detection()
        
        # 建立阶段分析系统
        print("📊 建立市场阶段分析系统...")
        phase_detector.analyze_market_phase_transitions()
        
        print("✅ L0市场阶段识别器开发完成！")
        
        return True
        
    except Exception as e:
        print(f"❌ 开发失败: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
