#!/usr/bin/env python3
"""
运行所有单元测试
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("🧪 运行单元测试")
    print("=" * 60)
    
    # 发现测试文件（递归查找子目录）
    test_dir = os.path.dirname(os.path.abspath(__file__))
    top_level_dir = os.path.dirname(test_dir)  # 项目根目录
    loader = unittest.TestLoader()
    suite = loader.discover(test_dir, pattern='test_*.py', top_level_dir=top_level_dir)
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出结果
    print("\n" + "=" * 60)
    print(f"测试完成: {result.testsRun} 个测试")
    print(f"✅ 通过: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"❌ 失败: {len(result.failures)}")
    print(f"⚠️ 错误: {len(result.errors)}")
    print("=" * 60)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
