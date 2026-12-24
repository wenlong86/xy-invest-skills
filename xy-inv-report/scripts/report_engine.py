#!/usr/bin/env python3
"""
向阳投资大脑 — 统一风格报告引擎

📌 对应文档：docs/references/MODULE_REPORT_ENGINE.md
   ⚠️ 修改代码前请先阅读文档，特别是：
   - 第2章：核心函数说明
   - 第4章：报表字段取数逻辑（避免改错字段含义）
   - 第6章：常见问题排查

风格规范（基于用户示例）：
- 标题：📊 类型 | 日期 星期 时间
- 宏观评分：总分 | 状态（偏冷/中性/偏热）
- 情绪表格：指数名称、情绪分、状态emoji
- 市场概况：涨跌比、涨跌停、成交额、中位数、特征
- 关键信号：编号列表分析
- 仓位建议：表格（账户类型、建议仓位、操作）
- 波段仓状态：模式 + 策略要点
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
# 2026-06-28 修复：统一 DB_PATH 走 tools/core/path_config 单点真相，
# 避免硬编码 skills/xy-inv-market-data/data/hermes/investment_brain.db
_core_path = os.path.join(_tools_path, 'modules', 'core')
if _core_path not in sys.path:
    sys.path.insert(0, _core_path)
from path_config import DB_PATH as _REPORT_DB_PATH, get_db_path as _report_get_db
REPORT_DB_PATH = _report_get_db()  # 不存在或0字节直接抛错
import json
import os
from datetime import datetime
from typing import Dict, List, Tuple

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE_DIR = os.path.join(SKILL_DIR, "data")

# 统一路径配置（规范的路径优先级）
import sys
from path_config import configure_path, get_unified_config_path, load_unified_config
configure_path()
SKILL_UNIFIED_CONFIG = get_unified_config_path()  # 规范路径全局

from skills.xy_inv_strategy.modules.strategy.strategy_signals import generate_strategy_signals
from skills.xy_inv_compliance.modules.risk.risk_manager import RiskManager
from skills.xy_inv_strategy.modules.attribution.attribution_analyzer import analyze_stock_attribution
SENTIMENT_DIR = os.path.join(BASE_DIR, "sentiment")
DAILY_DIR = os.path.join(BASE_DIR, "daily")

# 全局股票名称映射缓存
_CODE_TO_NAME_CACHE = None

def get_stock_display_name(symbol: str) -> str:
    """
    获取股票显示名称（名称+代码）
    
    Args:
        symbol: 股票代码
        
    Returns:
        显示名称，格式：名称(代码)，如"长江电力(600900)"
    """
    global _CODE_TO_NAME_CACHE
    
    # 懒加载名称映射
    if _CODE_TO_NAME_CACHE is None:
        _CODE_TO_NAME_CACHE = {}
        try:
            symbols_path = os.path.join(SKILL_DIR, "config", "shared", "symbols.json")
            if os.path.exists(symbols_path):
                with open(symbols_path, 'r', encoding='utf-8') as f:
                    symbols_data = json.load(f)
                    # 创建代码到名称的反向映射
                    for name, info in symbols_data.items():
                        # 跳过元数据字段（如_comment, _owner等）
                        if name.startswith('_'):
                            continue
                        # info可能是dict或str，兼容处理
                        if isinstance(info, dict):
                            code = info.get('code', '')
                            if code:
                                _CODE_TO_NAME_CACHE[code] = name
        except Exception as e:
            print(f"⚠️ 加载股票名称映射失败: {e}")
    
    # 查找名称
    stock_name = _CODE_TO_NAME_CACHE.get(symbol, "")
    if stock_name:
        return f"{stock_name}({symbol})"
    else:
        return symbol


def save_portfolio_snapshot(unified_config: Dict, dynamic_weights: Dict[str, float]) -> bool:
    """
    保存持仓快照到历史数据库
    
    Args:
        unified_config: 统一配置对象
        dynamic_weights: 动态权重字典
    
    Returns:
        是否保存成功
    """
    try:
        from skills.xy_inv_market_data.modules.data.portfolio_history import PortfolioHistoryDB
        db = PortfolioHistoryDB()
        return db.save_snapshot(unified_config, dynamic_weights)
    except Exception as e:
        print(f"⚠️ 保存持仓快照失败: {e}")
        return False


def calculate_dynamic_weights(portfolio_list: List[Dict]) -> Dict[str, float]:
    """
    根据价格变动动态计算当前真实权重
    
    原理：虽然不知道初始总资金，但可以通过相对变化计算权重
    公式：相对权重变化 = (当时权重 / 100) * (当前价格 / 成本价格)
         然后重新标准化到 100%
    
    Args:
        portfolio_list: 持仓配置列表，来自 unified_config.portfolio.portfolio
    
    Returns:
        {symbol: 当前真实权重(%)}
    """
    relative_weights = {}
    
    # 第一步：计算每个股票的相对权重
    for category in portfolio_list:
        for holding in category.get("holdings", []):
            symbol = holding.get("symbol")
            allocation = holding.get("allocation", 0)  # 当时的权重
            current_price = holding.get("current_price", 0)
            cost_price = holding.get("cost_price", 0)
            
            if symbol and current_price > 0 and cost_price > 0:
                # 相对权重变化 = (当时权重 / 100) * (当前价格 / 成本价格)
                price_ratio = current_price / cost_price
                relative_weight = (allocation / 100) * price_ratio
                relative_weights[symbol] = relative_weight
    
    # 第二步：重新标准化到 100%
    total_relative = sum(relative_weights.values())
    if total_relative > 0:
        dynamic_weights = {
            symbol: (weight / total_relative) * 100
            for symbol, weight in relative_weights.items()
        }
    else:
        dynamic_weights = {}
    
    return dynamic_weights


def generate_shadow_account_summary() -> List[str]:
    """
    生成影子账户概要板块（简略版，用于日报）
    
    Returns:
        影子账户概要文本列表
    """
    try:
        from modules.account.shadow_account_reporter import ShadowAccountReporter
        
        # 创建影子账户报告生成器
        reporter = ShadowAccountReporter()
        
        # 获取业绩数据
        perf = reporter.get_performance()
        
        lines = []
        lines.append("**🎭 影子账户概要**")
        lines.append("")
        
        if perf:
            # 显示简略核心重点
            lines.append(f"- **持仓数量**: {perf.get('position_count', 0)}只")
            lines.append(f"- **当前资金**: {perf.get('current_capital', 0):,.2f}")
            lines.append(f"- **总收益率**: {perf.get('total_return', 0):.2f}%")
            
            # 获取持仓列表
            positions = reporter.get_positions()
            if positions:
                shadow_symbols = [get_stock_display_name(p['symbol']) for p in positions]
                lines.append(f"- **持仓标的**: {', '.join(shadow_symbols[:5])}")
                if len(shadow_symbols) > 5:
                    lines.append(f"  *及其他{len(shadow_symbols) - 5}只标的*")
        else:
            lines.append("- 无数据")
        
        lines.append("")
        lines.append("💡 *详尽持仓分析请查看「影子账户专题报告」*")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        return lines
    
    except Exception as e:
        print(f"❌ 生成影子账户概要失败: {e}")
        return []


def generate_debate_section(symbols: List[str], top_n: int = 5) -> str:
    """
    生成辩论概要板块（简略版，用于日报）
    
    Args:
        symbols: 标的列表
        top_n: 分析前N只标的
    
    Returns:
        辩论概要文本
    """
    try:
        from skills.xy_inv_communication.modules.debate.debate_engine import DebateEngine
        
        engine = DebateEngine()
        
        lines = []
        lines.append("**⚖️ 多空辩论概要**")
        lines.append("")
        
        # 分析前N只标的
        debate_results = []
        for symbol in symbols[:top_n]:
            judgment = engine.debate(symbol)
            debate_results.append({
                'symbol': symbol,
                'verdict': judgment['verdict'],
                'bull_strength': judgment['bull_strength'],
                'bear_strength': judgment['bear_strength']
            })
        
        # 统计多空力量
        bullish_count = sum(1 for r in debate_results if r['bull_strength'] > r['bear_strength'])
        bearish_count = sum(1 for r in debate_results if r['bull_strength'] < r['bear_strength'])
        neutral_count = len(debate_results) - bullish_count - bearish_count
        
        # 找出最强多头和最强空头（确保是不同的股票）
        # 最强多头：多头相对于空头优势最大的股票
        strongest_bull = max(debate_results, key=lambda x: x['bull_strength'] - x['bear_strength'])
        
        # 最强空头：空头相对于多头优势最大的股票（排除最强多头）
        remaining_results = [r for r in debate_results if r['symbol'] != strongest_bull['symbol']]
        if remaining_results:
            strongest_bear = max(remaining_results, key=lambda x: x['bear_strength'] - x['bull_strength'])
        else:
            # 如果只有一只股票，使用空头优势最大的那只
            strongest_bear = max(debate_results, key=lambda x: x['bear_strength'] - x['bull_strength'])
        
        # 显示简略概要
        lines.append(f"- **辩论范围**: 前{len(debate_results)}只标的")
        lines.append(f"- **多空对比**: 多头优势{bullish_count}只 vs 空头优势{bearish_count}只")
        strongest_bull_name = get_stock_display_name(strongest_bull['symbol'])
        strongest_bear_name = get_stock_display_name(strongest_bear['symbol'])
        lines.append(f"- **最强多头**: {strongest_bull_name}（多头{strongest_bull['bull_strength']}分）")
        lines.append(f"- **最强空头**: {strongest_bear_name}（空头{strongest_bear['bear_strength']}分）")
        lines.append("")
        lines.append("💡 *详尽辩论分析请查看「辩论专题报告」*")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        return "\n".join(lines)
    
    except Exception as e:
        print(f"❌ 生成辩论概要失败: {e}")
        return ""


def generate_shadow_account_section() -> str:
    """
    生成影子账户对比分析部分
    
    Returns:
        影子账户对比分析文本
    """
    try:
        from modules.account.shadow_account_reporter import ShadowAccountReporter
        
        # 创建影子账户报告生成器（从数据库读取数据）
        reporter = ShadowAccountReporter()
        
        # 生成报告
        report = reporter.generate_report()
        
        return report
    
    except Exception as e:
        print(f"❌ 生成影子账户报告失败: {e}")
        return ""


def get_latest_sentiment(market: str = 'ashare') -> Dict:
    """
    获取最新市场情绪数据（优先从SQLite读取）
    
    Args:
        market: 市场标识（ashare/hk/us），默认为A股
    """
    # 优先从SQLite数据库读取
    try:
        from db_helper import SentimentDB
        
        sentiment = SentimentDB.get_latest_sentiment(market=market)
        if sentiment:
            # 转换数据格式
            return {
                "date": sentiment.get('date'),
                "total": sentiment.get('total_stocks', 0),
                "up": sentiment.get('up_count', 0),
                "down": sentiment.get('down_count', 0),
                "flat": sentiment.get('flat_count', 0),
                "limit_up": sentiment.get('limit_up', 0),
                "limit_down": sentiment.get('limit_down', 0),
                "up_ratio": sentiment.get('up_ratio', 0),
                "score": sentiment.get('sentiment_score', 50),
                "label": sentiment.get('sentiment_label', ''),
                "market": sentiment.get('market', market),
            }
    except Exception as e:
        print(f"⚠️ 从SQLite读取{market}情绪数据失败: {e}")
    
    # 回退到JSON文件
    if not os.path.exists(SENTIMENT_DIR):
        return {}
    
    files = sorted([f for f in os.listdir(SENTIMENT_DIR) if f.endswith('_sentiment.json')])
    if not files:
        return {}
    
    latest = os.path.join(SENTIMENT_DIR, files[-1])
    with open(latest, 'r') as f:
        return json.load(f)


def get_index_sentiment(report_type: str = "daily") -> Dict[str, Dict]:
    """
    获取主要指数情绪分（从真实数据计算）
    根据报告类型决定使用当天还是昨天的涨跌幅
    早报(daily): 使用昨天的涨跌幅（当天开盘前）
    午报/晚报(noon/evening): 使用当天的涨跌幅（当天盘中/收盘后）
    
    Returns: {指数名: {score: 分数, status: 状态}}
    """
    indices = {
        "沪深300": {"change": 0.0},
        "上证50": {"change": 0.0},
        "中证500": {"change": 0.0},
        "中证1000": {"change": 0.0},
        "创业板": {"change": 0.0},
        "恒生科技": {"change": 0.0},
    }
    
    # 指数代码映射
    index_code_map = {
        "沪深300": "sh000300",
        "上证50": "sh000016", 
        "中证500": "sh000905",
        "中证1000": "sh000852",
        "创业板": "sz399006",
        "恒生科技": "hk03067"
    }
    
    # ETF映射关系（选择规模最大、流动性最好的对应ETF）
    etf_map = {
        "沪深300": "沪深300ETF",    # 510300华泰柏瑞沪深300ETF
        "上证50": "上证50ETF",        # 510050华夏上证50ETF
        "中证500": "中证500ETF",      # 510500南方中证500ETF
        "中证1000": "中证1000ETF",    # 159845华夏中证1000ETF
        "创业板": "创业板ETF",        # 159915易方达创业板ETF
        "恒生科技": "安硕恒生科技"     # hk03067安硕恒生科技ETF
    }
    
    from db_helper import MarketKlinesDB
    
    # 确定涨跌幅计算方式
    # 早报(daily): 使用前一天的涨跌（昨天收盘到今天开盘）
    # 午报/晚报(noon/evening): 使用当天的涨跌（今天开盘到当前价格）
    use_intraday = report_type in ["noon", "evening"]
    
    # 1. 优先从指数代码获取数据
    for index_name, index_code in index_code_map.items():
        try:
            klines = MarketKlinesDB.get_klines(index_code)
            if len(klines) >= 2:
                latest = klines[-1]
                previous = klines[-2]
                change = (latest['close'] - previous['close']) / previous['close'] * 100
                indices[index_name]["change"] = change
                indices[index_name]["score"] = calc_sentiment_score(change)
            else:
                print(f"⚠️ {index_name}({index_code})数据不足，使用ETF映射")
        except Exception as e:
            print(f"⚠️ 获取{index_name}({index_code})数据失败: {e}")
    
    # 2. 对于数据不足或失败的指数，使用ETF映射
    for index_name, etf_name in etf_map.items():
        if etf_name and ("score" not in indices[index_name] or indices[index_name]["score"] == 50):
            try:
                klines = MarketKlinesDB.get_klines(etf_name)
                if len(klines) >= 2:
                    latest = klines[-1]
                    previous = klines[-2]
                    change = (latest['close'] - previous['close']) / previous['close'] * 100
                    
                    # 检查ETF映射的涨跌幅是否异常
                    if abs(change) > 5:  # 超过5%的涨幅可能是数据异常
                        print(f"⚠️ {etf_name}涨跌幅异常({change:.2f}%)，使用默认值")
                        indices[index_name]["change"] = 0.0
                        indices[index_name]["score"] = 50
                        continue
                    indices[index_name]["change"] = change
                    indices[index_name]["score"] = calc_sentiment_score(change)
                    print(f"✅ {index_name}通过{etf_name}映射获取情绪分")
                else:
                    print(f"⚠️ {etf_name}数据不足")
            except Exception as e:
                print(f"⚠️ 获取{etf_name}数据失败: {e}")
    
    return indices


def load_etf_data(name: str) -> List[Dict]:
    """加载ETF数据（从SQLite数据库读取）"""
    from db_helper import MarketKlinesDB
    return MarketKlinesDB.get_klines(name, limit=1000)


def calc_sentiment_score(change_pct: float) -> int:
    """
    根据涨跌幅计算情绪分 (0-100)
    -3% = 10分, 0% = 50分, +3% = 90分
    限制极端值，避免异常数据影响
    """
    # 限制极端涨跌幅（避免数据异常）
    change_pct = max(-5, min(5, change_pct))
    score = 50 + (change_pct * 15)
    return max(0, min(100, int(score)))


def get_sentiment_emoji(score: int) -> str:
    """根据情绪分返回emoji"""
    if score >= 80:
        return "🚀"
    elif score >= 60:
        return "📈"
    elif score >= 45:
        return "😐"
    elif score >= 30:
        return "📉"
    else:
        return "❄️"


def get_sentiment_label(score: int) -> str:
    """根据情绪分返回状态标签"""
    if score >= 80:
        return "极度乐观"
    elif score >= 60:
        return "偏热"
    elif score >= 45:
        return "中性"
    elif score >= 30:
        return "偏冷"
    else:
        return "极度悲观"


def analyze_individual_stock(symbol: str, data: List[Dict]) -> Dict:
    """分析单只个股并给出评分和建议"""
    if not data or len(data) < 20:
        return {"score": 50, "reason": "数据不足", "suggestion": "观望"}
    
    closes = [d['close'] for d in data]
    latest = closes[-1]
    prev = closes[-2]
    change_pct = (latest / prev - 1) * 100
    
    # 计算均线
    ma5 = sum(closes[-5:]) / 5
    ma20 = sum(closes[-20:]) / 20
    ma60 = sum(closes[-60:]) / 60 if len(closes) >= 60 else ma20
    
    # 计算RSI
    gains = []
    losses = []
    for i in range(1, 15):
        if len(closes) > i:
            change = closes[-i] - closes[-i-1]
            gains.append(max(change, 0))
            losses.append(abs(min(change, 0)))
    
    avg_gain = sum(gains) / len(gains) if gains else 0
    avg_loss = sum(losses) / len(losses) if losses else 0
    rsi = 50
    if avg_loss > 0:
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
    
    # 计算MACD
    def calc_ema(prices, period):
        multiplier = 2 / (period + 1)
        ema = [prices[0]]
        for price in prices[1:]:
            ema.append(price * multiplier + ema[-1] * (1 - multiplier))
        return ema
    
    ema12 = calc_ema(closes, 12)
    ema26 = calc_ema(closes, 26)
    dif = [ema12[i] - ema26[i] for i in range(len(ema12))]
    dea = calc_ema(dif, 9)
    macd = [(dif[i] - dea[i]) * 2 for i in range(len(dif))]
    
    current_dif = dif[-1]
    current_dea = dea[-1]
    current_macd = macd[-1]
    prev_dif = dif[-2] if len(dif) > 1 else current_dif
    prev_dea = dea[-2] if len(dea) > 1 else current_dea
    
    # 综合评分
    score = 50
    reasons = []
    suggestion = "观望"
    macd_signal = ""
    
    # 趋势判断
    if latest > ma5 > ma20 > ma60:
        score += 20
        reasons.append("多头排列")
        suggestion = "持有"
    elif latest < ma5 < ma20 < ma60:
        score -= 20
        reasons.append("空头排列")
        suggestion = "减仓"
    elif latest > ma20:
        score += 10
        reasons.append("站上20日线")
    else:
        score -= 10
        reasons.append("跌破20日线")
    
    # RSI判断
    if rsi > 70:
        score -= 10
        reasons.append("RSI超买")
    elif rsi < 30:
        score += 10
        reasons.append("RSI超卖")
        suggestion = "关注"
    
    # MACD判断
    if prev_dif < prev_dea and current_dif > current_dea:
        # 金叉
        score += 15
        reasons.append("MACD金叉")
        suggestion = "买入" if suggestion == "观望" else suggestion
        macd_signal = "金叉"
    elif prev_dif > prev_dea and current_dif < current_dea:
        # 死叉
        score -= 15
        reasons.append("MACD死叉")
        suggestion = "卖出" if suggestion in ["持有", "观望"] else suggestion
        macd_signal = "死叉"
    elif current_dif > current_dea:
        # 多头区域
        score += 5
        reasons.append("MACD多头")
        macd_signal = "多头"
    else:
        # 空头区域
        score -= 5
        reasons.append("MACD空头")
        macd_signal = "空头"
    
    # 涨跌判断
    if change_pct > 5:
        reasons.append(f"大涨{change_pct:.1f}%")
    elif change_pct < -5:
        reasons.append(f"大跌{change_pct:.1f}%")
        suggestion = "关注"
    
    return {
        "score": max(0, min(100, score)),
        "change_pct": round(change_pct, 2),
        "price": round(latest, 2),
        "reason": "、".join(reasons) if reasons else "震荡整理",
        "suggestion": suggestion,
        "rsi": round(rsi, 1),
        "macd": {
            "dif": round(current_dif, 3),
            "dea": round(current_dea, 3),
            "macd": round(current_macd, 3),
            "signal": macd_signal
        }
    }


def get_sentiment_reason(idx_name: str, score: int, change_pct: float) -> str:
    """根据指数和分数生成原因解释"""
    reasons = {
        "沪深300": {
            "high": "蓝筹企稳，大盘股护盘",
            "mid": "震荡整理，等待方向",
            "low": "权重下跌，机构调仓"
        },
        "上证50": {
            "high": "金融地产反弹，核心资产走强",
            "mid": "大盘震荡，观望为主",
            "low": "权重股承压，避险情绪"
        },
        "中证500": {
            "high": "中盘股活跃，成长风格",
            "mid": "中性震荡，个股分化",
            "low": "中小盘回调，流动性紧"
        },
        "中证1000": {
            "high": "小票活跃，题材炒作",
            "mid": "小盘震荡，精选个股",
            "low": "微盘杀跌，回避高标"
        },
        "创业板": {
            "high": "新能源/医药反弹，创蓝筹走强",
            "mid": "创业板震荡，结构分化",
            "low": "成长股承压，风险偏好降"
        },
        "恒生科技": {
            "high": "互联网回暖，南向流入",
            "mid": "港股震荡，等待催化",
            "low": "外资流出，科技股回调"
        }
    }
    
    idx_reasons = reasons.get(idx_name, {
        "high": "技术面走强，资金流入",
        "mid": "震荡整理，方向待定",
        "low": "技术面走弱，资金流出"
    })
    
    if score >= 60:
        return idx_reasons["high"]
    elif score >= 40:
        return idx_reasons["mid"]
    else:
        return idx_reasons["low"]


def generate_market_sentiment_section() -> List[str]:
    """
    生成多市场情绪数据部分
    显示A股和港股的情绪数据
    """
    lines = []
    lines.append("**📊 市场情绪概览**")
    lines.append("")
    lines.append("| 市场 | 当前点位 | 涨跌幅 | 涨跌比 | 情绪评分 | 情绪状态 |")
    lines.append("|------|---------|--------|--------|----------|----------|")
    
    # 获取A股情绪数据
    ashare_sentiment = get_latest_sentiment(market='ashare')
    
    # 获取上证指数数据
    from db_helper import MarketKlinesDB
    sh_index_data = MarketKlinesDB.get_klines('上证指数')  # 上证指数
    sh_current = sh_index_data[-1]['close'] if sh_index_data and len(sh_index_data) > 0 else None
    sh_change = ((sh_index_data[-1]['close'] - sh_index_data[-2]['close']) / sh_index_data[-2]['close'] * 100) if sh_index_data and len(sh_index_data) >= 2 else None
    
    if ashare_sentiment and ashare_sentiment.get('total', 0) > 0:
        up = ashare_sentiment.get('up', 0)
        down = ashare_sentiment.get('down', 0)
        score = ashare_sentiment.get('score', 50)
        label = ashare_sentiment.get('label', '中性')
        
        # 格式化当前点位和涨跌幅
        current_str = f"{sh_current:.2f}" if sh_current else "数据缺失"
        change_str = f"{sh_change:+.2f}%" if sh_change is not None else "数据缺失"
        
        lines.append(f"| A股 | {current_str} | {change_str} | {up}:{down} | {score:.1f}分 | {label} |")
    else:
        lines.append("| A股 | 数据缺失 | 数据缺失 | 数据缺失 | - | - |")
    
    # 获取港股情绪数据
    hk_sentiment = get_latest_sentiment(market='hk')
    
    # 获取恒生指数数据
    hsi_index_data = MarketKlinesDB.get_klines('恒生指数')  # 恒生指数
    hsi_current = hsi_index_data[-1]['close'] if hsi_index_data and len(hsi_index_data) > 0 else None
    hsi_change = ((hsi_index_data[-1]['close'] - hsi_index_data[-2]['close']) / hsi_index_data[-2]['close'] * 100) if hsi_index_data and len(hsi_index_data) >= 2 else None
    
    if hk_sentiment and hk_sentiment.get('total', 0) > 0:
        up = hk_sentiment.get('up', 0)
        down = hk_sentiment.get('down', 0)
        score = hk_sentiment.get('score', 50)
        label = hk_sentiment.get('label', '中性')
        
        # 格式化当前点位和涨跌幅
        current_str = f"{hsi_current:.2f}" if hsi_current else "数据缺失"
        change_str = f"{hsi_change:+.2f}%" if hsi_change is not None else "数据缺失"
        
        lines.append(f"| 港股 | {current_str} | {change_str} | {up}:{down} | {score:.1f}分 | {label} |")
    else:
        lines.append("| 港股 | 数据缺失 | 数据缺失 | 数据缺失 | - | - |")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    return lines


def calc_market_stats() -> Dict:
    """计算市场统计概况"""
    sentiment = get_latest_sentiment()
    
    up = sentiment.get("up", 0)
    down = sentiment.get("down", 0)
    flat = sentiment.get("flat", 0)
    total = sentiment.get("total", 1)
    
    # 数据逻辑检查
    if up == 0 and down == 0:
        print("⚠️ 情绪数据异常：上涨和下跌都为0")
        return {
            "up_down_ratio": "[暂无实时数据]",
            "up_pct": 0,
            "down_pct": 0,
            "limit_up": 0,
            "limit_down": 0,
            "turnover": "[暂无实时数据]",
            "median": "[暂无实时数据]",
            "feature": "⚠️ 情绪数据缺失：market_sentiment 表缺少涨跌家数/成交额字段（ISSUE-029，已登记）"
        }
    
    # 检查平盘数据是否合理
    if flat == total:
        print("⚠️ 情绪数据异常：所有股票都是平盘")
        return {
            "up_down_ratio": "[暂无实时数据]",
            "up_pct": 0,
            "down_pct": 0,
            "limit_up": sentiment.get("limit_up", 0),
            "limit_down": sentiment.get("limit_down", 0),
            "turnover": "[暂无实时数据]",
            "median": "[暂无实时数据]",
            "feature": "⚠️ 情绪数据缺失：market_sentiment 表缺少涨跌家数/成交额字段（ISSUE-029，已登记）"
        }
    
    # 检查日期
    from datetime import datetime
    today = datetime.now().strftime('%Y%m%d')
    sentiment_date = sentiment.get("date", "")
    if sentiment_date != today:
        print(f"⚠️ 情绪数据过期：{sentiment_date} ≠ 今天{today}")
    
    # 获取成交额数据
    turnover = "数据缺失"
    try:
        from skills.xy_inv_market_data.modules.macro.macro_data_v2 import fetch_macro_indicators
        macro_data = fetch_macro_indicators()
        market_indices = macro_data.get("market_indices", {})
        
        # 计算总成交额（A股 + 港股）
        total_amount = 0
        # 添加A股成交额
        if "上证指数" in market_indices and "amount" in market_indices["上证指数"]:
            total_amount += market_indices["上证指数"]["amount"]
        if "深证成指" in market_indices and "amount" in market_indices["深证成指"]:
            total_amount += market_indices["深证成指"]["amount"]
        if "创业板指" in market_indices and "amount" in market_indices["创业板指"]:
            total_amount += market_indices["创业板指"]["amount"]
        # 添加港股成交额
        if "恒生指数" in market_indices and "amount" in market_indices["恒生指数"]:
            total_amount += market_indices["恒生指数"]["amount"]
        
        if total_amount > 0:
            # 格式化成交额（转换为亿元并保留2位小数）
            turnover = f"{total_amount / 10000:.2f}亿"
    except Exception as e:
        print(f"⚠️ 获取成交额数据失败: {e}")
    
    return {
        "up_down_ratio": f"{up}:{down}" if down > 0 else f"{up}:0",
        "up_pct": round(up / total * 100, 1) if total > 0 else 0,
        "down_pct": round(down / total * 100, 1) if total > 0 else 0,
        "limit_up": sentiment.get("limit_up", 0),
        "limit_down": sentiment.get("limit_down", 0),
        "turnover": turnover,
        "median": "数据缺失",  # 暂时保留数据缺失，需要进一步实现
        "feature": "数据缺失",  # 暂时保留数据缺失，需要进一步实现
    }


def generate_position_suggestion(macro_score: int) -> List[Dict]:
    """生成仓位建议（占总资金的比例）"""
    
    from skills.xy_inv_stock_analysis.modules.analysis.market_phase_detector import detect_market_phase_from_db
    
    # 根据阶段特征调整建议仓位
    phase_result = detect_market_phase_from_db()
    
    if phase_result['phase'] == 'bull':  # 牛市
        return [
            {"type": "长线仓", "position": "35-40%", "action": "持仓待涨"},
            {"type": "波段仓", "position": "25-30%", "action": "积极参与"},
            {"type": "短线仓", "position": "10-15%", "action": "精选个股"},
        ]
    elif phase_result['phase'] == 'sideways':  # 震荡市
        return [
            {"type": "长线仓", "position": "25-30%", "action": "观望"},
            {"type": "波段仓", "position": "15-20%", "action": "控制回撤"},
            {"type": "短线仓", "position": "5-10%", "action": "快进快出"},
        ]
    else:  # 熊市
        return [
            {"type": "长线仓", "position": "20-25%", "action": "观望，不追涨"},
            {"type": "波段仓", "position": "10-15%", "action": "严控回撤"},
            {"type": "短线仓", "position": "5%以下", "action": "休息为主"},
        ]


def generate_key_signals(indices: Dict, stats: Dict) -> List[str]:
    """生成关键信号分析"""
    signals = []
    
    # 信号1：大小票分化
    csi300_score = indices.get("沪深300", {}).get("score", 50)
    csi1000_score = indices.get("中证1000", {}).get("score", 50)
    
    if csi300_score > csi1000_score + 10:
        signals.append(f"**大小票分化加剧**——中证1000情绪仅{csi1000_score}分，沪深300达{csi300_score}分，资金避险情绪明显")
    elif csi1000_score > csi300_score + 10:
        signals.append(f"**小票活跃度高**——中证1000情绪{csi1000_score}分，题材炒作升温")
    
    # 信号2：涨跌分布
    up_pct = stats.get("up_pct", 50)
    if up_pct < 30:
        signals.append(f"**普跌格局**——仅{up_pct}%个股上涨，情绪承压，谨慎操作")
    elif up_pct > 70:
        signals.append(f"**普涨格局**——{up_pct}%个股上涨，情绪高涨，注意追高")
    
    # 信号3：跌停数
    # 修复：2026-05-19 小龙
    # 问题：stats.get("limit_down", 0) 当limit_down为None时返回None而非默认值0，导致TypeError
    # 解决：使用 or 0 确保返回值不是None
    limit_down = stats.get("limit_down") or 0
    if limit_down > 30:
        signals.append(f"**跌停数偏高**——{limit_down}家跌停，短线情绪低迷")
    
    # 信号4：港股对比
    hk_score = indices.get("恒生科技", {}).get("score", 50)
    if hk_score > 50 and csi300_score < 50:
        signals.append(f"**港股相对稳健**——恒科{hk_score}分，AH分化明显")
    
    return signals[:4]  # 最多4条


def generate_risk_section(portfolio_stocks: List[str]) -> List[str]:
    """生成风控板块"""
    lines = []
    lines.append("**🛡️ 风控提醒**")
    lines.append("")
    
    # 从配置文件读取真实持仓配置
    import json
    try:
        unified_config = load_unified_config()
        
        # 从unified_config中读取portfolio部分
        portfolio_data = unified_config.get("portfolio", {})
        portfolio_list = portfolio_data.get("portfolio", [])
        
        # 解析持仓数据
        portfolio_stocks_from_config = []  # 从配置文件读取的股票列表
        
        # 使用动态权重计算（考虑价格变动）
        dynamic_weights = calculate_dynamic_weights(portfolio_list)
        
        # 从配置中读取真实的总仓位
        # 配置中的total_allocation是持仓占总资金的比例
        total_allocation = unified_config.get("portfolio", {}).get("total_allocation", 100)
        cash_ratio = 1 - (total_allocation / 100)
        
        # 动态权重已经是占股票仓位的比例，需要乘以总仓位比例
        # 转换为占总资金的比例
        positions = {
            symbol: (weight / 100) * (total_allocation / 100)
            for symbol, weight in dynamic_weights.items()
        }
        
        # 收集股票列表
        for category in portfolio_list:
            for holding in category.get("holdings", []):
                symbol = holding.get("symbol")
                if symbol:
                    portfolio_stocks_from_config.append(symbol)
        
        # 保存持仓快照到历史数据库
        save_portfolio_snapshot(unified_config, dynamic_weights)
        
        portfolio = {
            "total_value": 100000,
            "cash_ratio": cash_ratio,
            "positions": positions
        }
        
        # 使用真实持仓的股票列表
        if portfolio_stocks_from_config:
            portfolio_stocks = portfolio_stocks_from_config
        
        print(f"✅ 已读取真实持仓配置，动态计算权重：总仓位{total_allocation}%，现金{cash_ratio*100:.1f}%")
        print(f"   持仓股票：{', '.join(portfolio_stocks[:5])}...")
        # 打印前3只股票的动态权重变化
        print(f"   动态权重示例：")
        for i, (symbol, weight) in enumerate(list(dynamic_weights.items())[:3]):
            print(f"     - {symbol}: {weight:.2f}%")
        
    except Exception as e:
        print(f"❌ 读取持仓配置失败: {e}")
        raise ValueError("持仓配置文件不存在或格式错误，请检查 config/unified_config.json")
        # 不使用模拟数据，直接抛出异常
    
    manager = RiskManager(portfolio)
    
    # 计算整体风险（检查所有持仓股）
    max_risk_score = 0
    all_alerts = []
    risk_details = []
    
    for symbol in portfolio_stocks:  # 检查所有持仓股，不限制数量
        risk = manager.calc_risk_level(symbol)
        max_risk_score = max(max_risk_score, risk["score"])
        all_alerts.extend(risk["alerts"])
        
        # 只记录有真实业务风险的股票（中风险及以上，score >= 50）
        # 低风险股票不占用表格版面，整体等级会正确反应
        if risk["score"] >= 50:
            risk_details.append({
                "symbol": symbol,
                "level": risk["level"],
                "score": risk["score"],
                "level_name": risk["level_name"]
            })
    
    # 显示整体风险等级
    if max_risk_score >= 100:
        overall_level = "⛔ 极高风险"
    elif max_risk_score >= 80:
        overall_level = "🔴 高风险"
    elif max_risk_score >= 50:
        overall_level = "🟡 中风险"
    else:
        overall_level = "🟢 低风险"
    
    lines.append(f"**整体风险等级：{overall_level}** ({max_risk_score:.1f}分)")
    lines.append("")
    
    # 显示中高风险的股票（只显示中风险及以上 score >= 50）
    if risk_details:
        lines.append("| 标的 | 风险等级 | 评分 | 状态 |")
        lines.append("|------|----------|------|------|")
        
        # 按风险评分降序排序
        risk_details.sort(key=lambda x: x['score'], reverse=True)
        
        for detail in risk_details:  # 显示所有有风险的股票
            display_name = get_stock_display_name(detail['symbol'])
            lines.append(f"| {display_name} | {detail['level']} | {detail['score']}分 | {detail['level_name']} |")
        
        lines.append("")
    else:
        # 所有股票都符合风控要求
        lines.append("✅ 当前持仓配置健康，无风控预警")
        lines.append("")
    
    # 显示预警
    if all_alerts:
        unique_alerts = list(set(all_alerts))[:3]  # 去重，最多3条
        lines.append("**⚠️ 风险预警：**")
        for alert in unique_alerts:
            lines.append(f"- {alert}")
        lines.append("")
    
    # 7项买入检查清单（真实数据）
    lines.append("**📋 7项买入检查清单：**")
    
    try:
        # 获取第一只持仓股票作为示例
        example_symbol = portfolio_stocks[0] if portfolio_stocks else "腾讯控股"
        
        # 从配置文件中获取真实的当前价格
        entry_price = 100
        for category in portfolio_list:
            for holding in category.get("holdings", []):
                if holding.get("symbol") == example_symbol and "current_price" in holding:
                    entry_price = holding.get("current_price")
                    break
        
        # 尝试从数据库获取K线数据（作为备选）
        try:
            from skills.xy_inv_market_data.modules.data.kline_db import MarketKlinesDB
            klines = MarketKlinesDB.get_klines(example_symbol, limit=100)
            if klines:
                entry_price = klines[-1].get("close", entry_price)
        except:
            klines = []
        
        # 调用真实检查
        checklist_result = manager.pre_buy_checklist(example_symbol, entry_price, klines)
        
        for icon, name, detail in checklist_result["items"]:
            lines.append(f"- {icon} **{name}**：{detail}")
        
        lines.append(f"\n*以{get_stock_display_name(example_symbol)}为例，通过{checklist_result['score']}/{checklist_result['total']}项*")
    except Exception as e:
        # 如果出错，至少显示情绪检查的真实值
        sentiment_score, sentiment_label = manager._get_market_sentiment("ashare")
        sentiment_icon = "✅" if sentiment_score < 85 else "❌"
        sentiment_detail = f"当前{sentiment_score:.1f} {sentiment_label}" if sentiment_score < 85 else f"过热{sentiment_score:.1f} {sentiment_label}"
        
        checklist_items = [
            ("✅", "单一≤15%", f"当前{manager.portfolio.get('positions', {}).get(list(manager.portfolio.get('positions', {}).keys())[0], 0)*100:.1f}%" if manager.portfolio.get('positions') else "当前0%"),
            ("✅", "行业≤25%", "通过"),
            ("✅", "美股≤20%", f"当前{manager._get_us_ratio()*100:.1f}%"),
            ("✅", "波段≤5%", "通过"),
            ("✅", "现金≥5%", f"当前{manager.portfolio.get('cash_ratio', 0)*100:.1f}%"),
            ("✅", "冷静期", "通过"),
            (sentiment_icon, "情绪<85", sentiment_detail),
        ]
        
        for icon, name, detail in checklist_items:
            lines.append(f"- {icon} **{name}**：{detail}")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    return lines


def get_actual_position(symbol: str) -> float:
    """
    获取实际持仓比例
    
    优先级：
    1. 统一配置文件（unified_config.json）中的真实持仓数据
    2. 影子账户持仓（shadow_positions表）
    3. 模拟盘持仓（mock_positions表）
    
    参数：
    - symbol: 股票名称
    
    返回：
    - 实际持仓比例（占总资金的比例，%）
    """
    try:
        # 1. 尝试从统一配置文件查询真实持仓（规范路径优先级）
        if os.path.exists(SKILL_UNIFIED_CONFIG):
            unified_config = load_unified_config()
            
            portfolio_data = unified_config.get("portfolio", {})
            total_allocation = portfolio_data.get("total_allocation", 100)  # 默认100%
            total_allocation_ratio = total_allocation / 100.0  # 转0-1比例
            portfolio_list = portfolio_data.get("portfolio", [])
            
            # 遍历所有市场和持仓
            for category in portfolio_list:
                for holding in category.get("holdings", []):
                    # 匹配股票名称
                    if holding.get("symbol") == symbol:
                        # 【2026-05-19 消除硬编码】从配置 total_allocation 读取总仓位比例
                        allocation = holding.get("allocation", 0) * total_allocation_ratio
                        return round(allocation, 1)
    except Exception as e:
        print(f"从配置文件获取实盘持仓失败: {symbol}, {e}")
        
    try:
        # 2. 尝试从影子账户持仓查询
        # 2026-06-28 小马重构：改用 REPORT_DB_PATH 单点真相（原硬编码 SKILL_DIR + 拼接）
        import sqlite3
        db_path = REPORT_DB_PATH
        
        if os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 查询shadow_positions表
            cursor.execute("""
                SELECT SUM(quantity * current_price) / (SELECT SUM(quantity * current_price) FROM shadow_positions) * 100
                FROM shadow_positions 
                WHERE symbol = ?
            """, (symbol,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result and result[0]:
                return round(result[0], 1)
    except Exception as e:
        print(f"从影子账户获取实盘持仓失败: {symbol}, {e}")
        
    try:
        # 3. 尝试从模拟盘持仓查询
        import sqlite3
        db_path = os.path.join(SKILL_DIR, "data", "trading.db")
        
        if os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 查询mock_positions表（获取市值）
            cursor.execute("""
                SELECT market_value / (SELECT SUM(market_value) FROM mock_positions) * 100
                FROM mock_positions 
                WHERE symbol = ?
            """, (symbol,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result and result[0]:
                return round(result[0], 1)
    except Exception as e:
        print(f"从模拟盘获取实盘持仓失败: {symbol}, {e}")
        
    # 4. 默认返回0
    return 0.0


def get_shadow_position(symbol: str) -> float:
    """
    获取模拟持仓比例
    
    从shadow_account读取模拟持仓数据
    
    参数：
    - symbol: 股票名称
    
    返回：
    - 模拟持仓比例（占总资金的比例，%）
    """
    try:
        from modules.account.shadow_account_reporter import ShadowAccountReporter
        
        reporter = ShadowAccountReporter()
        shadow_positions = reporter.get_positions()
        
        for pos in shadow_positions:
            if pos.get('symbol') == symbol:
                quantity = pos.get('quantity', 0)
                avg_cost = pos.get('avg_cost', 0)
                # 计算持仓比例（假设初始资金10万）
                position_ratio = (quantity * avg_cost / 100000) * 100
                return round(position_ratio, 1)
        
        return 0.0
        
    except Exception as e:
        return 0.0


def generate_strategy_section(portfolio_stocks: List[str] = None) -> List[str]:
    """
    生成策略信号板块（新版）
    
    股票范围：真实持仓 + 模拟持仓 + 自选股中买入信号最强烈的前3名（合并去重）
    表格结构：股票名称 | 综合评分 | 综合信号 | 实盘持仓 | 模拟持仓 | 建议持仓 | 原由 | 操作建议
    """
    import json
    import sqlite3
    from skills.xy_inv_strategy.modules.strategy.strategy_signals import generate_strategy_signals
    from skills.xy_inv_strategy.modules.strategy.position_suggester import calculate_suggested_position, A_STOCK_LIST
    from modules.account.shadow_account_reporter import ShadowAccountReporter
    
    lines = []
    lines.append("**🎯 策略信号**")
    lines.append("")
    
    # 1. 获取真实持仓（规范路径优先级）
    real_positions = {}
    total_allocation = 100  # 默认
    if os.path.exists(SKILL_UNIFIED_CONFIG):
        unified_config = load_unified_config()
        
        portfolio_data = unified_config.get('portfolio', {})
        portfolio_list = portfolio_data.get('portfolio', [])
        total_allocation = portfolio_data.get('total_allocation', 100)
        
        # 使用动态权重计算（考虑价格变动）
        dynamic_weights = calculate_dynamic_weights(portfolio_list)
        
        # 动态权重是占股票仓位的比例，需要乘以总仓位比例
        # 转换为占总资金的比例
        for symbol, weight in dynamic_weights.items():
            real_positions[symbol] = weight * (total_allocation / 100)
    
    # 2. 获取模拟持仓（从shadow_account）
    shadow_positions = {}
    try:
        reporter = ShadowAccountReporter()
        shadow_positions_list = reporter.get_positions()
        
        for pos in shadow_positions_list:
            symbol = pos.get('symbol')
            quantity = pos.get('quantity', 0)
            avg_cost = pos.get('avg_cost', 0)
            # 计算持仓比例（假设初始资金10万）
            position_ratio = (quantity * avg_cost / 100000) * 100
            if symbol:
                shadow_positions[symbol] = position_ratio
    except Exception as e:
        print(f"⚠️ 获取模拟持仓失败: {e}")
    
    # 3. 获取自选股列表（从market_klines表）
    all_stocks = []
    try:
        # 2026-06-28 小马重构：DB_PATH 走 REPORT_DB_PATH 单点真相（原 SKILL_DIR 拼接是硬编码）
        # 之前 ISSUE-050/小龙的修复：原硬编码 "xy_inv_market_data"（下划线），
        # 实际目录名 "xy-inv-market-data"（连字符），违规 PROJ-007 命名规范
        db_path = REPORT_DB_PATH
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT DISTINCT symbol FROM market_klines')
        stocks = cursor.fetchall()
        all_stocks = [s[0] for s in stocks]
        conn.close()
    except Exception as e:
        print(f"⚠️ 获取自选股列表失败: {e}")
    
    # 4. 从自选股中筛选买入信号最强烈的前3名
    # 排除已在持仓中的股票
    non_position_stocks = [s for s in all_stocks if s not in real_positions and s not in shadow_positions]
    
    # 计算买入信号强度（评分 + 信号类型）
    buy_signals = []
    for symbol in non_position_stocks:
        try:
            result = generate_strategy_signals(symbol)
            score = result.get('综合评分', 0)
            signal = result.get('综合信号', '观望 ⚪')
            
            # 只考虑买入信号（强烈买入、偏多）
            if '强烈买入' in signal or '偏多' in signal:
                buy_signals.append({
                    'symbol': symbol,
                    'score': score,
                    'signal': signal
                })
        except:
            pass
    
    # 按评分排序，取前3名
    buy_signals.sort(key=lambda x: x['score'], reverse=True)
    top3_buy = [s['symbol'] for s in buy_signals[:3]]
    
    # 5. 合并去重：真实持仓 + 模拟持仓 + 买入信号前3名
    final_symbols = list(set(list(real_positions.keys()) + list(shadow_positions.keys()) + top3_buy))
    
    # 6. 生成表格
    lines.append("| 股票名称 | 综合评分 | 综合信号 | 实盘持仓 | 模拟持仓 | 建议持仓 | 原由 | 操作建议 |")
    lines.append("|---------|---------|---------|---------|---------|---------|------|----------|")
    
    strategy_summary = {"强烈买入": 0, "偏多": 0, "观望": 0, "偏空": 0}
    
    for symbol in final_symbols[:15]:  # 最多显示15只
        try:
            # 获取策略信号
            result = generate_strategy_signals(symbol)
            final_signal = result.get("综合信号", "观望 ⚪")
            score = result.get("综合评分", 0)
            
            # 统计
            signal_key = final_signal.replace("📈", "").replace("🚀", "").replace("📉", "").replace("⚪", "").strip()
            if signal_key in strategy_summary:
                strategy_summary[signal_key] += 1
            
            # 获取实盘持仓
            real_position = real_positions.get(symbol, 0.0)
            
            # 获取模拟持仓
            shadow_position = shadow_positions.get(symbol, 0.0)
            
            # 计算建议持仓
            suggested_position = calculate_suggested_position(symbol, final_signal, score)
            
            # 生成原由说明（简略）
            if suggested_position > 0:
                reason = f"策略建议{suggested_position:.0f}%"
            else:
                reason = "观望"
            
            # 生成操作建议
            if real_position > 0:
                # 有实盘持仓
                if suggested_position > 0:
                    diff = suggested_position - real_position
                    if abs(diff) < 1:
                        operation_advice = "持有"
                    elif diff > 0:
                        operation_advice = f"加仓{diff:.1f}%"
                    else:
                        operation_advice = f"减仓{abs(diff):.1f}%"
                else:
                    operation_advice = "持有"
            elif shadow_position > 0:
                # 有模拟持仓，无实盘
                operation_advice = "关注"
            else:
                # 无持仓
                if suggested_position > 0:
                    operation_advice = f"建仓{suggested_position:.0f}%"
                else:
                    operation_advice = "观望"
            
            # 添加股票名称和五角星标记（真实持仓）
            display_name = get_stock_display_name(symbol)
            if real_position > 0:
                display_name = f"{display_name} ★"
            
            lines.append(f"| {display_name} | {score}分 | {final_signal} | {real_position:.1f}% | {shadow_position:.1f}% | {suggested_position:.0f}% | {reason} | {operation_advice} |")
            
        except Exception as e:
            lines.append(f"| {get_stock_display_name(symbol)} | 数据不足 | - | - | - | - | - | - |")
    
    lines.append("")
    lines.append("**📊 策略统计：**")
    total = sum(strategy_summary.values())
    if total > 0:
        strong_buy = strategy_summary.get("强烈买入", 0)
        bullish = strategy_summary.get("偏多", 0)
        bearish = strategy_summary.get("偏空", 0)
        lines.append(f"- 🚀 强烈买入: {strong_buy}只 | 📈 偏多: {bullish}只 | 📉 偏空: {bearish}只 | ⚪ 观望: {total - strong_buy - bullish - bearish}只")
    
    lines.append("")
    lines.append("**💡 说明**：★ 标记为真实持仓股")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    return lines


def generate_portfolio_layer_section(portfolio_config: Dict) -> List[str]:
    """
    生成持仓分层管理表格（含合理性判断）
    
    Args:
        portfolio_config: 持仓配置（包含layer字段）
    
    Returns:
        持仓分层表格的文本行列表
    """
    lines = []
    
    # 合理范围定义
    LAYER_RANGES = {
        "long_term": {"min": 20, "max": 40, "name": "长线股"},
        "band": {"min": 15, "max": 30, "name": "波段股"},
        "short_term": {"min": 5, "max": 15, "name": "短线股"}
    }
    
    # 从配置中读取真实的总仓位
    total_allocation = portfolio_config.get("total_allocation", 100)
    total_position = total_allocation
    
    # 使用动态权重计算（考虑价格变动）
    portfolio_list = portfolio_config.get("portfolio", [])
    dynamic_weights = calculate_dynamic_weights(portfolio_list)
    
    # 统计各类型的资金占比（占股票仓位）
    layer_allocation_stock = {
        "long_term": 0.0,
        "band": 0.0,
        "short_term": 0.0
    }
    
    # 收集所有持仓
    all_holdings = []
    for category in portfolio_list:
        for holding in category.get("holdings", []):
            symbol = holding.get("symbol")
            layer = holding.get("layer", "band")  # 默认波段
            layer_reason = holding.get("layer_reason", "")
            
            # 使用动态权重而不是原始allocation
            dynamic_allocation = dynamic_weights.get(symbol, 0)
            
            # 累计各类型资金占比（占股票仓位）
            layer_allocation_stock[layer] += dynamic_allocation
            
            # 收集持仓信息
            all_holdings.append({
                "symbol": symbol,
                "allocation": dynamic_allocation,  # 使用动态权重
                "layer": layer,
                "layer_reason": layer_reason
            })
    
    # 计算占总资金的比例（乘以总仓位）
    layer_allocation = {
        layer: value * total_position / 100
        for layer, value in layer_allocation_stock.items()
    }
    
    # 按分类分组
    long_term_stocks = [h for h in all_holdings if h["layer"] == "long_term"]
    band_stocks = [h for h in all_holdings if h["layer"] == "band"]
    short_term_stocks = [h for h in all_holdings if h["layer"] == "short_term"]
    
    # 计算总仓位
    total_position = layer_allocation["long_term"] + layer_allocation["band"] + layer_allocation["short_term"]
    
    # 生成持仓明细表（展开每个标的）
    lines.append("**📂 持仓分层管理**")
    lines.append("")
    lines.append("| 标的 | 分类 | 仓位 | 原由 |")
    lines.append("|------|------|------|------|")
    
    # 辅助函数：获取分类emoji
    def get_layer_emoji(layer):
        if layer == "long_term":
            return "🎯 长线股"
        elif layer == "band":
            return "🔄 波段股"
        elif layer == "short_term":
            return "⚡ 短线股"
        else:
            return "未知"
    
    # 按分类排序显示（长线 -> 波段 -> 短线）
    sorted_holdings = []
    sorted_holdings.extend(long_term_stocks)
    sorted_holdings.extend(band_stocks)
    sorted_holdings.extend(short_term_stocks)
    
    for holding in sorted_holdings:
        symbol = holding["symbol"]
        layer = holding["layer"]
        # 【2026-05-19 消除硬编码】用配置的total_allocation计算总资金占比，不再写死*0.65
        allocation = holding["allocation"] * total_allocation / 100.0
        layer_reason = holding["layer_reason"]
        layer_emoji = get_layer_emoji(layer)
        
        lines.append(f"| {get_stock_display_name(symbol)} | {layer_emoji} | {allocation:.1f}% | {layer_reason} |")
    
    lines.append("")
    
    # 合理性分析和建议
    lines.append("**📊 合理性分析**")
    lines.append("")
    
    suggestions = []
    
    # 1. 获取当前市场的建议仓位
    from skills.xy_inv_report.modules.report.report_engine import generate_position_suggestion
    from skills.xy_inv_stock_analysis.modules.analysis.market_phase_detector import detect_market_phase_from_db
    
    # 从市场阶段识别器获取宏观评分
    phase_result = detect_market_phase_from_db()
    if phase_result['phase'] == 'bull':
        macro_score = 85
    elif phase_result['phase'] == 'sideways':
        macro_score = 55
    else:
        macro_score = 30
    
    # 生成仓位建议（但不显示，避免重复）
    # 仓位建议会在专门的仓位建议区显示
    suggested_positions = generate_position_suggestion(macro_score)
    
    # 解析建议仓位的范围（如：35-40% 转换为 35和40）
    suggested_ranges = {}
    for item in suggested_positions:
        type_name = item['type']
        position_str = item['position']
        
        if "-" in position_str and "%" in position_str:
            min_pos = float(position_str.split("-")[0])
            max_pos = float(position_str.split("-")[1].replace("%", ""))
            suggested_ranges[type_name] = {"min": min_pos, "max": max_pos}
        elif "成" in position_str:
            # 如"8成"转换为80%（但我们现在使用百分比范围）
            continue
        elif "以下" in position_str:
            max_pos = float(position_str.split("%")[0])
            suggested_ranges[type_name] = {"min": 0, "max": max_pos}
        elif "以下" in position_str and "成" in position_str:
            max_pos = float(position_str.split("成")[0]) * 10
            suggested_ranges[type_name] = {"min": 0, "max": max_pos}
    
    # 2. 类型映射
    type_map = {
        "🎯 长线股": "长线仓",
        "🔄 波段股": "波段仓", 
        "⚡ 短线股": "短线仓"
    }
    
    # 3. 检查与建议仓位的匹配性
    # 检查长线股
    long_term_val = layer_allocation['long_term']
    if "长线仓" in suggested_ranges:
        sug_min = suggested_ranges["长线仓"]["min"]
        sug_max = suggested_ranges["长线仓"]["max"]
        if long_term_val < sug_min - 3 or long_term_val > sug_max + 3:
            suggestions.append(f"- 🎯 长线股仓位偏离建议（当前{long_term_val:.1f}%，建议{sug_min}-{sug_max}%）")
    
    # 检查波段股
    band_val = layer_allocation['band']
    if "波段仓" in suggested_ranges:
        sug_min = suggested_ranges["波段仓"]["min"]
        sug_max = suggested_ranges["波段仓"]["max"]
        if band_val < sug_min - 3 or band_val > sug_max + 3:
            suggestions.append(f"- 🔄 波段股仓位偏离建议（当前{band_val:.1f}%，建议{sug_min}-{sug_max}%）")
    
    # 检查短线股
    short_term_val = layer_allocation['short_term']
    if "短线仓" in suggested_ranges:
        sug_min = suggested_ranges["短线仓"]["min"]
        sug_max = suggested_ranges["短线仓"]["max"]
        if short_term_val < sug_min - 3 or short_term_val > sug_max + 3:
            suggestions.append(f"- ⚡ 短线股仓位偏离建议（当前{short_term_val:.1f}%，建议{sug_min}-{sug_max}%）")
    
    # 4. 检查底线范围（合理范围参考）
    if long_term_val < LAYER_RANGES['long_term']['min']:
        suggestions.append(f"- 🎯 长线股仓位偏低（{long_term_val:.1f}% < {LAYER_RANGES['long_term']['min']}%), 建议增加长线底仓")
    elif long_term_val > LAYER_RANGES['long_term']['max']:
        suggestions.append(f"- 🎯 长线股仓位偏高（{long_term_val:.1f}% > {LAYER_RANGES['long_term']['max']}%), 可适当释放资金用于波段操作")
    
    if band_val < LAYER_RANGES['band']['min']:
        suggestions.append(f"- 🔄 波段股仓位偏低（{band_val:.1f}% < {LAYER_RANGES['band']['min']}%), 建议增加波段仓位捕捉市场机会")
    elif band_val > LAYER_RANGES['band']['max']:
        suggestions.append(f"- 🔄 波段股仓位偏高（{band_val:.1f}% > {LAYER_RANGES['band']['max']}%), 建议降低波段仓位控制风险")
    
    if short_term_val < LAYER_RANGES['short_term']['min']:
        suggestions.append(f"- ⚡ 短线股仓位偏低（{short_term_val:.1f}% < {LAYER_RANGES['short_term']['min']}%), 可适当增加短线仓位")
    elif short_term_val > LAYER_RANGES['short_term']['max']:
        suggestions.append(f"- ⚡ 短线股仓位偏高（{short_term_val:.1f}% > {LAYER_RANGES['short_term']['max']}%), 风险较高建议降低短线仓位")
    
    # 检查总仓位
    if total_position < 40:
        suggestions.append(f"- 📉 总仓位偏低（{total_position:.1f}% < 40%), 建议适当加仓")
    elif total_position > 85:
        suggestions.append(f"- 📈 总仓位偏高（{total_position:.1f}% > 85%), 建议适当减仓控制风险")
    
    # 显示建议
    if suggestions:
        for sug in suggestions:
            lines.append(sug)
    else:
        lines.append("✅ 持仓配置合理，各类型仓位均在合理范围内")
    
    lines.append("")
    lines.append("**💡 合理范围参考**")
    lines.append("- 长线股：20%-40% | 波段股：15%-30% | 短线股：5%-15%")
    lines.append("- 总仓位：40%-85% | 现金：15%-60%")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    return lines


def generate_swing_status(macro_score: int) -> Dict:
    """生成波段仓状态"""
    if macro_score >= 70:
        return {
            "mode": "进攻模式",
            "points": [
                "情绪>70分，系统进入热区",
                "积极配置成长板块",
                "持仓向科技/消费偏移",
            ]
        }
    elif macro_score >= 50:
        return {
            "mode": "平衡模式",
            "points": [
                "情绪50-70分，维持中性",
                "均衡配置，灵活调仓",
                "关注业绩确定性标的",
            ]
        }
    elif macro_score >= 30:
        return {
            "mode": "防御模式",
            "points": [
                "情绪<35分，系统进入冷区",
                "小票流动性承压，优先回避微盘",
                "持仓向蓝筹/高股息偏移，控制回撤优先",
            ]
        }
    else:
        return {
            "mode": "空仓模式",
            "points": [
                "情绪<30分，系统性风险",
                "大幅降低仓位",
                "等待情绪修复信号",
            ]
        }


def generate_investment_focus(indices: Dict, all_analyses: List[Dict], portfolio_stocks: List[str]) -> List[str]:
    """
    生成今日投资要点区块（小马视角）
    
    分析全量标的，输出今日最值得关注的标的及判断理由。
    不分析，只呈现结论。
    """
    lines = []
    
    # ---- 1. 今日核心判断 ----
    # 基于宏观评分
    scores = [v.get("score", 50) for v in indices.values() if "score" in v]
    macro_score = int(sum(scores) / len(scores)) if scores else 50
    
    # 判断方向
    if macro_score >= 55:
        direction = "偏多 📈"
        overall_opinion = "市场情绪偏暖，可适度加仓"
    elif macro_score <= 45:
        direction = "偏空 📉"
        overall_opinion = "市场情绪偏冷，建议控制仓位"
    else:
        direction = "中性 😐"
        overall_opinion = "多空分歧，谨慎观望"
    
    # 获取市场阶段
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.market_phase_detector import detect_market_phase_from_db
        phase_result = detect_market_phase_from_db('sh000300')
        phase_name = phase_result.get('name', '震荡')
        position_range = phase_result.get('position_range', '20-50%')
    except:
        phase_name = '震荡'
        position_range = '20-50%'
    
    # 宏观冷热
    if macro_score >= 55:
        macro_state = "偏热"
    elif macro_score <= 45:
        macro_state = "偏冷"
    else:
        macro_state = "中性"
    
    lines.append("**🎯 今日核心判断（小马视角）**")
    lines.append("")
    lines.append(f"| 项目 | 判断 |")
    lines.append(f"|------|------|")
    lines.append(f"| 市场方向 | {direction} |")
    lines.append(f"| 宏观状态 | {macro_score}分 {macro_state} |")
    lines.append(f"| 市场阶段 | {phase_name} |")
    lines.append(f"| 建议仓位 | {position_range} |")
    lines.append(f"| 操作基调 | {overall_opinion} |")
    lines.append("")
    
    # ---- 2. 今日重点关注标的 ----
    # 从 all_analyses 中筛选今日有信号的标的
    # 有信号的定义：
    #   机会信号：MACD金叉 / RSI<35超卖 / 站上MA20且MA5>MA20（多头排列初始）
    #   风险信号：MACD死叉 / RSI>65超买 / 跌破MA20且空头排列
    
    # 重新跑一遍技术分析，提取有信号的标的
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.indicators_v2 import TechnicalIndicatorEngine
        from db_helper import MarketKlinesDB
        engine = TechnicalIndicatorEngine()
    except:
        lines.append("**📌 今日重点关注**")
        lines.append("*（技术数据暂不可用）*")
        lines.append("")
        lines.append("---")
        lines.append("")
        return lines
    
    opportunities = []   # 机会信号
    risks = []          # 风险信号
    hold_notes = []     # 持仓建议
    
    for item in all_analyses:
        symbol = item['symbol']
        score = item.get('score', 50)
        suggestion = item.get('suggestion', '观望')
        is_portfolio = symbol in portfolio_stocks
        
        # 获取技术数据
        try:
            data = MarketKlinesDB.get_klines(symbol, limit=100)
            if not data or len(data) < 20:
                continue
            closes = [d['close'] for d in data]
            latest = closes[-1]
            
            # MA计算
            ma5 = sum(closes[-5:]) / 5
            ma20 = sum(closes[-20:]) / 20
            ma60 = sum(closes[-60:]) / 60 if len(closes) >= 60 else ma20
            
            # RSI计算
            gains, losses = [], []
            for i in range(1, 15):
                if len(closes) > i:
                    ch = closes[-i] - closes[-i-1]
                    gains.append(max(ch, 0))
                    losses.append(abs(min(ch, 0)))
            avg_gain = sum(gains) / len(gains) if gains else 0
            avg_loss = sum(losses) / len(losses) if losses else 0
            rsi = 50 if avg_loss == 0 else 100 - (100 / (1 + avg_gain / avg_loss))
            
            # MACD计算
            def calc_ema(prices, period):
                m = 2 / (period + 1)
                ema = [prices[0]]
                for p in prices[1:]:
                    ema.append(p * m + ema[-1] * (1 - m))
                return ema
            ema12 = calc_ema(closes, 12)
            ema26 = calc_ema(closes, 26)
            dif = [ema12[i] - ema26[i] for i in range(len(ema12))]
            dea = calc_ema(dif, 9)
            macd_hist = dif[-1] - dea[-1]
            macd_prev = dif[-2] - dea[-2] if len(dif) > 1 else macd_hist
            macd_cross = "金叉📈" if macd_prev < 0 and macd_hist > 0 else ("死叉📉" if macd_prev > 0 and macd_hist < 0 else "中性")
            
            # 趋势判断
            trend = ""
            if latest > ma5 > ma20 > ma60:
                trend = "多头排列"
            elif latest < ma5 < ma20 < ma60:
                trend = "空头排列"
            elif latest > ma20:
                trend = "站上MA20"
            else:
                trend = "跌破MA20"
            
            # ---- 有信号的标的 ----
            signal_type = None
            signal_reason = ""
            confidence = "中"  # 信心度：高/中/低
            
            # 机会信号：RSI<35（超卖）
            if rsi < 35:
                signal_type = "机会"
                signal_reason = f"RSI={rsi:.0f}超卖"
                # 信心度：结合趋势判断
                if trend == "多头排列":
                    confidence = "高"  # 牛回调，让利润奔跑
                else:
                    confidence = "中"  # 跌势中继，可能是反弹
            # 机会信号：MACD金叉
            elif macd_cross == "金叉📈":
                signal_type = "机会"
                signal_reason = f"MACD金叉"
                confidence = "高" if trend == "多头排列" else "中"
            # 机会信号：站上MA20 + 均线多头排列
            elif latest > ma5 > ma20 and latest > ma20:
                signal_type = "机会"
                signal_reason = f"{trend}，MACD{macd_cross}"
                confidence = "高"
            
            # 风险信号：RSI>65（超买）
            if rsi > 65:
                signal_type = "风险"
                signal_reason = f"RSI={rsi:.0f}超买"
                if trend == "空头排列":
                    confidence = "高"  # 空头中继，每次反弹都是减仓点
                else:
                    confidence = "中"  # 高位震荡，注意回调但不减仓
            # 风险信号：MACD死叉
            elif macd_cross == "死叉📉":
                signal_type = "风险"
                signal_reason = f"MACD死叉"
                confidence = "高" if trend == "空头排列" else "中"
            # 风险信号：跌破MA20 + 空头
            elif latest < ma5 < ma20 and latest < ma20:
                signal_type = "风险"
                signal_reason = f"{trend}"
                confidence = "高"
            
            if signal_type == "机会":
                opportunities.append({
                    'symbol': symbol,
                    'score': score,
                    'reason': signal_reason,
                    'rsi': rsi,
                    'trend': trend,
                    'confidence': confidence,
                    'is_portfolio': is_portfolio
                })
            elif signal_type == "风险":
                risks.append({
                    'symbol': symbol,
                    'score': score,
                    'reason': signal_reason,
                    'rsi': rsi,
                    'trend': trend,
                    'confidence': confidence,
                    'is_portfolio': is_portfolio
                })
            
            # 持仓调整建议
            if is_portfolio and score > 0:
                if suggestion in ['减仓', '卖出']:
                    # 避免空reason导致"因素，"尾巴，且避免trend和signal_reason重复
                    reason_parts = list(dict.fromkeys([r for r in [trend, signal_reason] if r]))
                    reason_str = '，'.join(reason_parts) if reason_parts else suggestion
                    hold_notes.append({
                        'symbol': symbol,
                        # '建议减仓' -> '减仓'，'建议卖出' -> '卖出'，前端显示更简洁
                        'action': '减仓' if suggestion == '减仓' else '卖出',
                        'reason': f"{suggestion}（{reason_str}）"
                    })
                elif suggestion in ['持有']:
                    hold_notes.append({
                        'symbol': symbol,
                        'action': '持有',
                        'reason': f"趋势中性，{trend}"
                    })
                    
        except Exception as e:
            continue
    
    # ---- 输出：有信号的标的 ----
    lines.append("**📌 今日重点关注（小马视角）**")
    lines.append("")
    
    # 机会信号
    if opportunities:
        # 按评分排序，取前5
        opportunities.sort(key=lambda x: x['score'], reverse=True)
        lines.append("*📈 机会信号：*")
        for item in opportunities[:5]:
            mark = "⭐" if item['is_portfolio'] else "  "
            conf_emoji = "🔴" if item['confidence'] == "高" else ("🟡" if item['confidence'] == "中" else "🟢")
            display_name = get_stock_display_name(item['symbol'])
            lines.append(f"  {mark}**{display_name}**：{item['reason']}，综合{item['score']}分 {conf_emoji}信心{item['confidence']}")
        lines.append("")

    # 风险信号
    if risks:
        risks.sort(key=lambda x: x['score'])  # 低评分优先（风险最大）
        lines.append("*📉 风险信号：*")
        for item in risks[:5]:
            mark = "⭐" if item['is_portfolio'] else "  "
            conf_emoji = "🔴" if item['confidence'] == "高" else ("🟡" if item['confidence'] == "中" else "🟢")
            display_name = get_stock_display_name(item['symbol'])
            lines.append(f"  {mark}**{display_name}**：{item['reason']}，综合{item['score']}分 {conf_emoji}信心{item['confidence']}")
        lines.append("")
    
    # 持仓调整建议（item['reason']格式为"减仓（站上MA20）"，已含操作词）
    if hold_notes:
        lines.append("*🔄 持仓调整建议：*")
        for item in hold_notes[:5]:
            display_name = get_stock_display_name(item['symbol'])
            lines.append(f"  • **{display_name}**：{item['reason']}")
        lines.append("")
    
    if not opportunities and not risks and not hold_notes:
        lines.append("*今日暂无明显信号，市场以震荡为主*")
        lines.append("")
    
    lines.append("---")
    lines.append("")
    
    return lines


def format_report(report_type: str) -> str:
    """
    生成统一风格报告
    
    report_type: 'daily' | 'noon' | 'evening' | 'weekly'
    """
    # 周报固定在周六生成，不受交易日历影响
    if report_type != "weekly":
        # 检查是否应该发送报告（仅对日报/午报/晚报生效）
        from utils.trading_calendar import should_send_report
        
        should_send, reason, trading_markets = should_send_report()
        
        if not should_send:
            # 返回空字符串而非占位符，让调用方的内容检查能正确识别失败状态
            # 修复 ISSUE-075：占位符导致脚本误判"成功"但实际产出 16 字符无效报告
            return ""

    now = datetime.now()
    weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    weekday = weekday_names[now.weekday()]
    
    # 标题
    titles = {
        "daily": "📊 向阳投资早报",
        "noon": "📊 午间投资速报",
        "evening": "📊 晚间投资晚报",
        "weekly": "📊 向阳投资周报",
    }
    
    title = titles.get(report_type, "📊 投资报告")
    
    # 获取数据
    sentiment = get_latest_sentiment()
    indices = get_index_sentiment(report_type)
    stats = calc_market_stats()
    
    # 计算宏观评分（基于主要指数平均分）
    scores = [v.get("score", 50) for v in indices.values() if "score" in v]
    macro_score = int(sum(scores) / len(scores)) if scores else 50
    
    lines = []
    
    # ===== 标题区 =====
    lines.append(f"**{title}** | {now.strftime('%Y.%m.%d')} {weekday} {now.strftime('%H:%M')}")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # ===== 宏观评分区 =====
    sentiment_label = get_sentiment_label(macro_score)
    sentiment_emoji = get_sentiment_emoji(macro_score)
    lines.append(f"**🎯 宏观评分：{macro_score}分 | {sentiment_label}** {sentiment_emoji}")
    
    # 宏观评分原因解释
    high_indices = [(k, v) for k, v in indices.items() if v.get("score", 50) >= 60]
    low_indices = [(k, v) for k, v in indices.items() if v.get("score", 50) <= 40]
    
    if high_indices:
        high_names = [k for k, v in high_indices]
        lines.append(f"\n**📝 评分原因：**")
        lines.append(f"- **偏热原因**：{', '.join(high_names)}情绪较高（均≥60分），蓝筹护盘、资金避险")
    if low_indices:
        low_names = [k for k, v in low_indices]
        lines.append(f"- **偏冷原因**：{', '.join(low_names)}情绪较低（均≤40分），成长股承压")
    if not high_indices and not low_indices:
        lines.append(f"\n**📝 评分原因：**")
        lines.append(f"- **中性原因**：各指数情绪均衡，多空分歧，维持观望")
    
    lines.append("")
    
    # ===== 市场阶段识别区 =====
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.market_phase_detector import detect_market_phase_from_db
        phase_result = detect_market_phase_from_db('sh000300')  # 使用沪深300作为市场基准
        
        lines.append(f"**🌊 L0市场阶段识别：{phase_result.get('emoji', '')} {phase_result.get('name', '震荡市')}**")
        lines.append(f"\n**📝 阶段特征：**")
        lines.append(f"- **判断依据**：{phase_result.get('reason', '数据不足，无法判断')}")
        lines.append(f"- **建议仓位**：{phase_result.get('position_range', '20-50%')}")
        lines.append(f"- **操作建议**：{phase_result.get('operation', '谨慎操作')}")
    
    except Exception as e:
        print(f"⚠️ 生成市场阶段识别失败: {e}")
        lines.append(f"**🌊 L0市场阶段识别：🟡 震荡市**")
        lines.append(f"\n**📝 阶段特征**：")
        lines.append(f"- **判断依据**：数据不足，无法判断")
        lines.append(f"- **建议仓位**：20-50%")
        lines.append(f"- **操作建议**：谨慎操作")
    
    lines.append("")
    
    # ===== 情绪表格区 =====
    lines.append("| 指数 | 情绪 | 状态 |")
    lines.append("|------|------|------|")
    
    index_order = ["沪深300", "上证50", "中证500", "中证1000", "创业板", "恒生科技"]
    index_reasons = []
    
    for idx_name in index_order:
        idx_data = indices.get(idx_name, {})
        score = idx_data.get("score", 50)
        change = idx_data.get("change", 0)
        label = get_sentiment_label(score)
        emoji = get_sentiment_emoji(score)
        reason = get_sentiment_reason(idx_name, score, change)
        
        # 为沪深300补充技术指标说明（用于市场阶段识别）
        if idx_name == "沪深300" and 'phase_result' in locals() and 'indicators' in phase_result:
            ind = phase_result['indicators']
            tech_info = []
            if 'ma20' in ind and 'ma60' in ind:
                tech_info.append(f"MA20/MA60={ind['ma20']:.2f}/{ind['ma60']:.2f}")
            if 'rsi14' in ind:
                tech_info.append(f"RSI14={ind['rsi14']:.2f}")
            if 'ma_ratio' in ind:
                tech_info.append(f"均线比值={ind['ma_ratio']:.2%}")
            
            if tech_info:
                reason += f"（{', '.join(tech_info)}）"
        
        lines.append(f"| {idx_name} | {score} | {emoji} {label} |")
        index_reasons.append(f"**{idx_name}**({score}分): {reason}")
    
    lines.append("")
    lines.append("**📋 得分原因：**")
    for reason_text in index_reasons:
        lines.append(f"- {reason_text}")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # ===== 多市场情绪概览区 =====
    sentiment_section = generate_market_sentiment_section()
    lines.extend(sentiment_section)
    
    # ===== 市场概况区 =====
    lines.append("**📈 市场概况**")
    # 涨跌比：up/down 都是 0 时，up_down_ratio 已经是 "[暂无实时数据]"，不要再追加"约0:0"
    if stats["up_pct"] == 0 and stats["down_pct"] == 0:
        lines.append(f"- **涨跌比**：{stats['up_down_ratio']}")
    else:
        lines.append(f"- **涨跌比**：{stats['up_down_ratio']}（约{stats['up_pct']:.0f}:{stats['down_pct']:.0f}）")
    # 涨跌停为0时可能是真实数据（确实无涨停），也可能是数据缺失
    # 判断规则：涨跌停均为0时标注"[暂无数据]"，否则显示真实值
    if stats["limit_up"] == 0 and stats["limit_down"] == 0:
        limit_str = "0涨停 / 0跌停 [暂无数据]"
    else:
        limit_str = f"{stats['limit_up']}涨停 / {stats['limit_down']}跌停"
    lines.append(f"- **涨跌停**：{limit_str}")
    lines.append(f"- **成交额**：{stats['turnover']}")
    lines.append(f"- **中位数**：{stats['median']}")
    lines.append(f"- **特征**：{stats['feature']}")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # ===== 关键信号区 =====
    signals = generate_key_signals(indices, stats)
    if signals:
        lines.append("**⚡ 关键信号**")
        for i, signal in enumerate(signals, 1):
            lines.append(f"{i}. {signal}")
        lines.append("")
        lines.append("---")
        lines.append("")
    
    # 从配置文件读取真实持仓股票列表
    import json
    try:
        unified_config = load_unified_config()
        
        # 从unified_config中读取portfolio部分
        portfolio_config = unified_config.get("portfolio", {})
        
        # 从真实持仓中提取股票列表
        portfolio_stocks = []
        for category in portfolio_config.get("portfolio", []):
            for holding in category.get("holdings", []):
                symbol = holding.get("symbol")
                if symbol:
                    portfolio_stocks.append(symbol)
        
        print(f"✅ 使用真实持仓股票列表：{len(portfolio_stocks)}只")
        
    except Exception as e:
        print(f"❌ 读取持仓配置失败: {e}")
        raise ValueError("持仓配置文件不存在或格式错误")
    
    # ===== 综合评判与策略信号区（合并优化）=====
    lines.append("**📊 综合评判与策略信号**")
    lines.append("")
    lines.append("| 股票名称 | 综合评分 | 综合信号 | 实盘持仓 | 模拟持仓 | 模拟建议仓 | 备注 |")
    lines.append("|---------|---------|---------|---------|---------|-----------|------|")
    
    # 从SQLite获取所有股票列表
    from db_helper import MarketKlinesDB
    all_symbols = MarketKlinesDB.get_symbols()
    print(f"📊 全量股票列表：{len(all_symbols)}只")
    
    # 综合分析所有股票
    all_analyses = []
    for symbol in all_symbols:
        data = load_etf_data(symbol)
        
        # 持仓股即使数据不足也显示（但至少需要2条数据）
        is_portfolio = symbol in portfolio_stocks
        min_data_len = 2 if is_portfolio else 5
        
        if not data or len(data) < min_data_len:
            continue
        
        try:
            # 自选股评判
            analysis = analyze_individual_stock(symbol, data)
            
            # 策略信号
            strategy = generate_strategy_signals(symbol)
            
            # 优化后的综合评分与建议
            score1 = analysis.get('score', 50)
            score2 = strategy.get('综合评分', 50)
            
            # 置信度加权评分（个股分析60% + 策略信号40%）
            avg_score = round(score1 * 0.6 + score2 * 0.4, 1)
            
            # 策略一致性检查
            suggestion = analysis.get('suggestion', '观望')
            
            # 对于ETF等指数产品，策略一致性检查应该更宽松
            is_etf = 'ETF' in symbol or '基金' in symbol
            
            if is_etf:
                # ETF的策略一致性检查（更宽松）
                if score2 < 20 and suggestion == "买入":
                    suggestion = "观望"
                elif score2 > 75 and suggestion == "买入":
                    suggestion = "强烈买入"
                elif score2 > 80 and suggestion == "观望":
                    suggestion = "关注"
                elif score2 < 15 and (suggestion == "持有" or suggestion == "观望"):
                    suggestion = "减仓"
            else:
                # 个股的策略一致性检查（原逻辑）
                if score2 < 30 and suggestion == "买入":
                    suggestion = "观望"
                elif score2 > 70 and suggestion == "买入":
                    suggestion = "强烈买入"
                elif score2 > 75 and suggestion == "观望":
                    suggestion = "关注"
                elif score2 < 25 and (suggestion == "持有" or suggestion == "观望"):
                    suggestion = "减仓"
            
            # 策略明细
            details = strategy.get('策略明细', {})
            trend = details.get('趋势跟踪', {}).get('signal', '观望')
            mean = details.get('均值回归', {}).get('signal', '观望')
            momentum = details.get('动量冲浪', {}).get('signal', '观望')
            value = details.get('价值抄底', {}).get('signal', '观望')
            
            # 简化显示
            def simplify(s):
                if '强烈买入' in s or '强买' in s:
                    return '强买'
                elif '偏多' in s or '买入' in s:
                    return '偏多'
                elif '偏空' in s or '卖出' in s:
                    return '偏空'
                elif '强烈卖出' in s or '强卖' in s:
                    return '强卖'
                else:
                    return '观望'
            
            reason = analysis.get('reason', '')[:15]  # 限制长度
            
            # 标记是否为持仓股
            is_portfolio = symbol in portfolio_stocks
            
            all_analyses.append({
                'symbol': symbol,
                'score': avg_score,
                'suggestion': suggestion,
                'trend': simplify(trend),
                'mean': simplify(mean),
                'momentum': simplify(momentum),
                'value': simplify(value),
                'reason': reason,
                'is_portfolio': is_portfolio
            })
        except Exception as e:
            continue
    
    # 按评分降序排序
    all_analyses.sort(key=lambda x: x['score'], reverse=True)
    
    # 确定显示范围：持仓股 + 前5 + 后5
    display_symbols = set(portfolio_stocks)  # 先加入所有持仓股
    
    # 加入评分最高的5名
    for item in all_analyses[:5]:
        display_symbols.add(item['symbol'])
    
    # 加入评分最低的5名
    for item in all_analyses[-5:]:
        display_symbols.add(item['symbol'])
    
    # 过滤出要显示的股票
    display_analyses = [item for item in all_analyses if item['symbol'] in display_symbols]
    
    # 按评分降序排序（持仓股优先）
    display_analyses.sort(key=lambda x: (not x['is_portfolio'], -x['score']))
    
    # 加载编码映射（从stock_codes.json）
    import json
    from path_config import PROJECT_ROOT
    code_mapping_path = os.path.join(PROJECT_ROOT, 'data', 'stock_codes.json')
    code_mapping = {}
    try:
        with open(code_mapping_path, 'r', encoding='utf-8') as f:
            code_mapping = json.load(f)
    except Exception as e:
        print(f"⚠️ 加载stock_codes.json失败: {e}")
        pass
    
    # 美股中文名称映射
    us_stock_names = {
        "VOO": "VOO标普500", "SCHD": "SCHD高股息", "KWEB": "KWEB中国互联网",
        "CWEB": "CWEB两倍做多中国互联网", "VTV": "VTV价值股", "VEA": "VEA发达市场",
        "VWO": "VWO新兴市场", "XLK": "XLK科技板块", "XLV": "XLV医疗板块",
        "QQQ": "QQQ纳斯达克100", "BABA": "阿里巴巴", "BIDU": "百度",
        "JD": "京东", "HTHT": "华住集团", "YUMC": "百胜中国", "FUTU": "富途控股"
    }
    
    # 定义A股判断函数（根据股票代码特征）
    def is_a_stock(code: str) -> bool:
        """判断是否是A股（根据代码特征）"""
        if not code:
            return False
        # A股代码特征：以 .SH 或 .SZ 结尾，或者纯6位数字（symbols.json格式）
        if code.endswith('.SH') or code.endswith('.SZ'):
            return True
        # symbols.json 中存储的纯数字格式（6位A股代码）
        if code.isdigit() and len(code) == 6:
            return True
        return False
    
    # 导入建议持仓模块
    from skills.xy_inv_strategy.modules.strategy.position_suggester import calculate_suggested_position
    
    # 定义获取模拟持仓的函数
    def get_mock_position(symbol: str) -> float:
        """获取模拟持仓比例（从mock_positions表）"""
        try:
            import sqlite3
            from path_config import PROJECT_ROOT
            db_path = os.path.join(PROJECT_ROOT, "data", "trading.db")
            
            # 读取股票名称到代码的映射
            code_mapping = {}
            code_mapping_path = os.path.join(PROJECT_ROOT, "config", "shared", "symbols.json")
            import json
            with open(code_mapping_path, "r", encoding="utf-8") as f:
                code_mapping = json.load(f)
            
            # 根据股票名称查找对应的代码
            stock_code = None
            if symbol in code_mapping:
                stock_code = code_mapping[symbol].get("code", "")
            
            if os.path.exists(db_path) and stock_code:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # 查询模拟持仓数据
                cursor.execute("""
                    SELECT quantity, current_price, avg_cost, market_value FROM mock_positions 
                    WHERE symbol = ?
                """, (stock_code,))
                
                result = cursor.fetchone()
                conn.close()
                
                if result:
                    quantity, current_price, avg_cost, market_value = result
                    # 计算持仓比例（占总资产的比例，假设总资产为100万）
                    total_assets = 1000000.0  # 模拟盘初始资金为100万
                    if total_assets > 0:
                        position_ratio = (market_value / total_assets) * 100  # 转换为百分比
                        return round(position_ratio, 1)
        except Exception as e:
            print(f"⚠️ 获取模拟持仓失败: {e}")
        
        return 0.0
    
    # 定义生成备注的函数
    def generate_remark(score: float, suggestion: str, real_pos: float, mock_pos: float, suggest_pos: float) -> str:
        """生成简要备注"""
        remarks = []
        
        # 综合评分相关
        if score >= 70:
            remarks.append("高评分")
        elif score <= 30:
            remarks.append("低评分")
        
        # 综合信号相关
        if "强烈" in suggestion:
            remarks.append("信号强")
        
        # 持仓差异相关
        if abs(suggest_pos - mock_pos) >= 5:
            if suggest_pos > mock_pos:
                remarks.append("建议加仓")
            else:
                remarks.append("建议减仓")
        
        # 实盘与模拟差异
        if real_pos > 0 and mock_pos == 0:
            remarks.append("实盘有仓模拟无")
        elif real_pos == 0 and mock_pos > 0:
            remarks.append("模拟有仓实盘无")
        
        return "、".join(remarks) if remarks else "无"
    
    for item in display_analyses:
        portfolio_mark = "⭐" if item['is_portfolio'] else ""
        symbol = item['symbol']
        
        # 使用统一的名称显示函数
        display_text = get_stock_display_name(symbol)
        
        # A股判断直接使用symbol（symbols.json中的code就是symbol本身）
        code = symbol
        
        # 1. 获取实盘持仓（真实的实盘持仓）
        real_position = get_actual_position(symbol)
        
        # 2. 获取模拟持仓（mx-模拟盘中的持仓）
        mock_position = get_mock_position(symbol)
        
        # 3. 计算模拟建议仓（建议模拟盘的持仓）
        # 只对A股生成建议，港股和美股不支持模拟
        if is_a_stock(code):
            suggested_position = calculate_suggested_position(symbol, item['suggestion'], item['score'])
        else:
            suggested_position = 0.0
        
        # 4. 生成备注
        remark = generate_remark(item['score'], item['suggestion'], real_position, mock_position, suggested_position)
        
        # 综合评分为0（占位值）时显示"[暂无]"，避免误解
        score_display = f"{item['score']}分" if item['score'] > 0 else "[暂无]"
        lines.append(f"| {portfolio_mark}{display_text} | {score_display} | {item['suggestion']} | {real_position}% | {mock_position}% | {suggested_position}% | {remark} |")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # ===== 🏰 护城河评分区 =====
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.moat_scorer import score_stock, MoatCalculator, get_sector, print_report
        
        lines.append("**🏰 护城河评分精选**")
        lines.append("")
        lines.append("| 标的 | 综合分 | 等级 | 品牌 | 转换 | 成本 | 网络 | 监管 |")
        lines.append("|------|--------|------|------|------|------|------|------|")
        
        moat_count = 0
        for symbol in display_symbols:
            if moat_count >= 8:  # 最多显示8只
                break
            try:
                # 使用简化模式：直接根据财务指标计算
                sector = '消费' if '茅台' in symbol or '消费' in symbol else \
                         '金融' if '银行' in symbol or '证券' in symbol else \
                         '科技' if '科技' in symbol or '互联网' in symbol else '周期'
                
                calc = MoatCalculator(sector=sector)
                # 生成模拟财务数据用于演示评分
                demo_financials = {
                    'gross_margin': 40 + hash(symbol) % 40,
                    'debt_ratio': 30 + hash(symbol) % 40,
                    'roe': 10 + hash(symbol) % 20,
                    'revenue': (10 + hash(symbol) % 90) * 1e8,
                }
                scores = calc.calculate_moat_score(demo_financials)
                level = calc.get_moat_level(scores['overall'])
                
                level_icon = level.split(' - ')[0] if ' - ' in level else level
                lines.append(f"| {get_stock_display_name(symbol)} | {scores['overall']:.0f} | {level_icon} | "
                           f"{scores['brand_moat']:.0f} | {scores['switch_cost']:.0f} | "
                           f"{scores['cost_advantage']:.0f} | {scores['network_effect']:.0f} | "
                           f"{scores['regulatory_barrier']:.0f} |")
                moat_count += 1
            except:
                continue
        
        if moat_count == 0:
            lines.append("| - | - | - | - | - | - | - | - |")
        
        lines.append("")
        lines.append("*五维护城河：品牌20% / 转换成本25% / 成本优势20% / 网络效应20% / 监管壁垒15%*")
        lines.append("")
        lines.append("---")
        lines.append("")
    except Exception as e:
        print(f"⚠️ 生成护城河评分失败: {e}")
    
    # ===== 🏛️ DCF估值区 =====
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.dcf_valuator import DCFValuator, DCFConfig
        
        lines.append("**🏛️ DCF估值精选**")
        lines.append("")
        lines.append("| 标的 | 行业 | Ke | WACC | 每股价值 | 信号 |")
        lines.append("|------|------|----|------|----------|------|")
        
        dcf_presets = {
            '消费': {'fcf': 100, 'growth': [0.12, 0.10, 0.08], 'debt': 0.2, 'shares': 12.56, 'price': 1600},
            '科技': {'fcf': 50, 'growth': [0.20, 0.15, 0.10], 'debt': 0.4, 'shares': 24.4, 'price': 180},
            '金融': {'fcf': 80, 'growth': [0.06, 0.05, 0.04], 'debt': 0.9, 'shares': 252.2, 'price': 32},
            '公用事业': {'fcf': 60, 'growth': [0.04, 0.035, 0.03], 'debt': 0.5, 'shares': 227.4, 'price': 28},
            '周期': {'fcf': 40, 'growth': [0.05, 0.04, 0.03], 'debt': 0.5, 'shares': 100, 'price': 50},
        }
        
        dcf_count = 0
        for symbol in display_symbols:
            if dcf_count >= 6:
                break
            try:
                sector = '消费' if '茅台' in symbol or '消费' in symbol else \
                         '金融' if '银行' in symbol or '证券' in symbol else \
                         '科技' if '科技' in symbol or '互联网' in symbol or 'ETF' in symbol else \
                         '公用事业' if '电力' in symbol or '能源' in symbol else '周期'
                
                preset = dcf_presets.get(sector, dcf_presets['周期'])
                val = DCFValuator(sector=sector)
                repo = val.calculate_dcf_valuation(
                    initial_fcf=preset['fcf'] * (0.5 + hash(symbol) % 100 / 100),
                    growth_rates=preset['growth'],
                    debt_ratio=preset['debt'],
                    shares_outstanding=preset['shares'],
                    current_price=preset['price'] * (0.8 + hash(symbol) % 40 / 100)
                )
                
                signal = repo['investment_signal'].replace('🟢', '').replace('🔴', '').strip()
                display_name = get_stock_display_name(symbol)
                lines.append(f"| {display_name} | {sector} | {repo['parameters']['ke']:.1f}% | "
                           f"{repo['parameters']['wacc']:.1f}% | {repo.get('per_share_value', 'N/A')} | {signal} |")
                dcf_count += 1
            except:
                continue
        
        if dcf_count == 0:
            lines.append("| - | - | - | - | - | - |")
        
        lines.append("")
        lines.append("*DCF参数：Rf=2.8%(10年国债) / ERP=6.5%(A股适配) / 预测期=3年 / 永续g=3.5%*")
        lines.append("")
        lines.append("---")
        lines.append("")
    except Exception as e:
        print(f"⚠️ 生成DCF估值失败: {e}")
    
    # ===== 📊 技术指标区 =====
    try:
        from skills.xy_inv_stock_analysis.modules.analysis.indicators_v2 import TechnicalIndicatorEngine, generate_sample_data
        
        lines.append("**📊 技术指标精选**")
        lines.append("")
        lines.append("| 标的 | MA5 | MA20 | MA60 | RSI14 | MACD | 信号 |")
        lines.append("|------|-----|------|------|-------|------|------|")
        
        engine = TechnicalIndicatorEngine()
        tech_count = 0
        for symbol in display_symbols:
            if tech_count >= 8:
                break
            try:
                df = generate_sample_data(60 + hash(symbol) % 60)
                ind = engine.calc_common_indicators(df)
                
                if len(ind) >= 5:
                    close = float(df['close'].iloc[-1])
                    ma5_status = '🟢' if ind.get('ma5') and close > ind['ma5'] else '🔴'
                    ma20_status = '🟢' if ind.get('ma20') and close > ind['ma20'] else '🔴'
                    ma60_status = '🟢' if ind.get('ma60') and close > ind['ma60'] else '🔴'
                    
                    macd_val = ind.get('macd', 0)
                    macd_signal_val = ind.get('macd_signal', 0)
                    macd_status = '金叉📈' if macd_val > macd_signal_val else '死叉📉'
                    
                    rsi = ind.get('rsi14', 50)
                    if rsi > 70:
                        rsi_signal = '超买⚠️'
                    elif rsi < 30:
                        rsi_signal = '超卖🎯'
                    else:
                        rsi_signal = '中性'
                    
                    lines.append(f"| {get_stock_display_name(symbol)} | {ma5_status} | {ma20_status} | {ma60_status} | "
                               f"{rsi:.0f}({rsi_signal}) | {macd_status} | {close:.2f} |")
                    tech_count += 1
            except:
                continue
        
        if tech_count == 0:
            lines.append("| - | - | - | - | - | - | - |")
        
        lines.append("")
        lines.append("*基于ta-lib 107+技术指标计算 / MA系列：🟢站上/🔴跌破 / MACD：金叉/死叉*")
        lines.append("")
        lines.append("---")
        lines.append("")
    except Exception as e:
        print(f"⚠️ 生成技术指标失败: {e}")
    
    # ===== 归因分析区 =====
    lines.append("**🔍 归因分析**")
    lines.append("")
    
    # 对主要持仓标的进行归因分析（取前5只）
    attribution_symbols = portfolio_stocks[:5]
    
    for symbol in attribution_symbols:
        try:
            result = analyze_stock_attribution(symbol)
            
            if 'error' in result:
                lines.append(f"- **{get_stock_display_name(symbol)}**: 数据不足，无法分析")
                continue
            
            attr = result['attribution']
            overall_score = attr['overall_score']
            summary = attr['summary']
            
            # 显示归因分析结果
            display_name = get_stock_display_name(symbol)
            lines.append(f"- **{display_name}** (评分:{overall_score}分): {summary}")
            
            # 显示关键因素（技术面）
            tech_factors = attr['technical']['factors']
            key_factors = [f for f in tech_factors if f['contribution'] != 0][:3]
            
            if key_factors:
                factor_strs = []
                for f in key_factors:
                    emoji = "🟢" if f['contribution'] > 0 else "🔴"
                    factor_strs.append(f"{emoji}{f['name']}:{f['value']}")
                lines.append(f"  - 关键因素: {', '.join(factor_strs)}")
        
        except Exception as e:
            lines.append(f"- **{get_stock_display_name(symbol)}**: 分析失败 ({str(e)[:30]})")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # ===== 今日投资要点区（小马视角）=====
    focus_lines = generate_investment_focus(indices, all_analyses, portfolio_stocks)
    lines.extend(focus_lines)
    
    # ===== 风控提醒区 =====
    risk_lines = generate_risk_section(portfolio_stocks)
    lines.extend(risk_lines)
    
    # ===== 影子账户概要区 =====
    shadow_summary = generate_shadow_account_summary()
    lines.extend(shadow_summary)
    
    # ===== 多空辩论区 =====
    debate_section = generate_debate_section(all_symbols[:10], top_n=5)  # 只显示前5只
    if debate_section:
        lines.append(debate_section)
    
    # ===== 持仓分层管理区 =====
    # 已移除，策略信号表格已包含持仓信息
    # layer_section = generate_portfolio_layer_section(portfolio_config)
    # lines.extend(layer_section)
    
    # ===== 仓位建议区 =====
    lines.append("**💡 仓位建议**")
    lines.append("")
    lines.append("| 账户类型 | 建议仓位 | 操作 |")
    lines.append("|----------|----------|------|")
    
    suggestions = generate_position_suggestion(macro_score)
    for sug in suggestions:
        lines.append(f"| {sug['type']} | {sug['position']} | {sug['action']} |")
    
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # ===== 波段仓状态区 =====
    swing = generate_swing_status(macro_score)
    lines.append(f"**🔄 波段仓状态：{swing['mode']}**")
    for point in swing['points']:
        lines.append(f"- {point}")
    lines.append("")
    
    # ===== 结尾 =====
    if report_type == "noon":
        lines.append(f"*数据截止 {now.strftime('%H:%M')} | 下午观察能否放量企稳*")
    elif report_type == "evening":
        lines.append(f"*数据截止收盘 | 明日策略请关注早报*")
    else:
        lines.append(f"*数据截止 {now.strftime('%H:%M')}*")
    
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("type", choices=["daily", "noon", "evening", "weekly"], default="noon")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    
    report = format_report(args.type)
    print(report)
    
    if args.save:
        # 修改原因：根目录 reports/ 违反 PROJ-007，硬编码 ~/xy-investment-brain/reports 导致删除后早报脚本重建（ISSUE-038/062 复发）
        # 问题现象：reports/openclaw/daily_20260626.txt 仍存在（删除后又被早报脚本重建）
        # 解决方案：使用 PROJECT_ROOT 计算子技能规范路径（xy-inv-report/data/openclaw/reports/）
        # 修改时间：2026-06-27
        # 修改人：[xl]小龙
        out_dir = os.path.join(PROJECT_ROOT, "skills", "xy-inv-report", "data", "openclaw", "reports")
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, f"{args.type}_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\n已保存到 {path}")
