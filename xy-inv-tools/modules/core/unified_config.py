#!/usr/bin/env python3
"""
向阳投资大脑 — 统一配置管理模块
整合所有配置到一个文件，建立单一信息源

【2026-05-19 小树规范统一】配置文件读取用 modules.core.path_config 标准兼容机制
三级兼容路径：角色个人区 -> 根目录 -> config/shared公共区（当前唯一真值）
"""

import os
import sys
import json
from typing import Dict, List, Optional
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.xy_inv_tools.modules.core.path_config import get_unified_config_path, load_unified_config as load_standard_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('UnifiedConfig')


class UnifiedConfig:
    """
    统一配置管理器
    
    功能：
    1. 整合所有配置到一个文件
    2. 提供统一的配置访问接口
    3. 支持配置热重载
    4. 支持配置验证
    """
    
    def __init__(self, config_file: str = None):
        if config_file is None:
            # 【2026-05-19 规范统一】用标准兼容机制获取路径
            config_file = get_unified_config_path()
        
        self.config_file = config_file
        self.config = {}
        self.load()
    
    def load(self) -> bool:
        """加载配置文件"""
        if not os.path.exists(self.config_file):
            logger.warning(f"配置文件不存在: {self.config_file}")
            return False
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            logger.info(f"配置加载成功: {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"配置加载失败: {str(e)}")
            return False
    
    def save(self) -> bool:
        """保存配置文件"""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            logger.info(f"配置保存成功: {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"配置保存失败: {str(e)}")
            return False
    
    def get_push_channels(self) -> List[Dict]:
        """获取推送渠道配置"""
        return self.config.get('push', {}).get('channels', [])
    
    def get_daemon_config(self) -> Dict:
        """获取守护进程配置"""
        return self.config.get('push', {}).get('daemon', {})
    
    def get_report_schedule(self) -> Dict:
        """获取报告推送时间表"""
        return self.config.get('push', {}).get('schedule', {})
    
    def get_portfolio_config(self) -> Dict:
        """获取投资组合配置"""
        return self.config.get('portfolio', {})
    
    def get_stop_loss_config(self) -> Dict:
        """获取止损配置"""
        return self.config.get('risk', {}).get('stop_loss', {})
    
    def get_data_sources(self) -> Dict:
        """获取数据源配置"""
        return self.config.get('data', {}).get('sources', {})
    
    def get_cron_tasks(self) -> List[Dict]:
        """获取定时任务配置"""
        return self.config.get('cron', {}).get('tasks', [])
    
    def update(self, key: str, value: any) -> bool:
        """更新配置项"""
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
        return self.save()
    
    def validate(self) -> bool:
        """验证配置"""
        # 检查必需的配置项
        required_keys = [
            'push.channels',
            'push.daemon',
            'push.schedule'
        ]
        
        for key in required_keys:
            keys = key.split('.')
            config = self.config
            
            for k in keys:
                if k not in config:
                    logger.error(f"配置项缺失: {key}")
                    return False
                config = config[k]
        
        logger.info("配置验证通过")
        return True
    
    def migrate_from_legacy_configs(self):
        """从旧的配置文件迁移"""
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # 迁移 push_channels.json
        push_channels_file = os.path.join(base_dir, "config", "push_channels.json")
        if os.path.exists(push_channels_file):
            with open(push_channels_file, 'r', encoding='utf-8') as f:
                push_config = json.load(f)
            
            if 'push' not in self.config:
                self.config['push'] = {}
            
            self.config['push']['channels'] = push_config.get('channels', [])
            self.config['push']['daemon'] = push_config.get('daemon', {})
            self.config['push']['schedule'] = push_config.get('report_schedule', {})
            
            logger.info("迁移 push_channels.json 成功")
        
        # 迁移 portfolio_config.json
        portfolio_file = os.path.join(base_dir, "data", "portfolio_config.json")
        if os.path.exists(portfolio_file):
            with open(portfolio_file, 'r', encoding='utf-8') as f:
                portfolio_config = json.load(f)
            
            self.config['portfolio'] = portfolio_config
            logger.info("迁移 portfolio_config.json 成功")
        
        # 迁移 stop_loss_config.json
        stop_loss_file = os.path.join(base_dir, "data", "stop_loss_config.json")
        if os.path.exists(stop_loss_file):
            with open(stop_loss_file, 'r', encoding='utf-8') as f:
                stop_loss_config = json.load(f)
            
            if 'risk' not in self.config:
                self.config['risk'] = {}
            
            self.config['risk']['stop_loss'] = stop_loss_config
            logger.info("迁移 stop_loss_config.json 成功")
        
        # 保存统一配置
        self.save()
    
    def get_all(self) -> Dict:
        """获取所有配置"""
        return self.config


# 全局配置实例
_unified_config = None


def get_config() -> UnifiedConfig:
    """获取全局配置实例"""
    global _unified_config
    if _unified_config is None:
        _unified_config = UnifiedConfig()
    return _unified_config


def main():
    """主函数"""
    print("🌻 向阳投资大脑 — 统一配置管理")
    print("="*60)
    
    config = UnifiedConfig()
    
    # 迁移旧配置
    config.migrate_from_legacy_configs()
    
    # 验证配置
    if config.validate():
        print("✅ 配置验证通过")
    
    # 显示配置
    print("\n📋 配置概览:")
    print(f"  推送渠道: {len(config.get_push_channels())}个")
    print(f"  定时任务: {len(config.get_cron_tasks())}个")
    print(f"  数据源: {len(config.get_data_sources())}个")
    
    print("\n✅ 统一配置管理模块初始化完成")


if __name__ == "__main__":
    main()
