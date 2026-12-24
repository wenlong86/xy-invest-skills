#!/usr/bin/env python3
"""
数据回补器 - DataBackfiller

用于检测和回补缺失的历史K线数据
"""

import os
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from skills.xy_inv_tools.modules.core.db_helper import KlineDB
from skills.xy_inv_market_data.modules.data_fetch import DataFetcherRouter


class DataBackfiller:
    """数据回补器"""

    def __init__(self):
        self.db = KlineDB()
        self.fetcher_router = DataFetcherRouter()
        self.logger = None
        self._init_logger()

    def _init_logger(self):
        """初始化日志记录器"""
        try:
            from modules.utils.logger import get_logger
            self.logger = get_logger("DataBackfiller")
        except ImportError:
            self.logger = None

    def _log(self, message: str, level: str = "info"):
        """记录日志"""
        if self.logger:
            if level == "error":
                self.logger.error(message)
            elif level == "warning":
                self.logger.warning(message)
            else:
                self.logger.info(message)
        else:
            print(f"[{level.upper()}] {message}")

    def check_gaps(self, symbol: str, expected_days: int = 60) -> List[dict]:
        """
        检查数据缺口

        Args:
            symbol: 标的代码
            expected_days: 期望检查的天数

        Returns:
            缺口列表，每个缺口包含 start_date, end_date, gap_days
        """
        try:
            klines = self.db.get_klines(symbol, limit=expected_days)
            if not klines:
                return []

            gaps = []
            dates = [k['date'] for k in klines]
            dates.sort()

            # 计算预期的日期范围
            today = datetime.now().strftime('%Y-%m-%d')
            expected_start = (datetime.now() - timedelta(days=expected_days)).strftime('%Y-%m-%d')

            # 检查首尾是否完整
            if dates[0] > expected_start:
                gaps.append({
                    'start_date': expected_start,
                    'end_date': dates[0],
                    'gap_days': (datetime.strptime(dates[0], '%Y-%m-%d') - 
                                datetime.strptime(expected_start, '%Y-%m-%d')).days
                })

            # 检查中间缺口
            for i in range(1, len(dates)):
                prev_date = datetime.strptime(dates[i-1], '%Y-%m-%d')
                curr_date = datetime.strptime(dates[i], '%Y-%m-%d')
                days_diff = (curr_date - prev_date).days
                
                if days_diff > 1:
                    gaps.append({
                        'start_date': (prev_date + timedelta(days=1)).strftime('%Y-%m-%d'),
                        'end_date': (curr_date - timedelta(days=1)).strftime('%Y-%m-%d'),
                        'gap_days': days_diff - 1
                    })

            return gaps

        except Exception as e:
            self._log(f"检查 {symbol} 数据缺口失败: {e}", "error")
            return []

    def backfill(self, symbol: str, start_date: str, end_date: str) -> bool:
        """
        回补指定日期范围的数据

        Args:
            symbol: 标的代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        Returns:
            是否成功
        """
        try:
            self._log(f"开始回补 {symbol}: {start_date} ~ {end_date}")
            
            # 获取数据源类型
            fetcher = self.fetcher_router.get_fetcher(symbol)
            if not fetcher:
                self._log(f"无法找到 {symbol} 的数据源", "error")
                return False

            # 获取历史K线数据
            klines = fetcher.get_kline_history(symbol, start_date, end_date)
            if not klines:
                self._log(f"{symbol} 未获取到历史数据", "warning")
                return False

            # 写入数据库
            success_count = 0
            for kline in klines:
                try:
                    self.db.insert_kline(kline)
                    success_count += 1
                except Exception as e:
                    self._log(f"写入 {symbol} K线失败: {e}", "warning")

            self._log(f"{symbol} 回补完成，成功写入 {success_count} 条数据")
            return True

        except Exception as e:
            self._log(f"回补 {symbol} 失败: {e}", "error")
            return False

    def auto_backfill_if_needed(self, threshold: float = 0.95) -> Dict[str, bool]:
        """
        如果数据质量低于阈值，自动回补

        Args:
            threshold: 数据质量阈值，默认95%

        Returns:
            各标的回补结果
        """
        results = {}
        
        try:
            from modules.data_quality_checker import DataQualityScorer
            
            # 获取所有标的
            symbols = self.db.get_all_symbols()
            if not symbols:
                self._log("未找到任何标的", "warning")
                return results

            for symbol in symbols:
                try:
                    # 检查数据质量
                    quality = DataQualityScorer.check_symbol(symbol)
                    
                    if quality < threshold:
                        self._log(f"{symbol} 数据质量 {quality:.1f}% 低于阈值 {threshold*100}%，需要回补")
                        
                        # 检查缺口
                        gaps = self.check_gaps(symbol)
                        
                        if gaps:
                            for gap in gaps:
                                success = self.backfill(symbol, gap['start_date'], gap['end_date'])
                                results[symbol] = success
                        else:
                            self._log(f"{symbol} 数据质量低但未检测到缺口")
                            results[symbol] = True
                    else:
                        self._log(f"{symbol} 数据质量 {quality:.1f}% 正常")
                        results[symbol] = True

                except Exception as e:
                    self._log(f"处理 {symbol} 时出错: {e}", "error")
                    results[symbol] = False

            return results

        except ImportError:
            self._log("无法导入 DataQualityScorer，跳过质量检查", "warning")
            return results

    def check_all_symbols(self) -> Dict[str, List[dict]]:
        """
        检查所有标的的数据缺口

        Returns:
            各标的的缺口信息
        """
        gaps_by_symbol = {}
        
        try:
            symbols = self.db.get_all_symbols()
            for symbol in symbols:
                gaps = self.check_gaps(symbol)
                if gaps:
                    gaps_by_symbol[symbol] = gaps
            
            return gaps_by_symbol

        except Exception as e:
            self._log(f"检查所有标的失败: {e}", "error")
            return gaps_by_symbol

    def backfill_all(self) -> Dict[str, bool]:
        """
        回补所有标的的数据

        Returns:
            各标的回补结果
        """
        results = {}
        
        try:
            gaps_by_symbol = self.check_all_symbols()
            
            for symbol, gaps in gaps_by_symbol.items():
                self._log(f"{symbol} 发现 {len(gaps)} 个数据缺口")
                
                all_success = True
                for gap in gaps:
                    success = self.backfill(symbol, gap['start_date'], gap['end_date'])
                    if not success:
                        all_success = False
                
                results[symbol] = all_success
            
            return results

        except Exception as e:
            self._log(f"批量回补失败: {e}", "error")
            return results


if __name__ == "__main__":
    # 测试数据回补器
    backfiller = DataBackfiller()
    
    print("=" * 60)
    print("🦐 数据回补器测试")
    print("=" * 60)
    
    # 检查所有标的缺口
    gaps = backfiller.check_all_symbols()
    
    if gaps:
        print("\n📊 发现数据缺口:")
        for symbol, gaps_list in gaps.items():
            print(f"\n{symbol}:")
            for gap in gaps_list:
                print(f"  - {gap['start_date']} ~ {gap['end_date']} ({gap['gap_days']}天)")
        
        # 询问是否回补
        choice = input("\n是否进行回补? (y/n): ")
        if choice.lower() == 'y':
            results = backfiller.backfill_all()
            
            print("\n✅ 回补结果:")
            for symbol, success in results.items():
                status = "成功" if success else "失败"
                print(f"  {symbol}: {status}")
    else:
        print("✅ 所有标的数据完整，无需回补")
