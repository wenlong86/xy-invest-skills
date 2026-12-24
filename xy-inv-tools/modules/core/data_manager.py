#!/usr/bin/env python3
"""
数据管理器 - 按平台存取数据
支持共用数据和平台专属数据的分离管理
"""

import os
import json
from pathlib import Path
from datetime import datetime
from skills.xy_inv_tools.modules.core.platform_detector import detect_platform

class DataManager:
    """数据管理器"""
    
    def __init__(self):
        self.platform = detect_platform()
        self.skill_dir = Path(__file__).parent.parent.parent
        self.data_dir = self.skill_dir / "data"
    
    def get_shared_data_path(self, data_type, ensure_exists=True):
        """
        获取共用数据路径
        
        Args:
            data_type: 数据类型（market, fundamentals, indicators等）
            ensure_exists: 是否确保目录存在
        
        Returns:
            Path: 数据目录路径
        """
        path = self.data_dir / "shared" / data_type
        if ensure_exists:
            path.mkdir(parents=True, exist_ok=True)
        return path
    
    def get_platform_data_path(self, data_type, ensure_exists=True):
        """
        获取当前平台专属数据路径
        
        Args:
            data_type: 数据类型（reports, signals, portfolio等）
            ensure_exists: 是否确保目录存在
        
        Returns:
            Path: 数据目录路径
        """
        path = self.data_dir / self.platform / data_type
        if ensure_exists:
            path.mkdir(parents=True, exist_ok=True)
        return path
    
    def get_data_path(self, data_type, shared=False):
        """
        获取数据路径
        
        Args:
            data_type: 数据类型
            shared: 是否使用共用数据目录
        
        Returns:
            Path: 数据目录路径
        """
        if shared:
            return self.get_shared_data_path(data_type)
        return self.get_platform_data_path(data_type)
    
    def save_json(self, data_type, filename, data, shared=False, indent=2):
        """
        保存JSON数据
        
        Args:
            data_type: 数据类型
            filename: 文件名（不含扩展名）
            data: 数据内容
            shared: 是否保存到共用目录
            indent: JSON缩进
        
        Returns:
            Path: 保存的文件路径
        """
        path = self.get_data_path(data_type, shared)
        file_path = path / f"{filename}.json"
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
        
        return file_path
    
    def load_json(self, data_type, filename, shared=False):
        """
        加载JSON数据
        
        Args:
            data_type: 数据类型
            filename: 文件名（不含扩展名）
            shared: 是否从共用目录加载
        
        Returns:
            dict/list: 数据内容，如果文件不存在返回空字典
        """
        path = self.get_data_path(data_type, shared)
        file_path = path / f"{filename}.json"
        
        if not file_path.exists():
            return {}
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"警告: 加载数据失败 {file_path}: {e}")
            return {}
    
    def save_report(self, report_type, data, suffix=""):
        """
        保存报告到当前平台目录
        
        Args:
            report_type: 报告类型（daily, weekly, monthly等）
            data: 报告内容
            suffix: 文件名后缀
        
        Returns:
            Path: 保存的文件路径
        """
        today = datetime.now().strftime("%Y%m%d")
        filename = f"{report_type}_{today}"
        if suffix:
            filename += f"_{suffix}"
        
        return self.save_json("reports", filename, data)
    
    def load_report(self, report_type, date_str=None):
        """
        加载报告
        
        Args:
            report_type: 报告类型
            date_str: 日期字符串（YYYYMMDD），默认为今天
        
        Returns:
            dict: 报告内容
        """
        if date_str is None:
            date_str = datetime.now().strftime("%Y%m%d")
        
        return self.load_json("reports", f"{report_type}_{date_str}")
    
    def save_signal(self, signal_type, data):
        """
        保存信号到当前平台目录
        
        Args:
            signal_type: 信号类型（buy, sell, alert等）
            data: 信号内容
        
        Returns:
            Path: 保存的文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{signal_type}_{timestamp}"
        
        return self.save_json("signals", filename, data)
    
    def save_market_data(self, symbol, data):
        """
        保存行情数据到共用目录
        
        Args:
            symbol: 股票代码
            data: 行情数据
        
        Returns:
            Path: 保存的文件路径
        """
        return self.save_json("market", symbol, data, shared=True)
    
    def load_market_data(self, symbol):
        """
        从共用目录加载行情数据
        
        Args:
            symbol: 股票代码
        
        Returns:
            dict: 行情数据
        """
        return self.load_json("market", symbol, shared=True)
    
    def save_fundamental_data(self, symbol, data):
        """
        保存基本面数据到共用目录
        
        Args:
            symbol: 股票代码
            data: 基本面数据
        
        Returns:
            Path: 保存的文件路径
        """
        return self.save_json("fundamentals", symbol, data, shared=True)
    
    def load_fundamental_data(self, symbol):
        """
        从共用目录加载基本面数据
        
        Args:
            symbol: 股票代码
        
        Returns:
            dict: 基本面数据
        """
        return self.load_json("fundamentals", symbol, shared=True)
    
    def save_log(self, log_type, message, level="INFO"):
        """
        保存日志到当前平台目录
        
        Args:
            log_type: 日志类型（error, warning, info等）
            message: 日志消息
            level: 日志级别
        
        Returns:
            Path: 保存的文件路径
        """
        today = datetime.now().strftime("%Y%m%d")
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "message": message
        }
        
        # 先读取现有日志
        existing = self.load_json("logs", today)
        if not isinstance(existing, list):
            existing = []
        
        existing.append(log_entry)
        return self.save_json("logs", today, existing)
    
    def list_data_files(self, data_type, shared=False):
        """
        列出指定类型的数据文件
        
        Args:
            data_type: 数据类型
            shared: 是否列出共用目录
        
        Returns:
            list: 文件名列表（不含扩展名）
        """
        path = self.get_data_path(data_type, shared)
        if not path.exists():
            return []
        
        return [f.stem for f in path.glob("*.json")]
    
    def get_report_dates(self, report_type):
        """
        获取指定类型报告的所有日期
        
        Args:
            report_type: 报告类型
        
        Returns:
            list: 日期字符串列表（YYYYMMDD）
        """
        files = self.list_data_files("reports")
        prefix = f"{report_type}_"
        dates = [f.replace(prefix, "") for f in files if f.startswith(prefix)]
        return sorted(dates, reverse=True)

# 全局数据管理器实例
data_manager = DataManager()

# 便捷函数
def save_report(report_type, data, suffix=""):
    """便捷保存报告"""
    return data_manager.save_report(report_type, data, suffix)

def load_report(report_type, date_str=None):
    """便捷加载报告"""
    return data_manager.load_report(report_type, date_str)

def save_signal(signal_type, data):
    """便捷保存信号"""
    return data_manager.save_signal(signal_type, data)

def save_market_data(symbol, data):
    """便捷保存行情数据"""
    return data_manager.save_market_data(symbol, data)

def load_market_data(symbol):
    """便捷加载行情数据"""
    return data_manager.load_market_data(symbol)

def save_fundamental_data(symbol, data):
    """便捷保存基本面数据"""
    return data_manager.save_fundamental_data(symbol, data)

def load_fundamental_data(symbol):
    """便捷加载基本面数据"""
    return data_manager.load_fundamental_data(symbol)
