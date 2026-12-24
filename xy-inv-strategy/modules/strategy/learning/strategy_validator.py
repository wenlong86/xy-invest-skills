#!/usr/bin/env python3
"""策略验证器"""

class StrategyValidator:
    """策略验证器基类"""
    
    @staticmethod
    def is_valid_strategy(strategy_content):
        """验证策略内容有效性"""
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
            (any(check in strategy_content for check in quant_checks) or
             any(check in strategy_content for check in code_checks) or
             any(check in strategy_content for check in logic_checks)) and
            len(strategy_content) >= 100
        )
    
    @staticmethod
    def evaluate_strategy_quality(strategy_data):
        """评估策略质量"""
        quality_score = 0.0
        
        logic_score = 0.0
        if "buy_condition" in strategy_data:
            logic_score += 0.3
        if "sell_condition" in strategy_data:
            logic_score += 0.3
        if "stop_loss" in strategy_data:
            logic_score += 0.2
        if "stop_win" in strategy_data:
            logic_score += 0.2
        
        quality_score += logic_score
        
        return quality_score
    
    @staticmethod
    def check_strategy_compliance(strategy_content):
        """检查策略是否符合规范"""
        compliance_issues = []
        
        if len(strategy_content) < 500:
            compliance_issues.append("策略内容过短，无法进行有效评估")
        
        if not StrategyValidator.is_valid_strategy(strategy_content):
            compliance_issues.append("策略内容不符合要求的规范格式")
        
        return compliance_issues
    
    @staticmethod
    def risk_evaluate(strategy_data):
        """评估策略风险"""
        risk_score = 0.0
        
        # 风险评估逻辑
        if strategy_data.get("stop_loss"):
            risk_score += 0.3
        if strategy_data.get("position_management"):
            risk_score += 0.2
        if strategy_data.get("risk_control"):
            risk_score += 0.2
        
        return risk_score
    
    @staticmethod
    def performance_evaluate(backtest_result):
        """评估策略回测绩效"""
        if "returns" not in backtest_result:
            return 0
        
        performance_score = 0.0
        
        returns = backtest_result.get("returns", 0)
        sharpe = backtest_result.get("sharpe", 0)
        drawdown = backtest_result.get("drawdown", 1)
        
        if returns > 0.15:
            performance_score += 0.4
        elif returns > 0.1:
            performance_score += 0.2
        elif returns < 0:
            performance_score -= 0.3
        
        if sharpe > 1.5:
            performance_score += 0.3
        elif sharpe > 1.0:
            performance_score += 0.1
        
        if drawdown < 0.25:
            performance_score += 0.3
        elif drawdown < 0.3:
            performance_score += 0.1
        
        return max(0, min(1, performance_score))
