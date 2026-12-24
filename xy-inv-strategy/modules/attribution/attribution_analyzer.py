#!/usr/bin/env python3
"""
归因分析模块 - 分析股票涨跌原因

功能：
1. 技术面归因：技术指标、趋势、成交量等
2. 基本面归因：财务数据、业绩、行业等（简化版）
3. 市场面归因：大盘走势、板块轮动等
4. 情绪面归因：市场情绪、投资者情绪等
"""

import os
import sys
import json
from datetime import datetime
from typing import Dict, List, Tuple

# 添加项目根目录到Python路径
_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)
_project_root = os.path.dirname(_parent_dir)
sys.path.insert(0, _project_root)

# 从backtest_engine_v3导入技术指标函数
from skills.xy_inv_strategy.modules.strategy.backtest_engine_v3 import BacktestEngineV3

# 创建引擎实例用于计算技术指标
_engine = BacktestEngineV3()

def calc_ma(prices: List[float], period: int) -> List[float]:
    """计算均线"""
    return _engine.calc_ma(prices, period)

def calc_rsi(prices: List[float], period: int = 14) -> List[float]:
    """计算RSI"""
    return _engine.calc_rsi(prices, period)

def calc_macd(prices: List[float]) -> List[Tuple]:
    """
    计算MACD（简化版）
    返回: [(DIF, DEA, MACD), ...]
    """
    if len(prices) < 35:
        return []
    
    # 计算EMA12和EMA26
    ema12 = []
    ema26 = []
    multiplier12 = 2 / (12 + 1)
    multiplier26 = 2 / (26 + 1)
    
    # 初始EMA使用第一天的价格
    ema12.append(prices[0])
    ema26.append(prices[0])
    
    for i in range(1, len(prices)):
        ema12.append((prices[i] - ema12[-1]) * multiplier12 + ema12[-1])
        ema26.append((prices[i] - ema26[-1]) * multiplier26 + ema26[-1])
    
    # 计算DIF
    dif = [ema12[i] - ema26[i] for i in range(len(prices))]
    
    # 计算DEA（DIF的9日EMA）
    dea = []
    multiplier9 = 2 / (9 + 1)
    dea.append(dif[0])
    for i in range(1, len(dif)):
        dea.append((dif[i] - dea[-1]) * multiplier9 + dea[-1])
    
    # 计算MACD
    macd = [(dif[i] - dea[i]) * 2 for i in range(len(dif))]
    
    # 返回最近的数据
    result = []
    for i in range(len(dif)):
        result.append((dif[i], dea[i], macd[i]))
    
    return result

from skills.xy_inv_market_data.modules.macro.sentiment_v2 import load_latest_sentiment as get_latest_sentiment

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "daily")


class AttributionAnalyzer:
    """归因分析器"""
    
    def __init__(self, symbol: str, code: str = None):
        self.symbol = symbol
        self.code = code
        self.data = self._load_data()
    
    def _load_data(self) -> List[Dict]:
        """加载股票数据（从SQLite数据库读取）"""
        # 从SQLite数据库读取
        try:
            from db_helper import MarketKlinesDB
            data = MarketKlinesDB.get_klines(self.symbol, limit=1000)
            if data:
                return data
        except:
            pass
        
        # 如果SQLite中没有数据，返回空列表
        return []
    
    def analyze_technical_factors(self) -> Dict:
        """
        分析技术面因素
        
        Returns:
            {
                "score": 0-100,
                "factors": [
                    {"name": "趋势", "value": "多头", "contribution": 20},
                    ...
                ]
            }
        """
        if not self.data or len(self.data) < 60:
            return {"score": 50, "factors": []}
        
        factors = []
        total_score = 50
        
        closes = [d['close'] for d in self.data]
        latest_price = closes[-1]
        prev_price = closes[-2]
        change_pct = (latest_price / prev_price - 1) * 100
        
        # 1. 趋势分析
        ma5 = sum(closes[-5:]) / 5
        ma20 = sum(closes[-20:]) / 20
        ma60 = sum(closes[-60:]) / 60
        
        if latest_price > ma5 > ma20 > ma60:
            trend = "多头排列"
            contribution = 20
        elif latest_price < ma5 < ma20 < ma60:
            trend = "空头排列"
            contribution = -20
        elif latest_price > ma20:
            trend = "站上20日线"
            contribution = 10
        else:
            trend = "跌破20日线"
            contribution = -10
        
        factors.append({
            "name": "趋势",
            "value": trend,
            "contribution": contribution
        })
        total_score += contribution
        
        # 2. RSI分析
        rsi_values = calc_rsi(closes, 14)
        current_rsi = rsi_values[-1] if rsi_values else 50
        
        if current_rsi > 70:
            rsi_status = "超买"
            contribution = -10
        elif current_rsi < 30:
            rsi_status = "超卖"
            contribution = 10
        else:
            rsi_status = "正常"
            contribution = 0
        
        factors.append({
            "name": "RSI",
            "value": f"{current_rsi:.1f} ({rsi_status})",
            "contribution": contribution
        })
        total_score += contribution
        
        # 3. MACD分析
        macd_data = calc_macd(closes)
        if macd_data:
            dif, dea, macd = macd_data[-1]
            prev_dif, prev_dea, _ = macd_data[-2] if len(macd_data) > 1 else (dif, dea, 0)
            
            if dif > dea and prev_dif <= prev_dea:
                macd_status = "金叉"
                contribution = 15
            elif dif < dea and prev_dif >= prev_dea:
                macd_status = "死叉"
                contribution = -15
            elif dif > dea:
                macd_status = "多头"
                contribution = 5
            else:
                macd_status = "空头"
                contribution = -5
        else:
            macd_status = "无数据"
            contribution = 0
        
        factors.append({
            "name": "MACD",
            "value": macd_status,
            "contribution": contribution
        })
        total_score += contribution
        
        # 4. 成交量分析
        volumes = [d.get('volume', 0) for d in self.data[-20:]]
        if volumes:
            avg_volume = sum(volumes[:-1]) / len(volumes[:-1])
            current_volume = volumes[-1]
            
            if current_volume > avg_volume * 1.5:
                volume_status = "放量"
                contribution = 5 if change_pct > 0 else -5
            elif current_volume < avg_volume * 0.5:
                volume_status = "缩量"
                contribution = -5
            else:
                volume_status = "正常"
                contribution = 0
        else:
            volume_status = "无数据"
            contribution = 0
        
        factors.append({
            "name": "成交量",
            "value": volume_status,
            "contribution": contribution
        })
        total_score += contribution
        
        return {
            "score": max(0, min(100, total_score)),
            "factors": factors
        }
    
    def analyze_market_factors(self) -> Dict:
        """
        分析市场面因素
        
        Returns:
            {
                "score": 0-100,
                "factors": [...]
            }
        """
        factors = []
        total_score = 50
        
        # 获取市场情绪
        sentiment = get_latest_sentiment()
        
        if sentiment:
            up = sentiment.get('up', 0)
            down = sentiment.get('down', 0)
            total = sentiment.get('total', 1)
            
            # 市场涨跌比
            if up > down * 1.5:
                market_status = "强势"
                contribution = 15
            elif down > up * 1.5:
                market_status = "弱势"
                contribution = -15
            else:
                market_status = "震荡"
                contribution = 0
            
            factors.append({
                "name": "大盘走势",
                "value": market_status,
                "contribution": contribution
            })
            total_score += contribution
        else:
            factors.append({
                "name": "大盘走势",
                "value": "数据不足",
                "contribution": 0
            })
        
        return {
            "score": max(0, min(100, total_score)),
            "factors": factors
        }
    
    def analyze(self) -> Dict:
        """
        综合归因分析
        
        Returns:
            {
                "symbol": "股票代码",
                "attribution": {
                    "technical": {...},
                    "market": {...},
                    "overall_score": 0-100,
                    "summary": "归因总结"
                }
            }
        """
        if not self.data:
            return {
                "symbol": self.symbol,
                "error": "数据不足"
            }
        
        # 技术面分析
        technical = self.analyze_technical_factors()
        
        # 市场面分析
        market = self.analyze_market_factors()
        
        # 综合评分
        overall_score = (technical['score'] * 0.7 + market['score'] * 0.3)
        
        # 生成总结
        summary_parts = []
        
        for factor in technical['factors']:
            if factor['contribution'] != 0:
                summary_parts.append(f"{factor['name']}{factor['value']}")
        
        for factor in market['factors']:
            if factor['contribution'] != 0:
                summary_parts.append(f"{factor['name']}{factor['value']}")
        
        summary = "、".join(summary_parts) if summary_parts else "无明显驱动因素"
        
        return {
            "symbol": self.symbol,
            "timestamp": datetime.now().isoformat(),
            "attribution": {
                "technical": technical,
                "market": market,
                "overall_score": round(overall_score, 1),
                "summary": summary
            }
        }


def analyze_stock_attribution(symbol: str, code: str = None) -> Dict:
    """
    分析单只股票的涨跌归因
    
    Args:
        symbol: 股票代码
        code: 股票代码（可选，用于匹配数据文件）
    
    Returns:
        归因分析结果
    """
    analyzer = AttributionAnalyzer(symbol, code)
    return analyzer.analyze()


def generate_attribution_report(symbols: List[str]) -> str:
    """
    生成归因分析报告
    
    Args:
        symbols: 股票列表
    
    Returns:
        报告文本
    """
    lines = []
    lines.append("=" * 60)
    lines.append("📊 股票涨跌归因分析报告")
    lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 60)
    
    for symbol in symbols:
        result = analyze_stock_attribution(symbol)
        
        if 'error' in result:
            lines.append(f"\n❌ {symbol}: {result['error']}")
            continue
        
        attr = result['attribution']
        lines.append(f"\n📌 {symbol}")
        lines.append(f"  综合评分: {attr['overall_score']}分")
        lines.append(f"  归因总结: {attr['summary']}")
        
        # 技术面因素
        lines.append(f"\n  📈 技术面因素:")
        for factor in attr['technical']['factors']:
            contribution_emoji = "🟢" if factor['contribution'] > 0 else "🔴" if factor['contribution'] < 0 else "⚪"
            lines.append(f"    {contribution_emoji} {factor['name']}: {factor['value']} ({factor['contribution']:+d})")
        
        # 市场面因素
        lines.append(f"\n  🌐 市场面因素:")
        for factor in attr['market']['factors']:
            contribution_emoji = "🟢" if factor['contribution'] > 0 else "🔴" if factor['contribution'] < 0 else "⚪"
            lines.append(f"    {contribution_emoji} {factor['name']}: {factor['value']} ({factor['contribution']:+d})")
    
    lines.append("\n" + "=" * 60)
    
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        symbol = sys.argv[1]
        result = analyze_stock_attribution(symbol)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        # 默认分析几只标的
        symbols = ["腾讯控股", "宁德时代", "阿里巴巴"]
        report = generate_attribution_report(symbols)
        print(report)
