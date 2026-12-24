#!/usr/bin/env python3
"""
向阳投资大脑 - 自选股管理器
负责自选股的添加、删除、查询和持久化管理
"""

import os
import json
from typing import Dict, List, Optional, Tuple
from skills.xy_inv_tools.modules.core.path_config import SHARED_CONFIG_PATH, get_project_root

class WatchlistManager:
    """自选股管理器"""
    
    @staticmethod
    def _get_config_path():
        """获取配置文件路径"""
        return os.path.join(SHARED_CONFIG_PATH, "symbols.json")
    
    @staticmethod
    def load_symbols() -> Dict:
        """加载自选股列表"""
        config_path = WatchlistManager._get_config_path()
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}
    
    @staticmethod
    def save_symbols(symbols: Dict):
        """保存自选股列表"""
        config_path = WatchlistManager._get_config_path()
        # 确保目录存在
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(symbols, f, ensure_ascii=False, indent=2)
    
    @staticmethod
    def add_symbol(name: str, symbol_type: str, code: str) -> Tuple[bool, str]:
        """
        添加标的到自选股
        
        Args:
            name: 标的名称（如"宁德时代"）
            symbol_type: 类型（stock/etf/tencent/us）
            code: 代码（如"300750"）
        
        Returns:
            (success: bool, message: str)
        """
        symbols = WatchlistManager.load_symbols()
        
        if name in symbols:
            return False, f"⚠️ 标的 '{name}' 已在自选股中"
        
        symbols[name] = {"type": symbol_type, "code": code}
        WatchlistManager.save_symbols(symbols)
        
        return True, f"✅ 成功添加 '{name}' 到自选股"
    
    @staticmethod
    def add_symbols(symbols_list: List[Dict]) -> Tuple[int, List[str]]:
        """
        批量添加标的到自选股
        
        Args:
            symbols_list: [{"name": "...", "type": "...", "code": "..."}]
        
        Returns:
            (added_count: int, messages: List[str])
        """
        added_count = 0
        messages = []
        
        for item in symbols_list:
            name = item.get("name")
            symbol_type = item.get("type", "stock")
            code = item.get("code", "")
            
            if not name:
                messages.append("❌ 缺少标的名称")
                continue
            
            success, msg = WatchlistManager.add_symbol(name, symbol_type, code)
            messages.append(msg)
            if success:
                added_count += 1
        
        return added_count, messages
    
    @staticmethod
    def remove_symbol(name: str) -> Tuple[bool, str]:
        """
        从自选股移除标的
        
        Args:
            name: 标的名称
        
        Returns:
            (success: bool, message: str)
        """
        symbols = WatchlistManager.load_symbols()
        
        if name not in symbols:
            return False, f"⚠️ 标的 '{name}' 不在自选股中"
        
        del symbols[name]
        WatchlistManager.save_symbols(symbols)
        
        return True, f"✅ 成功从自选股移除 '{name}'"
    
    @staticmethod
    def get_all_symbols() -> Dict:
        """获取所有自选股"""
        return WatchlistManager.load_symbols()
    
    @staticmethod
    def get_symbol_count() -> int:
        """获取自选股数量"""
        symbols = WatchlistManager.load_symbols()
        return len(symbols)
    
    @staticmethod
    def is_in_watchlist(name: str) -> bool:
        """检查标的是否在自选股中"""
        symbols = WatchlistManager.load_symbols()
        return name in symbols
    
    @staticmethod
    def get_symbol_info(name: str) -> Optional[Dict]:
        """获取标的详细信息"""
        symbols = WatchlistManager.load_symbols()
        return symbols.get(name)
    
    @staticmethod
    def get_symbols_by_type(symbol_type: str) -> Dict:
        """按类型筛选自选股"""
        symbols = WatchlistManager.load_symbols()
        return {name: info for name, info in symbols.items() if info.get("type") == symbol_type}
