#!/usr/bin/env python3
"""策略解析器"""

import re


class StrategyParser:
    """策略解析器基类"""
    
    def __init__(self):
        self.strategy_type = "未知策略类型"
        self.suitable_markets = []
        self.parameters = {}
    
    def parse_strategy(self, strategy_content):
        """解析策略内容"""
        raise NotImplementedError
    
    def extract_parameters(self, strategy_content):
        """提取策略参数"""
        raise NotImplementedError
    
    def validate_strategy(self, content):
        """验证策略有效性"""
        quant_checks = [
            "回测", "夏普比率", "最大回撤",
            "MA", "RSI", "MACD", "布林带",
            "动量", "均值回归", "价值投资"
        ]
        
        code_checks = [
            "import", "def ", "class ", "for ", "if ",
            "pandas", "numpy", "talib"
        ]
        
        logic_checks = [
            "买入条件", "卖出条件", "止损", "止盈",
            "仓位管理", "风险控制"
        ]
        
        return (
            (any(check in content for check in quant_checks) or
             any(check in content for check in code_checks) or
             any(check in content for check in logic_checks)) and
            len(content) >= 500
        )


class TextStrategyParser(StrategyParser):
    """文本策略解析器"""
    
    def __init__(self):
        super().__init__()
        self.strategy_type = "文本策略"
    
    def parse_strategy(self, strategy_content):
        """解析文本策略内容"""
        strategy_data = {
            "type": "text",
            "content": strategy_content,
            "title": self._extract_title(strategy_content),
            "author": self._extract_author(strategy_content),
            "source": self._extract_source(strategy_content)
        }
        
        return strategy_data
    
    def _extract_title(self, content):
        """提取策略标题"""
        return "未知标题"
    
    def _extract_author(self, content):
        """提取策略作者"""
        return "未知作者"
    
    def _extract_source(self, content):
        """提取策略来源"""
        return "未知来源"
    
    def extract_parameters(self, strategy_content):
        """提取策略参数"""
        parameters = {}
        
        # 提取MA参数
        ma_matches = re.findall(r'MA(\d+)', strategy_content)
        if ma_matches:
            parameters['ma_periods'] = list(map(int, ma_matches))
        
        # 提取RSI参数
        rsi_matches = re.findall(r'RSI(\d+)', strategy_content)
        if rsi_matches:
            parameters['rsi_period'] = int(rsi_matches[0])
        
        # 提取MACD参数
        macd_matches = re.findall(r'MACD\((\d+),(\d+),(\d+)\)', strategy_content)
        if macd_matches:
            parameters['macd'] = list(map(int, macd_matches[0]))
        
        return parameters


class CodeStrategyParser(StrategyParser):
    """代码策略解析器"""
    
    def __init__(self):
        super().__init__()
        self.strategy_type = "代码策略"
    
    def parse_strategy(self, strategy_content):
        """解析代码策略内容"""
        strategy_data = {
            "type": "code",
            "content": strategy_content,
            "language": "python",
            "libraries": self._extract_libraries(strategy_content),
            "functions": self._extract_functions(strategy_content)
        }
        
        return strategy_data
    
    def _extract_libraries(self, content):
        """提取使用的库"""
        import_pattern = r'import\s+(\w+)'
        from_pattern = r'from\s+(\w+)'
        
        libraries = []
        libraries.extend(re.findall(import_pattern, content))
        libraries.extend(re.findall(from_pattern, content))
        
        return list(set(libraries))
    
    def _extract_functions(self, content):
        """提取定义的函数"""
        function_pattern = r'def\s+(\w+)\('
        return re.findall(function_pattern, content)
    
    def extract_parameters(self, strategy_content):
        """提取策略参数"""
        parameters = {}
        
        # 提取数值参数
        number_pattern = r'\b(\d+)\b'
        numbers = re.findall(number_pattern, strategy_content)
        
        if numbers:
            parameters['numeric_parameters'] = list(map(int, numbers))
        
        return parameters
