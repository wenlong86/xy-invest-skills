#!/usr/bin/env python3
"""策略库管理器"""

import json
import os


class StrategyLibraryManager:
    """策略库管理器"""
    
    def __init__(self, library_path=None):
        self.library_path = library_path or str(os.path.join(Path(__file__).parent.parent.parent, "STRATEGY_LIBRARY.json"))
        self.strategies = []
        self.categories = []
        self.validation_rules = {}
        
        self._load_library()
    
    def _load_library(self):
        """加载策略库"""
        if os.path.exists(self.library_path):
            with open(self.library_path, 'r', encoding='utf-8') as f:
                library_data = json.load(f)
                self.strategies = library_data.get("strategies", [])
                self.categories = library_data.get("categories", [])
                self.validation_rules = library_data.get("validation_rules", {})
    
    def save_library(self):
        """保存策略库"""
        library_data = {
            "version": "1.0",
            "created_at": "2026-05-07",
            "strategies": self.strategies,
            "categories": self.categories,
            "validation_rules": self.validation_rules
        }
        
        with open(self.library_path, 'w', encoding='utf-8') as f:
            json.dump(library_data, f, indent=2, ensure_ascii=False)
    
    def add_strategy(self, strategy_data):
        """添加策略到库"""
        strategy_id = self._generate_strategy_id(strategy_data)
        
        if self._strategy_exists(strategy_id):
            return False
        
        strategy_data['id'] = strategy_id
        strategy_data['created_at'] = "2026-05-07"
        strategy_data['updated_at'] = "2026-05-07"
        
        self.strategies.append(strategy_data)
        self.save_library()
        
        return True
    
    def get_strategy_by_id(self, strategy_id):
        """根据ID获取策略"""
        for strategy in self.strategies:
            if strategy.get('id') == strategy_id:
                return strategy
        return None
    
    def get_strategies_by_category(self, category):
        """根据类别获取策略"""
        return [s for s in self.strategies if s.get('category') == category]
    
    def update_strategy(self, strategy_id, updates):
        """更新策略"""
        for strategy in self.strategies:
            if strategy.get('id') == strategy_id:
                strategy.update(updates)
                strategy['updated_at'] = "2026-05-07"
                self.save_library()
                return True
        return False
    
    def delete_strategy(self, strategy_id):
        """删除策略"""
        self.strategies = [s for s in self.strategies if s.get('id') != strategy_id]
        self.save_library()
        return True
    
    def validate_strategy(self, strategy_data):
        """验证策略是否符合规范"""
        validation_errors = []
        
        if strategy_data.get('returns', 0) < self.validation_rules.get('min_returns', 0.15):
            validation_errors.append(f"收益率低于最低要求{self.validation_rules.get('min_returns')}")
        
        if strategy_data.get('sharpe', 0) < self.validation_rules.get('min_sharpe', 1.5):
            validation_errors.append(f"夏普比率低于最低要求{self.validation_rules.get('min_sharpe')}")
        
        if strategy_data.get('drawdown', 1) > self.validation_rules.get('max_drawdown', 0.25):
            validation_errors.append(f"最大回撤超过最高要求{self.validation_rules.get('max_drawdown')}")
        
        if strategy_data.get('win_rate', 0) < self.validation_rules.get('min_win_rate', 0.55):
            validation_errors.append(f"胜率低于最低要求{self.validation_rules.get('min_win_rate')}")
        
        return validation_errors
    
    def validate_and_add_strategy(self, strategy_data):
        """验证并添加策略"""
        validation_errors = self.validate_strategy(strategy_data)
        if validation_errors:
            return False, validation_errors
        
        return self.add_strategy(strategy_data), []
    
    def _generate_strategy_id(self, strategy_data):
        """生成策略ID"""
        import hashlib
        
        identifier = f"{strategy_data.get('name', '')}{strategy_data.get('category', '')}"
        return hashlib.md5(identifier.encode()).hexdigest()[:8]
    
    def _strategy_exists(self, strategy_id):
        """检查策略是否已存在"""
        return any(strategy.get('id') == strategy_id for strategy in self.strategies)
