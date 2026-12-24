#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
利润保护系统
负责止盈和止损操作的保护机制
"""

import logging
import numpy as np
from typing import Dict, Any, List
from datetime import datetime, timedelta

# 获取日志记录器
logger = logging.getLogger('investment_brain')


class ProfitProtectionSystem:
    """利润保护系统"""
    
    # 利润保护配置
    PROFIT_PROTECTION_CONFIG = {
        "take_profit_level_1": 0.15,        # 第一级止盈（15%）
        "take_profit_level_2": 0.30,        # 第二级止盈（30%）
        "take_profit_level_3": 0.50,        # 第三级止盈（50%）
        "stop_loss_level": 0.08,            # 止损水平（8%）
        "trailing_stop_enabled": True,      # 是否启用移动止损
        "trailing_stop_ratio": 0.03,        # 移动止损比例（3%）
        "partial_sell_enabled": True,       # 是否启用分批卖出
        "minimum_position": 10             # 最小持仓数量
    }
    
    def __init__(self):
        """初始化利润保护系统"""
        logger.info("利润保护系统已初始化")
    
    def setup_profit_protection(self, position: Dict[str, Any]) -> Dict[str, Any]:
        """
        设置利润保护
        
        Args:
            position: 持仓信息
            
        Returns:
            利润保护设置结果
        """
        try:
            logger.info("开始设置利润保护")
            
            # 计算止盈价格
            cost_price = position['cost_price']
            
            profit_protection_settings = {
                "cost_price": cost_price,
                "take_profit": self._calculate_take_profit_prices(cost_price),
                "stop_loss": self._calculate_stop_loss_price(cost_price, position),
                "trailing_stop": self.PROFIT_PROTECTION_CONFIG['trailing_stop_enabled'],
                "partial_sell": self.PROFIT_PROTECTION_CONFIG['partial_sell_enabled'],
                "minimum_position": self.PROFIT_PROTECTION_CONFIG['minimum_position']
            }
            
            logger.info("利润保护设置完成")
            
            return {
                "status": "success",
                "settings": profit_protection_settings
            }
            
        except Exception as e:
            logger.error(f"利润保护设置失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _calculate_take_profit_prices(self, cost_price: float) -> Dict[str, float]:
        """计算止盈价格"""
        return {
            "level_1": cost_price * (1 + self.PROFIT_PROTECTION_CONFIG['take_profit_level_1']),
            "level_2": cost_price * (1 + self.PROFIT_PROTECTION_CONFIG['take_profit_level_2']),
            "level_3": cost_price * (1 + self.PROFIT_PROTECTION_CONFIG['take_profit_level_3'])
        }
    
    def _calculate_stop_loss_price(self, cost_price: float, 
                                  position: Dict[str, Any]) -> float:
        """计算止损价格"""
        return cost_price * (1 - self.PROFIT_PROTECTION_CONFIG['stop_loss_level'])
    
    def monitor_position(self, position: Dict[str, Any], 
                       current_price: float,
                       profit_protection_settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        监控持仓状态
        
        Args:
            position: 持仓信息
            current_price: 当前价格
            profit_protection_settings: 利润保护设置
            
        Returns:
            监控结果
        """
        try:
            logger.info(f"开始监控持仓: {position['name']}")
            
            # 计算当前盈利/亏损
            cost_price = profit_protection_settings['cost_price']
            profit_pct = (current_price - cost_price) / cost_price
            
            # 检查止盈条件
            take_profit_recommendation = self._check_take_profit(current_price, profit_protection_settings)
            
            # 检查止损条件
            stop_loss_recommendation = self._check_stop_loss(current_price, profit_protection_settings)
            
            # 检查移动止损
            trailing_stop_recommendation = None
            if profit_protection_settings['trailing_stop']:
                trailing_stop_recommendation = self._check_trailing_stop(
                    current_price, profit_protection_settings
                )
            
            # 综合建议
            recommendation = self._determine_action(
                take_profit_recommendation, stop_loss_recommendation, trailing_stop_recommendation
            )
            
            logger.info(f"持仓监控完成: {position['name']} - 盈利: {profit_pct:.1%}")
            
            return {
                "status": "success",
                "profit_pct": profit_pct,
                "take_profit": take_profit_recommendation,
                "stop_loss": stop_loss_recommendation,
                "trailing_stop": trailing_stop_recommendation,
                "recommendation": recommendation
            }
            
        except Exception as e:
            logger.error(f"持仓监控失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _check_take_profit(self, current_price: float, 
                        profit_protection_settings: Dict[str, Any]) -> Dict[str, Any]:
        """检查止盈条件"""
        take_profit = profit_protection_settings['take_profit']
        
        if current_price >= take_profit['level_3']:
            return {
                "level": 3,
                "target_price": take_profit['level_3'],
                "action": "止盈",
                "recommendation": "全部止盈",
                "severity": "紧急"
            }
        elif current_price >= take_profit['level_2']:
            return {
                "level": 2,
                "target_price": take_profit['level_2'],
                "action": "止盈",
                "recommendation": "分批止盈",
                "severity": "高"
            }
        elif current_price >= take_profit['level_1']:
            return {
                "level": 1,
                "target_price": take_profit['level_1'],
                "action": "止盈",
                "recommendation": "部分止盈",
                "severity": "中"
            }
        
        return {
            "level": 0,
            "target_price": None,
            "action": "继续持有",
            "recommendation": "未达到止盈条件",
            "severity": "正常"
        }
    
    def _check_stop_loss(self, current_price: float, 
                       profit_protection_settings: Dict[str, Any]) -> Dict[str, Any]:
        """检查止损条件"""
        stop_loss_price = profit_protection_settings['stop_loss']
        
        if current_price <= stop_loss_price:
            return {
                "triggered": True,
                "price": stop_loss_price,
                "action": "止损",
                "recommendation": "执行止损",
                "severity": "紧急"
            }
        
        return {
            "triggered": False,
            "price": stop_loss_price,
            "action": "继续持有", 
            "recommendation": "未达到止损条件",
            "severity": "正常"
        }
    
    def _check_trailing_stop(self, current_price: float, 
                          profit_protection_settings: Dict[str, Any]) -> Dict[str, Any]:
        """检查移动止损"""
        # 移动止损逻辑需要复杂的价格追踪，这里简化处理
        return {
            "enabled": profit_protection_settings['trailing_stop'],
            "triggered": False,
            "price": None,
            "recommendation": "移动止损未触发"
        }
    
    def _determine_action(self, take_profit: Dict[str, Any], 
                       stop_loss: Dict[str, Any],
                       trailing_stop: Dict[str, Any] = None) -> Dict[str, Any]:
        """确定最终行动建议"""
        # 优先级：紧急 > 高 > 中 > 正常
        
        if stop_loss['severity'] == "紧急":
            return stop_loss
        
        if take_profit['severity'] in ["紧急", "高"]:
            return take_profit
        
        if trailing_stop and trailing_stop['severity'] == "紧急":
            return trailing_stop
        
        return {
            "action": "继续持有",
            "recommendation": "未触发止盈/止损条件",
            "severity": "正常"
        }
    
    def execute_profit_protection(self, position: Dict[str, Any], 
                                recommendation: Dict[str, Any]) -> Dict[str, Any]:
        """
        执行利润保护操作
        
        Args:
            position: 持仓信息
            recommendation: 操作建议
            
        Returns:
            操作执行结果
        """
        try:
            logger.info(f"开始执行利润保护操作: {position['name']}")
            
            if recommendation['action'] == "止盈":
                return self._execute_take_profit(position, recommendation)
            
            if recommendation['action'] == "止损":
                return self._execute_stop_loss(position, recommendation)
            
            return {
                "status": "success",
                "action": "继续持有",
                "message": "未触发利润保护操作"
            }
            
        except Exception as e:
            logger.error(f"利润保护操作执行失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _execute_take_profit(self, position: Dict[str, Any], 
                           recommendation: Dict[str, Any]) -> Dict[str, Any]:
        """执行止盈操作"""
        try:
            if recommendation['level'] == 3:
                # 全部止盈
                return {
                    "status": "success",
                    "action": "止盈",
                    "level": recommendation['level'],
                    "quantity": position['quantity'],
                    "target_price": recommendation['target_price'],
                    "message": "全部止盈完成"
                }
            
            elif recommendation['level'] == 2:
                # 分批止盈（卖出30%）
                sell_quantity = int(position['quantity'] * 0.3)
                return {
                    "status": "success",
                    "action": "止盈",
                    "level": recommendation['level'],
                    "quantity": sell_quantity,
                    "target_price": recommendation['target_price'],
                    "message": "分批止盈完成"
                }
            
            elif recommendation['level'] == 1:
                # 部分止盈（卖出15%）
                sell_quantity = int(position['quantity'] * 0.15)
                return {
                    "status": "success",
                    "action": "止盈",
                    "level": recommendation['level'],
                    "quantity": sell_quantity,
                    "target_price": recommendation['target_price'],
                    "message": "部分止盈完成"
                }
            
            return {
                "status": "success",
                "action": "继续持有",
                "message": "止盈条件未完全满足"
            }
            
        except Exception as e:
            logger.error(f"止盈操作执行失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def _execute_stop_loss(self, position: Dict[str, Any], 
                        recommendation: Dict[str, Any]) -> Dict[str, Any]:
        """执行止损操作"""
        try:
            return {
                "status": "success",
                "action": "止损",
                "quantity": position['quantity'],
                "target_price": recommendation['price'],
                "message": "止损操作完成"
            }
            
        except Exception as e:
            logger.error(f"止损操作执行失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def generate_profit_protection_report(self, position: Dict[str, Any], 
                                        current_price: float) -> str:
        """
        生成利润保护报告
        
        Args:
            position: 持仓信息
            current_price: 当前价格
            
        Returns:
            格式化的报告字符串
        """
        try:
            # 设置利润保护
            protection_result = self.setup_profit_protection(position)
            
            if protection_result['status'] == 'success':
                protection_settings = protection_result['settings']
                
                # 监控持仓
                monitor_result = self.monitor_position(
                    position, current_price, protection_settings
                )
                
                lines = []
                lines.append("=" * 60)
                lines.append("利润保护报告")
                lines.append("=" * 60)
                lines.append(f"股票名称: {position['name']}")
                lines.append(f"当前价格: {current_price:.2f}")
                lines.append(f"成本价格: {protection_settings['cost_price']:.2f}")
                lines.append(f"持仓数量: {position['quantity']}")
                lines.append("")
                
                lines.append("## 止盈设置")
                take_profit = protection_settings['take_profit']
                lines.append(f"第一级止盈: {take_profit['level_1']:.2f}")
                lines.append(f"第二级止盈: {take_profit['level_2']:.2f}")
                lines.append(f"第三级止盈: {take_profit['level_3']:.2f}")
                lines.append("")
                
                lines.append("## 止损设置")
                lines.append(f"止损价格: {protection_settings['stop_loss']:.2f}")
                lines.append(f"止损比例: {self.PROFIT_PROTECTION_CONFIG['stop_loss_level']:.0%}")
                lines.append("")
                
                lines.append("## 监控结果")
                lines.append(f"建议操作: {monitor_result['action']}")
                lines.append(f"建议详情: {monitor_result['recommendation']}")
                lines.append("")
                
                if monitor_result['take_profit'] and monitor_result['take_profit']['level'] > 0:
                    lines.append("## 止盈信息")
                    lines.append(f"止盈级别: {monitor_result['take_profit']['level']}")
                    lines.append(f"止盈目标: {monitor_result['take_profit']['target_price']:.2f}")
                
                if monitor_result['stop_loss'] and monitor_result['stop_loss']['triggered']:
                    lines.append("## 止损信息")
                    lines.append(f"止损触发: 是")
                    lines.append(f"止损价格: {monitor_result['stop_loss']['price']:.2f}")
                
                lines.append("")
                lines.append("=" * 60)
                lines.append("报告生成时间: " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                lines.append("=" * 60)
                
                return "\n".join(lines)
            
            return protection_result
            
        except Exception as e:
            logger.error(f"报告生成失败: {e}")
            return f"❌ 报告生成失败: {e}"


# 测试代码
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/profit_protection.log'),
            logging.StreamHandler()
        ]
    )
    
    profit_protection = ProfitProtectionSystem()
    
    position = {
        "name": "腾讯控股",
        "code": "00700",
        "quantity": 1000,
        "cost_price": 350,
        "price": 400
    }
    
    report = profit_protection.generate_profit_protection_report(position, 420)
    print(report)
