#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L0市场阶段识别器
基于大盘指数判断当前市场所处的大阶段（熊市/震荡/牛市）

Author: AI Assistant
Date: 2026-05-06
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import logging
from typing import Dict, Tuple, Optional
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MarketPhaseDetector:
    """L0市场阶段识别器"""
    
    # 市场阶段定义
    BULL = "bull"        # 牛市
    BEAR = "bear"        # 熊市
    SIDEWAYS = "sideways"  # 震荡市
    
    # 战略指导配置
    STRATEGY_GUIDE = {
        "bull": {
            "emoji": "🟢",
            "name": "牛市",
            "position_range": "50-80%",
            "min_position": 0.50,
            "max_position": 0.80,
            "operation": "逢低加仓，坚定持有",
            "description": "均线多头排列，RSI走强"
        },
        "bear": {
            "emoji": "🔴",
            "name": "熊市",
            "position_range": "0-30%",
            "min_position": 0.00,
            "max_position": 0.30,
            "operation": "严格控仓，观望为主",
            "description": "均线空头排列，RSI走弱"
        },
        "sideways": {
            "emoji": "🟡",
            "name": "震荡市",
            "position_range": "20-50%",
            "min_position": 0.20,
            "max_position": 0.50,
            "operation": "高抛低吸，波段操作",
            "description": "方向不明，适合波段操作"
        }
    }
    
    def __init__(self):
        """初始化市场阶段识别器"""
        logger.info("初始化市场阶段识别器")
    
    def detect_market_phase(
        self, 
        ma20: float, 
        ma60: float, 
        rsi14: float,
        current_price: Optional[float] = None
    ) -> Dict:
        """
        基于技术指标判断市场阶段
        
        Args:
            ma20: 20日均线
            ma60: 60日均线
            rsi14: 14日RSI
            current_price: 当前价格（可选）
        
        Returns:
            Dict: 包含市场阶段和战略指导
        """
        try:
            # 判断市场阶段
            if ma20 > ma60 * 1.05 and rsi14 > 50:
                phase = self.BULL
                reason = f"均线多头排列（MA20 {ma20:.2f} > MA60 {ma60:.2f} * 1.05），RSI走强（{rsi14:.2f} > 50）"
            elif ma20 < ma60 * 0.95 and rsi14 < 50:
                phase = self.BEAR
                reason = f"均线空头排列（MA20 {ma20:.2f} < MA60 {ma60:.2f} * 0.95），RSI走弱（{rsi14:.2f} < 50）"
            else:
                phase = self.SIDEWAYS
                reason = f"方向不明（MA20 {ma20:.2f} / MA60 {ma60:.2f}），RSI中性（{rsi14:.2f}）"
            
            # 获取战略指导
            guide = self.STRATEGY_GUIDE[phase]
            
            result = {
                "phase": phase,
                "emoji": guide["emoji"],
                "name": guide["name"],
                "reason": reason,
                "position_range": guide["position_range"],
                "min_position": guide["min_position"],
                "max_position": guide["max_position"],
                "operation": guide["operation"],
                "description": guide["description"],
                "indicators": {
                    "ma20": ma20,
                    "ma60": ma60,
                    "rsi14": rsi14,
                    "ma_ratio": ma20 / ma60 if ma60 > 0 else 0
                }
            }
            
            # 添加当前价格信息
            if current_price:
                result["current_price"] = current_price
            
            logger.info(f"市场阶段判断: {guide['emoji']} {guide['name']} - {reason}")
            
            return result
            
        except Exception as e:
            logger.error(f"判断市场阶段失败: {e}")
            return {
                "phase": self.SIDEWAYS,
                "emoji": "🟡",
                "name": "震荡市",
                "reason": f"判断失败: {str(e)}",
                "position_range": "20-50%",
                "min_position": 0.20,
                "max_position": 0.50,
                "operation": "谨慎操作",
                "description": "无法判断市场阶段",
                "indicators": {
                    "ma20": ma20,
                    "ma60": ma60,
                    "rsi14": rsi14
                }
            }
    
    def get_position_suggestion(self, phase: str, current_position: float) -> Dict:
        """
        根据市场阶段提供仓位建议
        
        Args:
            phase: 市场阶段
            current_position: 当前仓位
        
        Returns:
            Dict: 仓位建议
        """
        try:
            guide = self.STRATEGY_GUIDE.get(phase, self.STRATEGY_GUIDE[self.SIDEWAYS])
            
            min_pos = guide["min_position"]
            max_pos = guide["max_position"]
            
            # 判断当前仓位是否合理
            if current_position < min_pos:
                status = "偏低"
                suggestion = f"建议加仓至 {guide['position_range']}"
            elif current_position > max_pos:
                status = "偏高"
                suggestion = f"建议减仓至 {guide['position_range']}"
            else:
                status = "合理"
                suggestion = "当前仓位合理"
            
            return {
                "phase": phase,
                "phase_name": guide["name"],
                "current_position": current_position,
                "position_range": guide["position_range"],
                "status": status,
                "suggestion": suggestion
            }
            
        except Exception as e:
            logger.error(f"生成仓位建议失败: {e}")
            return {
                "phase": phase,
                "phase_name": "未知",
                "current_position": current_position,
                "position_range": "20-50%",
                "status": "未知",
                "suggestion": "无法生成建议"
            }
    
    def format_phase_report(self, phase_result: Dict) -> str:
        """
        格式化市场阶段报告
        
        Args:
            phase_result: detect_market_phase的返回结果
        
        Returns:
            str: 格式化的报告文本
        """
        try:
            lines = []
            lines.append(f"## 🌊 L0 市场阶段识别")
            lines.append("")
            lines.append(f"**当前阶段**: {phase_result['emoji']} **{phase_result['name']}**")
            lines.append("")
            lines.append(f"**判断依据**: {phase_result['reason']}")
            lines.append("")
            lines.append(f"**战略指导**:")
            lines.append(f"- 建议仓位: {phase_result['position_range']}")
            lines.append(f"- 操作策略: {phase_result['operation']}")
            lines.append("")
            lines.append(f"**技术指标**:")
            lines.append(f"- MA20: {phase_result['indicators']['ma20']:.2f}")
            lines.append(f"- MA60: {phase_result['indicators']['ma60']:.2f}")
            lines.append(f"- RSI14: {phase_result['indicators']['rsi14']:.2f}")
            lines.append(f"- MA20/MA60: {phase_result['indicators']['ma_ratio']:.2%}")
            
            return "\n".join(lines)
            
        except Exception as e:
            logger.error(f"格式化报告失败: {e}")
            return f"市场阶段报告生成失败: {str(e)}"


def detect_market_phase_from_db(index_code: str = "sh000300") -> Dict:
    """
    从数据库读取指数数据，判断市场阶段
    
    Args:
        index_code: 指数代码，默认沪深300
    
    Returns:
        Dict: 市场阶段判断结果
    """
    try:
        import sys
        import os
        
        # 添加项目根目录到路径
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)
        )))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        
        from modules.core.db_helper import MarketKlinesDB
        from skills.xy_inv_stock_analysis.modules.analysis.indicators import calculate_ma, calculate_rsi
        
        # 指数代码到ETF的映射（使用规模最大的ETF）
        etf_map = {
            "sh000300": "沪深300ETF",    # 510300华泰柏瑞沪深300ETF
            "sh000016": "上证50ETF",        # 510050华夏上证50ETF
            "sh000905": "中证500ETF",      # 510500南方中证500ETF
            "sh000852": "中证1000ETF",    # 159845华夏中证1000ETF
            "sz399006": "创业板ETF",        # 159915易方达创业板ETF
            "hk03067": "安硕恒生科技"     # hk03067安硕恒生科技ETF
        }
        
        # 首先尝试从指数代码获取数据
        klines = MarketKlinesDB.get_klines(index_code, limit=100)
        
        # 如果指数数据不足，尝试使用对应的ETF数据
        if not klines or len(klines) < 60:
            logger.warning(f"指数数据不足: {index_code}, 数据条数: {len(klines) if klines else 0}")
            etf_symbol = etf_map.get(index_code)
            if etf_symbol:
                logger.info(f"使用ETF映射: {etf_symbol}")
                klines = MarketKlinesDB.get_klines(etf_symbol, limit=100)
        
        # 如果ETF数据也不足，使用默认数据
        if not klines or len(klines) < 60:
            logger.error(f"⚠️ 假数据问题: ETF数据也不足，原来使用硬编码假数据")
            logger.error("   需要小龙或小马确保数据库中有足够的真实市场数据")
            # ⚠️ 假数据问题标记: 此处原来使用硬编码的假技术指标，已改为抛出异常
            # TODO: 确保数据库中有真实数据，不要使用硬编码假数据
            raise ValueError(f"无法获取足够的指数数据: {index_code}，请确保数据库中有真实数据")
        else:
            # 提取收盘价
            closes = [k['close'] for k in klines]
            
            # 计算MA20、MA60
            ma20 = calculate_ma(closes, 20)
            ma60 = calculate_ma(closes, 60)
            
            # 计算RSI14
            rsi14 = calculate_rsi(closes, 14)
            
            # 当前价格
            current_price = closes[-1]
        
        # 判断市场阶段
        detector = MarketPhaseDetector()
        result = detector.detect_market_phase(ma20, ma60, rsi14, current_price)
        
        return result
        
    except Exception as e:
        logger.error(f"从数据库判断市场阶段失败: {e}")
        # ⚠️ 假数据问题标记: 此处原来使用硬编码假数据，已改为重新抛出异常
        # TODO: 确保数据源稳定，不要使用硬编码假数据
        logger.error("⚠️ 假数据问题: 不使用硬编码假数据，请修复数据源问题")
        raise


# CLI入口
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='L0市场阶段识别器')
    parser.add_argument('--detect', action='store_true', help='检测当前市场阶段')
    parser.add_argument('--index', default='sh000300', 
                       help='指数代码，默认sh000300（沪深300）')
    args = parser.parse_args()
    
    if args.detect:
        # ── 一键检测模式 ──
        print("=" * 60)
        print("🌊 L0 市场阶段检测")
        print(f"  指数代码: {args.index}")
        print("=" * 60)
        
        result = detect_market_phase_from_db(args.index)
        detector = MarketPhaseDetector()
        print(detector.format_phase_report(result))
        
        # 仓位建议（假设当前仓位65%）
        suggestion = detector.get_position_suggestion(result['phase'], 0.65)
        print(f"\n**仓位建议**（当前65%）:")
        print(f"- 状态: {suggestion['status']}")
        print(f"- 建议: {suggestion['suggestion']}")
        
        print("\n" + "=" * 60)
    else:
        # ── 测试模式（原有测试代码） ──
        print("=" * 60)
        print("L0市场阶段识别器测试")
        print("=" * 60)
        
        print("\n【测试1：牛市特征】")
        detector = MarketPhaseDetector()
        result = detector.detect_market_phase(ma20=4200, ma60=3900, rsi14=65, current_price=4250)
        print(detector.format_phase_report(result))
        
        print("\n【测试2：熊市特征】")
        result = detector.detect_market_phase(ma20=3700, ma60=4100, rsi14=35, current_price=3650)
        print(detector.format_phase_report(result))
        
        print("\n【测试3：震荡市特征】")
        result = detector.detect_market_phase(ma20=4000, ma60=3950, rsi14=50, current_price=4020)
        print(detector.format_phase_report(result))
        
        print("\n【测试4：仓位建议】")
        suggestion = detector.get_position_suggestion("bull", 0.65)
        print(f"当前仓位: {suggestion['current_position']:.0%}")
        print(f"仓位状态: {suggestion['status']}")
        print(f"建议: {suggestion['suggestion']}")
        
        print("\n【测试5：从数据库判断】")
        result = detect_market_phase_from_db("sh000300")
        print(detector.format_phase_report(result))
        
        print("\n" + "=" * 60)
        print("测试完成")
        print("=" * 60)
