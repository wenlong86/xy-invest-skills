#!/usr/bin/env python3
"""
向阳投资大脑 - 数据库操作工具
提供统一的数据库访问接口
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional

# 数据库路径 - 统一使用 path_config 管理（单点真相）
# 2026-06-28 修复：避免 from skills.xy_inv_tools... 这种下划线依赖（实际目录是连字符 xy-inv-tools）
import sys as _sys, os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_path_config_dir = _os.path.join(_HERE)  # 同目录
_sys.path.insert(0, _path_config_dir)
from path_config import DB_PATH as _DB_PATH, get_db_path as _get_db_path
DB_PATH = _get_db_path()  # 不存在或 0 字节时直接抛错，避免静默用错库


def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 支持字典式访问
    return conn


class StrategySignalsDB:
    """策略信号数据库操作"""
    
    @staticmethod
    def save_signal(signal: Dict) -> int:
        """
        保存单条策略信号
        
        Args:
            signal: {
                "symbol": "腾讯控股",
                "date": "2026-04-30",
                "check_time": "2026-04-30T17:05:00",
                "price": 467.8,
                "score": 65,
                "signal": "趋势跟踪建议买入",
                "action": "建议买入",
                "reason": "多头排列 | 突破中轨",
                "is_position": True,
                "weight": 7.97
            }
        
        Returns:
            插入的记录ID
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO strategy_signals 
            (symbol, date, check_time, price, score, signal, action, reason, is_position, weight)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            signal.get('symbol'),
            signal.get('date'),
            signal.get('check_time'),
            signal.get('price'),
            signal.get('score'),
            signal.get('signal'),
            signal.get('action'),
            signal.get('reason'),
            1 if signal.get('is_position') else 0,
            signal.get('weight', 0)
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def save_signals_batch(signals: List[Dict]) -> int:
        """
        批量保存策略信号
        
        Returns:
            插入的记录数量
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        count = 0
        for signal in signals:
            cursor.execute('''
                INSERT INTO strategy_signals 
                (symbol, date, check_time, price, score, signal, action, reason, is_position, weight)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                signal.get('symbol'),
                signal.get('date'),
                signal.get('check_time'),
                signal.get('price'),
                signal.get('score'),
                signal.get('signal'),
                signal.get('action'),
                signal.get('reason'),
                1 if signal.get('is_position') else 0,
                signal.get('weight', 0)
            ))
            count += 1
        
        conn.commit()
        conn.close()
        
        return count
    
    @staticmethod
    def get_signals_by_date(date: str) -> List[Dict]:
        """获取某日期的所有信号"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM strategy_signals 
            WHERE date = ? 
            ORDER BY score DESC
        ''', (date,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_signals_by_symbol(symbol: str, limit: int = 100) -> List[Dict]:
        """获取某只标的的历史信号"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM strategy_signals 
            WHERE symbol = ? 
            ORDER BY date DESC 
            LIMIT ?
        ''', (symbol, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_buy_signals(limit: int = 100) -> List[Dict]:
        """获取所有买入信号"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM strategy_signals 
            WHERE action LIKE '%买入%' 
            ORDER BY date DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_statistics(symbol: str = None) -> Dict:
        """统计信号分布"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if symbol:
            cursor.execute('''
                SELECT 
                    COUNT(*) as total,
                    COUNT(CASE WHEN action LIKE '%买入%' THEN 1 END) as buy_count,
                    COUNT(CASE WHEN action LIKE '%卖出%' THEN 1 END) as sell_count,
                    COUNT(CASE WHEN action = '持有' THEN 1 END) as hold_count
                FROM strategy_signals 
                WHERE symbol = ?
            ''', (symbol,))
        else:
            cursor.execute('''
                SELECT 
                    COUNT(*) as total,
                    COUNT(CASE WHEN action LIKE '%买入%' THEN 1 END) as buy_count,
                    COUNT(CASE WHEN action LIKE '%卖出%' THEN 1 END) as sell_count,
                    COUNT(CASE WHEN action = '持有' THEN 1 END) as hold_count
                FROM strategy_signals
            ''')
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else {}


class StopLossDB:
    """止损监控数据库操作"""
    
    @staticmethod
    def save_check(check: Dict) -> int:
        """
        保存止损检查记录
        
        Args:
            check: {
                "symbol": "KWEB.US",
                "check_time": "2026-04-30T14:00:00",
                "current_price": 28.28,
                "stop_loss_price": 26.69,
                "cost_price": 38.13,
                "loss_pct": -25.83,
                "triggered": 0,
                "alert_sent": 0,
                "notes": ""
            }
        
        Returns:
            插入的记录ID
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO stop_loss_checks 
            (symbol, check_time, current_price, stop_loss_price, cost_price, loss_pct, triggered, alert_sent, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            check.get('symbol'),
            check.get('check_time'),
            check.get('current_price'),
            check.get('stop_loss_price'),
            check.get('cost_price'),
            check.get('loss_pct'),
            1 if check.get('triggered') else 0,
            1 if check.get('alert_sent') else 0,
            check.get('notes', '')
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def get_triggered_alerts(date: str = None) -> List[Dict]:
        """获取触发止损的记录"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if date:
            cursor.execute('''
                SELECT * FROM stop_loss_checks 
                WHERE triggered = 1 AND date(check_time) = ?
                ORDER BY check_time DESC
            ''', (date,))
        else:
            cursor.execute('''
                SELECT * FROM stop_loss_checks 
                WHERE triggered = 1 
                ORDER BY check_time DESC 
                LIMIT 100
            ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]


class BacktestDB:
    """回测结果数据库操作"""
    
    @staticmethod
    def save_result(result: Dict) -> int:
        """
        保存回测结果
        
        Args:
            result: {
                "symbol": "腾讯控股",
                "strategy": "trend",
                "backtest_date": "2026-04-30",
                "start_date": "2024-01-01",
                "end_date": "2026-04-30",
                "total_trades": 4,
                "win_rate": 75.0,
                "total_return": 23.48,
                "max_drawdown": 7.28,
                "profit_factor": 4.23,
                "conclusion": "策略有效"
            }
        
        Returns:
            插入的记录ID
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO backtest_results 
            (symbol, strategy, backtest_date, start_date, end_date, 
             total_trades, win_rate, total_return, max_drawdown, profit_factor, conclusion)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            result.get('symbol'),
            result.get('strategy'),
            result.get('backtest_date'),
            result.get('start_date'),
            result.get('end_date'),
            result.get('total_trades'),
            result.get('win_rate'),
            result.get('total_return'),
            result.get('max_drawdown'),
            result.get('profit_factor'),
            result.get('conclusion')
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def get_results_by_symbol(symbol: str) -> List[Dict]:
        """获取某只标的的所有回测结果"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM backtest_results 
            WHERE symbol = ? 
            ORDER BY backtest_date DESC
        ''', (symbol,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_best_strategies(limit: int = 10) -> List[Dict]:
        """获取表现最好的策略"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT symbol, strategy, win_rate, total_return, profit_factor
            FROM backtest_results 
            ORDER BY total_return DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]


class MacroDataDB:
    """宏观数据库操作"""
    
    @staticmethod
    def save_indicator(indicator: Dict) -> int:
        """
        保存单条宏观指标
        
        Args:
            indicator: {
                "date": "20260430",
                "indicator_name": "SHIBOR",
                "value": 1.5,
                "status": "normal",
                "note": "默认值"
            }
        
        Returns:
            插入的记录ID
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO macro_indicators 
            (date, indicator_name, value, status, note)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            indicator.get('date'),
            indicator.get('indicator_name'),
            indicator.get('value'),
            indicator.get('status'),
            indicator.get('note')
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def save_indicators_batch(date: str, indicators: Dict, summary: Dict = None) -> int:
        """
        批量保存宏观指标
        
        Args:
            date: 日期 (YYYYMMDD)
            indicators: {"SHIBOR": {"value": 1.5, "status": "normal", "note": ""}, ...}
            summary: {"composite_score": 65, "macro_label": "经济向好", "last_update": "..."}
        
        Returns:
            插入的记录数量
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        count = 0
        for indicator_name, indicator_data in indicators.items():
            cursor.execute('''
                INSERT OR REPLACE INTO macro_indicators 
                (date, indicator_name, value, status, note)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                date,
                indicator_name,
                indicator_data.get('value'),
                indicator_data.get('status'),
                indicator_data.get('note')
            ))
            count += 1
        
        # 保存摘要
        if summary:
            cursor.execute('''
                INSERT OR REPLACE INTO macro_summary 
                (date, composite_score, macro_label, last_update)
                VALUES (?, ?, ?, ?)
            ''', (
                date,
                summary.get('composite_score'),
                summary.get('macro_label'),
                summary.get('last_update')
            ))
        
        conn.commit()
        conn.close()
        
        return count
    
    @staticmethod
    def get_indicators_by_date(date: str) -> List[Dict]:
        """获取某日期的所有宏观指标"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM macro_indicators 
            WHERE date = ?
        ''', (date,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_summary_by_date(date: str) -> Optional[Dict]:
        """获取某日期的宏观摘要"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM macro_summary 
            WHERE date = ?
        ''', (date,))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    @staticmethod
    def get_latest_summary() -> Optional[Dict]:
        """获取最新的宏观摘要"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM macro_summary 
            ORDER BY date DESC 
            LIMIT 1
        ''')
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None


class SentimentDB:
    """市场情绪数据库操作"""
    
    @staticmethod
    def save_sentiment(sentiment: Dict) -> int:
        """
        保存市场情绪数据
        
        Args:
            sentiment: {
                "date": "20260428",
                "total_stocks": 5000,
                "up_count": 2500,
                "down_count": 2000,
                "flat_count": 500,
                "limit_up": 50,
                "limit_down": 30,
                "up_ratio": 0.5,
                "sentiment_score": 50,
                "sentiment_label": "乐观",
                "last_update": "...",
                "market": "ashare"  # 新增：市场标识（ashare/hk/us）
            }
        
        Returns:
            插入的记录ID
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 获取市场标识，默认为A股
        market = sentiment.get('market', 'ashare')
        date = sentiment.get('date')
        
        # 使用 date + market 作为唯一标识，避免同一日期不同市场的数据冲突
        cursor.execute('''
            INSERT OR REPLACE INTO market_sentiment 
            (date, total_stocks, up_count, down_count, flat_count, 
             limit_up, limit_down, up_ratio, sentiment_score, 
             sentiment_label, last_update, market)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            date,
            sentiment.get('total_stocks'),
            sentiment.get('up_count'),
            sentiment.get('down_count'),
            sentiment.get('flat_count'),
            sentiment.get('limit_up'),
            sentiment.get('limit_down'),
            sentiment.get('up_ratio'),
            sentiment.get('sentiment_score'),
            sentiment.get('sentiment_label'),
            sentiment.get('last_update'),
            market
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def get_sentiment_by_date(date: str) -> Optional[Dict]:
        """获取某日期的情绪数据"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM market_sentiment 
            WHERE date = ?
        ''', (date,))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    @staticmethod
    def get_latest_sentiment(market: str = 'ashare') -> Optional[Dict]:
        """
        获取最新的情绪数据

        Args:
            market: 市场标识（ashare/hk/us 或 中文 A股/港股/美股），默认为A股

        Returns:
            最新的情绪数据

        修改原因：报告引擎一直读到 [暂无实时数据]，ISSUE-029 排查发现市场情绪数据有采集但查询不到
        问题现象：原查询 SELECT * FROM market_sentiment WHERE market='ashare' ORDER BY date DESC LIMIT 1
                  1) 表里 market 字段存的是中文 'A股'，英文标识永远查不到 → 必然空
                  2) 即使查到单行，真实表结构是 fetch_sentiment_data_unified.py 写的行式存储
                     (date/market/indicator/value/...)，而 save_sentiment 期望的列
                     (total_stocks/up_count/down_count/...) 实际不存在 → dict 字段全 None
        解决方案：
                  1) 双 market 标识映射（ashare↔A股、hk↔港股、us↔美股）
                  2) 兼容两套数据形态：先按行式聚合（真实表结构），再尝试旧聚合列（兼容性）
        修改时间：2026-06-17
        修改人：[xl]小龙
        """
        # 英文↔中文 market 标识双兼容
        market_alias_map = {
            'ashare': ['ashare', 'A股'],
            'hk': ['hk', '港股'],
            'us': ['us', '美股'],
        }
        market_aliases = market_alias_map.get(market, [market])

        conn = get_db_connection()
        cursor = conn.cursor()

        # 路径A：行式表（fetch_sentiment_data_unified.py 实际写入的结构）
        # 查询最新一天该市场的所有 indicator 行，聚合为报告引擎期望的 dict
        placeholders = ','.join('?' for _ in market_aliases)
        cursor.execute(f'''
            SELECT * FROM market_sentiment
            WHERE market IN ({placeholders})
            ORDER BY date DESC, fetch_time DESC
        ''', market_aliases)
        rows = cursor.fetchall()

        if rows:
            # 取最新一天的数据（可能跨多市场，按 date 分组取最大）
            latest_date = rows[0]['date']
            day_rows = [r for r in rows if r['date'] == latest_date]

            # 按 indicator 聚合为 dict
            indicators = {}
            for r in day_rows:
                indicators[r['indicator']] = {
                    'value': r['value'],
                    'unit': r['unit'],
                    'note': r['note'],
                }

            # 提取报告引擎期望的核心字段
            up_count = int(indicators.get('up_count', {}).get('value') or 0)
            down_count = int(indicators.get('down_count', {}).get('value') or 0)
            total_amount_value = indicators.get('total_amount', {}).get('value')
            up_down_ratio = indicators.get('up_down_ratio', {}).get('value')
            total = up_count + down_count

            result = {
                'date': latest_date,
                'total_stocks': total,
                'up_count': up_count,
                'down_count': down_count,
                'flat_count': max(0, total - up_count - down_count),
                'limit_up': int(indicators.get('limit_up', {}).get('value') or 0),
                'limit_down': int(indicators.get('limit_down', {}).get('value') or 0),
                'up_ratio': up_down_ratio if up_down_ratio else (
                    round(up_count / total, 4) if total > 0 else 0
                ),
                'sentiment_score': 50,  # 行式表没存score，给中性默认值
                'sentiment_label': '',
                'last_update': day_rows[0]['fetch_time'],
                'market': market,
                '_source': 'market_sentiment_row_aggregated',
                '_total_amount_value': total_amount_value,  # 报告引擎需的成交额（亿元）
            }
            conn.close()
            return result

        # 路径B：旧聚合列（save_sentiment 路径，向后兼容）
        cursor.execute(f'''
            SELECT * FROM market_sentiment
            WHERE market IN ({placeholders})
            ORDER BY date DESC
            LIMIT 1
        ''', market_aliases)
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    @staticmethod
    def get_sentiment_history(limit: int = 30) -> List[Dict]:
        """获取情绪历史数据"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM market_sentiment 
            ORDER BY date DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]


class PositionHistoryDB:
    """持仓历史数据库操作"""
    
    @staticmethod
    def save_position(position: Dict) -> int:
        """
        保存持仓快照
        
        Args:
            position: {
                "date": "2026-04-30",
                "snapshot_time": "2026-04-30T22:27:00",
                "data": "{...}",  # JSON格式的完整持仓数据
                "summary": "A股64.23%, 港股25.11%, 美股10.65%",
                "total_allocation": 100.0,
                "market_breakdown": "{\"A股\": 64.23, \"港股\": 25.11, \"美股\": 10.65}"
            }
        
        Returns:
            插入的记录ID
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO position_history 
            (date, snapshot_time, data, summary, total_allocation, market_breakdown)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            position.get('date'),
            position.get('snapshot_time'),
            position.get('data'),
            position.get('summary'),
            position.get('total_allocation', 100),
            position.get('market_breakdown')
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def get_position_by_date(date: str) -> Optional[Dict]:
        """获取某日期的持仓快照"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM position_history 
            WHERE date = ?
        ''', (date,))
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    @staticmethod
    def get_latest_position() -> Optional[Dict]:
        """获取最新的持仓快照"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM position_history 
            ORDER BY date DESC 
            LIMIT 1
        ''')
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    @staticmethod
    def get_position_history(limit: int = 30) -> List[Dict]:
        """获取持仓历史数据"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, date, snapshot_time, summary, total_allocation, market_breakdown, created_at
            FROM position_history 
            ORDER BY date DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]


class InvestmentJournalDB:
    """投资日志数据库操作"""
    
    @staticmethod
    def save_trade(trade: Dict) -> int:
        """
        保存交易记录
        
        Args:
            trade: {
                "date": "2026-05-01",
                "symbol": "腾讯控股",
                "action": "买入",
                "price": 467.8,
                "quantity": 100,
                "amount": 46780,
                "reason": "趋势跟踪策略",
                "strategy": "trend",
                "pnl": None,
                "notes": "突破前高"
            }
        
        Returns:
            插入的记录ID
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO investment_journal 
            (date, symbol, action, price, quantity, amount, reason, strategy, pnl, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            trade.get('date'),
            trade.get('symbol'),
            trade.get('action'),
            trade.get('price'),
            trade.get('quantity'),
            trade.get('amount'),
            trade.get('reason'),
            trade.get('strategy'),
            trade.get('pnl'),
            trade.get('notes')
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def get_trades_by_date(date: str) -> List[Dict]:
        """获取某日期的所有交易记录"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM investment_journal 
            WHERE date = ? 
            ORDER BY created_at DESC
        ''', (date,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_trades_by_symbol(symbol: str, limit: int = 100) -> List[Dict]:
        """获取某只标的的交易历史"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM investment_journal 
            WHERE symbol = ? 
            ORDER BY date DESC 
            LIMIT ?
        ''', (symbol, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_all_trades(limit: int = 100) -> List[Dict]:
        """获取所有交易记录"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM investment_journal 
            ORDER BY date DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_trade_statistics(symbol: str = None) -> Dict:
        """统计交易情况"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if symbol:
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_trades,
                    COUNT(CASE WHEN action = '买入' THEN 1 END) as buy_count,
                    COUNT(CASE WHEN action = '卖出' THEN 1 END) as sell_count,
                    SUM(CASE WHEN action = '买入' THEN amount ELSE 0 END) as total_buy_amount,
                    SUM(CASE WHEN action = '卖出' THEN amount ELSE 0 END) as total_sell_amount,
                    SUM(CASE WHEN pnl IS NOT NULL THEN pnl ELSE 0 END) as total_pnl
                FROM investment_journal 
                WHERE symbol = ?
            ''', (symbol,))
        else:
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_trades,
                    COUNT(CASE WHEN action = '买入' THEN 1 END) as buy_count,
                    COUNT(CASE WHEN action = '卖出' THEN 1 END) as sell_count,
                    SUM(CASE WHEN action = '买入' THEN amount ELSE 0 END) as total_buy_amount,
                    SUM(CASE WHEN action = '卖出' THEN amount ELSE 0 END) as total_sell_amount,
                    SUM(CASE WHEN pnl IS NOT NULL THEN pnl ELSE 0 END) as total_pnl
                FROM investment_journal
            ''')
        
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else {}


class AgentCollaborationDB:
    """Agent协作系统数据库操作"""
    
    @staticmethod
    def save_task(task: Dict) -> bool:
        """保存任务"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.save_task(task)
        except Exception as e:
            print(f"❌ 保存任务失败: {e}")
            return False
    
    @staticmethod
    def get_task(task_id: str) -> Optional[Dict]:
        """获取任务信息"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.get_task(task_id)
        except Exception as e:
            print(f"❌ 获取任务信息失败: {e}")
            return None
    
    @staticmethod
    def update_task_status(task_id: str, status: str) -> bool:
        """更新任务状态"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.update_task_status(task_id, status)
        except Exception as e:
            print(f"❌ 更新任务状态失败: {e}")
            return False
    
    @staticmethod
    def save_log_entry(log_entry: Dict) -> bool:
        """保存日志条目"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.save_log_entry(log_entry)
        except Exception as e:
            print(f"❌ 保存日志失败: {e}")
            return False
    
    @staticmethod
    def get_task_logs(task_id: str) -> List[Dict]:
        """获取任务日志"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.get_task_logs(task_id)
        except Exception as e:
            print(f"❌ 获取任务日志失败: {e}")
            return []
    
    @staticmethod
    def get_agent_logs(agent: str, time_range: Optional[Dict] = None) -> List[Dict]:
        """获取Agent日志"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.get_agent_logs(agent, time_range)
        except Exception as e:
            print(f"❌ 获取Agent日志失败: {e}")
            return []
    
    @staticmethod
    def save_agent_status(agent_status: Dict) -> bool:
        """保存Agent状态"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.save_agent_status(agent_status)
        except Exception as e:
            print(f"❌ 保存Agent状态失败: {e}")
            return False
    
    @staticmethod
    def get_agent_status(agent_id: str) -> Optional[Dict]:
        """获取Agent状态"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.get_agent_status(agent_id)
        except Exception as e:
            print(f"❌ 获取Agent状态失败: {e}")
            return None
    
    @staticmethod
    def save_message(message: Dict) -> bool:
        """保存消息"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.save_message(message)
        except Exception as e:
            print(f"❌ 保存消息失败: {e}")
            return False
    
    @staticmethod
    def get_pending_message(receiver: str) -> Optional[Dict]:
        """获取待处理消息"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.get_pending_message(receiver)
        except Exception as e:
            print(f"❌ 获取待处理消息失败: {e}")
            return None
    
    @staticmethod
    def update_message_status(message_id: int, status: str) -> bool:
        """更新消息状态"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.update_message_status(message_id, status)
        except Exception as e:
            print(f"❌ 更新消息状态失败: {e}")
            return False
    
    @staticmethod
    def save_response(message_id: int, response: Dict, status: str = "completed") -> bool:
        """保存响应"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.save_response(message_id, response, status)
        except Exception as e:
            print(f"❌ 保存响应失败: {e}")
            return False
    
    @staticmethod
    def get_response(message_id: int) -> Optional[Dict]:
        """获取响应"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.get_response(message_id)
        except Exception as e:
            print(f"❌ 获取响应失败: {e}")
            return None
    
    @staticmethod
    def save_broadcast(broadcast: Dict) -> bool:
        """保存广播消息"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.save_broadcast(broadcast)
        except Exception as e:
            print(f"❌ 保存广播消息失败: {e}")
            return False
    
    @staticmethod
    def get_broadcast_messages(topic: str, start_time: Optional[str] = None) -> List[Dict]:
        """获取广播消息"""
        try:
            from modules.agent.common.db_operations import AgentCollaborationDB as AgentDB
            agent_db = AgentDB()
            return agent_db.get_broadcast_messages(topic, start_time)
        except Exception as e:
            print(f"❌ 获取广播消息失败: {e}")
            return []

# 测试代码
if __name__ == "__main__":
    print("="*60)
    print("🧪 测试数据库操作工具")
    print("="*60)
    
    # 测试策略信号保存
    print("\n测试1: 保存策略信号")
    test_signal = {
        "symbol": "腾讯控股",
        "date": "2026-04-30",
        "check_time": "2026-04-30T23:35:00",
        "price": 467.8,
        "score": 65,
        "signal": "趋势跟踪建议买入",
        "action": "建议买入",
        "reason": "多头排列 | 突破中轨",
        "is_position": True,
        "weight": 7.97
    }
    
    record_id = StrategySignalsDB.save_signal(test_signal)
    print(f"✅ 保存成功，记录ID: {record_id}")
    
    # 测试查询
    print("\n测试2: 查询策略信号")
    signals = StrategySignalsDB.get_signals_by_symbol("腾讯控股", limit=5)
    print(f"✅ 查询到 {len(signals)} 条记录")
    
    # 测试统计
    print("\n测试3: 统计信号分布")
    stats = StrategySignalsDB.get_statistics("腾讯控股")
    print(f"✅ 统计结果: {stats}")
    
    print(f"\n{'='*60}")
    print("✅ 数据库操作工具测试完成")
    print("="*60)


class MarketKlinesDB:
    """K线数据库操作"""
    
    @staticmethod
    def save_kline(kline: Dict) -> int:
        """保存单条K线数据"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO market_klines 
            (symbol, date, open, high, low, close, volume, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            kline.get('symbol'),
            kline.get('date'),
            kline.get('open'),
            kline.get('high'),
            kline.get('low'),
            kline.get('close'),
            kline.get('volume'),
            datetime.now().isoformat()
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return record_id
    
    @staticmethod
    def save_klines_batch(klines: List[Dict]) -> int:
        """批量保存K线数据（增量更新，忽略重复数据）"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        count = 0
        for kline in klines:
            # 使用 INSERT OR IGNORE 避免重复插入
            cursor.execute('''
                INSERT OR IGNORE INTO market_klines 
                (symbol, date, open, high, low, close, volume, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                kline.get('symbol'),
                kline.get('date'),
                kline.get('open'),
                kline.get('high'),
                kline.get('low'),
                kline.get('close'),
                kline.get('volume'),
                datetime.now().isoformat()
            ))
            if cursor.rowcount > 0:
                count += 1
        
        conn.commit()
        conn.close()
        
        return count
    
    @staticmethod
    def get_klines(symbol: str, limit: int = 500) -> List[Dict]:
        """获取K线数据
        【2026-06-15 技能拆分后修复】支持代码/名称双向查询
        原数据库 symbol 存中文名（如"沪深300指数"），脚本查代码（如"sh000300"）找不到
        解决：如果 symbol 是代码，自动反查名称后查询
        """
        conn = get_db_connection()
        cursor = conn.cursor()

        # 【2026-06-15】优先尝试直接查（名称格式）
        cursor.execute('''
            SELECT date, open, high, low, close, volume
            FROM market_klines
            WHERE symbol = ?
            ORDER BY date DESC
            LIMIT ?
        ''', (symbol, limit))
        rows = cursor.fetchall()

        # 【2026-06-15】如果用代码查不到（0条），尝试反查：code → name
        if not rows and symbol and len(symbol) < 16:  # 代码都是 sh000300/hkHSI 形式
            try:
                cursor.execute('''
                    SELECT name FROM symbol_code_mapping WHERE code = ?
                ''', (symbol,))
                mapping = cursor.fetchone()
                if mapping:
                    actual_name = mapping[0]
                    cursor.execute('''
                        SELECT date, open, high, low, close, volume
                        FROM market_klines
                        WHERE symbol = ?
                        ORDER BY date DESC
                        LIMIT ?
                    ''', (actual_name, limit))
                    rows = cursor.fetchall()
            except Exception:
                pass  # mapping 表可能不存在，静默降级

        conn.close()
        
        klines = []
        for row in reversed(rows):
            klines.append({
                'date': row[0],
                'open': row[1],
                'high': row[2],
                'low': row[3],
                'close': row[4],
                'volume': row[5]
            })
        
        return klines
    
    @staticmethod
    def get_latest_date(symbol: str) -> Optional[str]:
        """获取最新数据日期"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT MAX(date) FROM market_klines WHERE symbol = ?
        ''', (symbol,))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result and result[0] else None
    
    @staticmethod
    def get_symbols() -> List[str]:
        """获取所有标的列表"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT symbol FROM market_klines ORDER BY symbol
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        return [row[0] for row in rows]
    
    @staticmethod
    def count_records(symbol: str = None) -> int:
        """统计记录数量"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if symbol:
            cursor.execute('SELECT COUNT(*) FROM market_klines WHERE symbol = ?', (symbol,))
        else:
            cursor.execute('SELECT COUNT(*) FROM market_klines')
        
        count = cursor.fetchone()[0]
        conn.close()
        
        return count


# ============================================================
# 共享数据操作（跨平台公共数据）
# ============================================================

# 共享数据库路径
SHARED_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 
                               "data", "shared", "investment_brain.db")


def get_shared_db_connection():
    """获取共享数据库连接"""
    conn = sqlite3.connect(SHARED_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


class SharedPositionsDB:
    """共享持仓数据库操作（所有平台共用）"""
    
    @staticmethod
    def get_all_positions() -> List[Dict]:
        """获取所有共享持仓"""
        conn = get_shared_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shared_positions ORDER BY category, allocation DESC')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def get_position(symbol: str) -> Optional[Dict]:
        """获取指定标的的持仓"""
        conn = get_shared_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shared_positions WHERE symbol = ?', (symbol,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    @staticmethod
    def upsert_position(position: Dict) -> bool:
        """新增或更新持仓"""
        conn = get_shared_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO shared_positions
            (symbol, code, category, allocation, cost_price, currency, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            position.get('symbol'),
            position.get('code'),
            position.get('category'),
            position.get('allocation'),
            position.get('cost_price'),
            position.get('currency'),
            position.get('updated_at', datetime.now().isoformat())
        ))
        conn.commit()
        conn.close()
        return True
    
    @staticmethod
    def delete_position(symbol: str) -> bool:
        """删除指定标的持仓"""
        conn = get_shared_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM shared_positions WHERE symbol = ?', (symbol,))
        conn.commit()
        conn.close()
        return True
    
    @staticmethod
    def get_total_allocation() -> float:
        """获取总持仓比例"""
        conn = get_shared_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT SUM(allocation) FROM shared_positions')
        row = cursor.fetchone()
        conn.close()
        return row[0] if row and row[0] else 0
    
    @staticmethod
    def get_positions_by_category(category: str) -> List[Dict]:
        """按类别获取持仓"""
        conn = get_shared_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shared_positions WHERE category = ? ORDER BY allocation DESC', (category,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    @staticmethod
    def count_positions() -> int:
        """统计持仓数量"""
        conn = get_shared_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM shared_positions')
        count = cursor.fetchone()[0]
        conn.close()
        return count
