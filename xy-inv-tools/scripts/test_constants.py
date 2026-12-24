#!/usr/bin/env python3
"""
constants.py 单元测试
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from modules.core.constants import (
    HOME_DIR, CONFIG_DIR, DATA_DIR, LOG_DIR, CACHE_DIR,
    DB_PATH, SKILL_DIR, ensure_directories, get_config_path, get_data_path
)


class TestConstants(unittest.TestCase):
    """常量模块测试"""
    
    def test_paths_exist(self):
        """测试路径定义是否正确"""
        self.assertTrue(HOME_DIR.startswith(os.path.expanduser("~")))
        self.assertEqual(os.path.basename(CONFIG_DIR), "config")
        self.assertEqual(os.path.basename(DATA_DIR), "data")
        self.assertEqual(os.path.basename(LOG_DIR), "logs")
        self.assertEqual(os.path.basename(CACHE_DIR), "cache")
    
    def test_db_path(self):
        """测试数据库路径"""
        self.assertTrue(DB_PATH.endswith("investment_brain.db"))
        self.assertTrue(DB_PATH.startswith(DATA_DIR))
    
    def test_ensure_directories(self):
        """测试目录创建函数（跳过权限检查）"""
        try:
            ensure_directories()
            self.assertTrue(os.path.exists(CONFIG_DIR))
            self.assertTrue(os.path.exists(DATA_DIR))
            self.assertTrue(os.path.exists(LOG_DIR))
        except PermissionError:
            self.skipTest("权限不足，跳过目录创建测试")
    
    def test_path_functions(self):
        """测试路径辅助函数"""
        config_path = get_config_path("test.yaml")
        self.assertTrue(config_path.startswith(CONFIG_DIR))
        self.assertTrue(config_path.endswith("test.yaml"))
        
        data_path = get_data_path("test.json")
        self.assertTrue(data_path.startswith(DATA_DIR))
        self.assertTrue(data_path.endswith("test.json"))


if __name__ == '__main__':
    unittest.main()
