#!/usr/bin/env python3
"""
数据源健康检查脚本

功能：
1. 检查A股/港股/美股数据源可用性
2. 检查数据质量
3. 生成健康报告
4. 支持告警通知

使用方法：
    python3 scripts/check_data_source_health.py
    python3 scripts/check_data_source_health.py --alert
"""

import os
import sys
import sqlite3
from datetime import datetime
from typing import Dict, List

_current_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(os.path.dirname(_current_dir))
_tools_path = os.path.join(_project_root, 'xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)

from modules.core.path_config import DATA_PATH


class DataSourceHealthChecker:
    """数据源健康检查器"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(DATA_PATH, 'investment_brain.db')
        self.db_path = db_path
        self.results = {}
    
    def check_database(self) -> Dict:
        """检查数据库"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 检查标的数量
            cursor.execute('SELECT COUNT(DISTINCT symbol) FROM market_klines')
            symbol_count = cursor.fetchone()[0]
            
            # 检查K线数据量
            cursor.execute('SELECT COUNT(*) FROM market_klines')
            kline_count = cursor.fetchone()[0]
            
            # 检查最新数据日期
            cursor.execute('SELECT MAX(date) FROM market_klines')
            latest_date = cursor.fetchone()[0]
            
            conn.close()
            
            # 判断健康状态
            if symbol_count >= 60 and kline_count >= 70000:
                status = "healthy"
                message = f"数据库正常：{symbol_count}只标的，{kline_count}条数据"
            elif symbol_count >= 50 and kline_count >= 50000:
                status = "degraded"
                message = f"数据库降级：{symbol_count}只标的，{kline_count}条数据"
            else:
                status = "unhealthy"
                message = f"数据库异常：{symbol_count}只标的，{kline_count}条数据"
            
            return {
                "status": status,
                "message": message,
                "symbol_count": symbol_count,
                "kline_count": kline_count,
                "latest_date": latest_date
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"数据库检查失败: {str(e)}"
            }
    
    def check_a_share_source(self) -> Dict:
        """检查A股数据源"""
        try:
            from skills.xy_inv_market_data.modules.data_fetch.a_share_fetcher import AShareFetcher
            fetcher = AShareFetcher()
            
            # 测试获取数据
            test_symbol = "600690"  # 海尔智家
            data = fetcher.fetch_realtime(test_symbol)
            
            if data and 'price' in data:
                return {
                    "status": "healthy",
                    "message": "A股数据源正常",
                    "test_symbol": test_symbol,
                    "price": data.get('price')
                }
            else:
                return {
                    "status": "degraded",
                    "message": "A股数据源返回数据异常"
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"A股数据源异常: {str(e)}"
            }
    
    def check_hk_source(self) -> Dict:
        """检查港股数据源"""
        try:
            from skills.xy_inv_market_data.modules.data_fetch.hk_fetcher import HKFetcher
            fetcher = HKFetcher()
            
            # 测试获取数据
            test_symbol = "00700"  # 腾讯控股
            data = fetcher.fetch_realtime(test_symbol)
            
            if data and 'price' in data:
                return {
                    "status": "healthy",
                    "message": "港股数据源正常",
                    "test_symbol": test_symbol,
                    "price": data.get('price')
                }
            else:
                return {
                    "status": "degraded",
                    "message": "港股数据源返回数据异常"
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"港股数据源异常: {str(e)}"
            }
    
    def check_us_source(self) -> Dict:
        """检查美股数据源"""
        try:
            from skills.xy_inv_market_data.modules.data_fetch.us_fetcher import USFetcher
            fetcher = USFetcher()
            
            # 测试获取数据
            test_symbol = "VOO"  # 标普500 ETF
            data = fetcher.fetch_realtime(test_symbol)
            
            if data and 'price' in data:
                return {
                    "status": "healthy",
                    "message": "美股数据源正常",
                    "test_symbol": test_symbol,
                    "price": data.get('price')
                }
            else:
                return {
                    "status": "degraded",
                    "message": "美股数据源返回数据异常"
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"美股数据源异常: {str(e)}"
            }
    
    def run_all_checks(self) -> Dict:
        """运行所有检查"""
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "checks": {
                "database": self.check_database(),
                "a_share": self.check_a_share_source(),
                "hk": self.check_hk_source(),
                "us": self.check_us_source()
            }
        }
        
        # 计算整体状态
        statuses = [check["status"] for check in self.results["checks"].values()]
        
        if all(s == "healthy" for s in statuses):
            self.results["overall_status"] = "healthy"
            self.results["overall_message"] = "所有数据源正常"
        elif any(s == "unhealthy" for s in statuses):
            self.results["overall_status"] = "unhealthy"
            self.results["overall_message"] = "部分数据源异常"
        else:
            self.results["overall_status"] = "degraded"
            self.results["overall_message"] = "部分数据源降级"
        
        return self.results
    
    def generate_report(self) -> str:
        """生成报告"""
        if not self.results:
            self.run_all_checks()
        
        lines = []
        lines.append("=" * 70)
        lines.append("📊 数据源健康检查报告")
        lines.append(f"检查时间: {self.results['timestamp']}")
        lines.append("=" * 70)
        
        # 整体状态
        overall = self.results["overall_status"]
        overall_emoji = "✅" if overall == "healthy" else "⚠️" if overall == "degraded" else "❌"
        lines.append(f"\n{overall_emoji} 整体状态: {overall.upper()}")
        lines.append(f"   {self.results['overall_message']}")
        
        # 各数据源状态
        lines.append("\n" + "-" * 70)
        lines.append("📋 各数据源状态:")
        
        for source, check in self.results["checks"].items():
            status = check["status"]
            emoji = "✅" if status == "healthy" else "⚠️" if status == "degraded" else "❌"
            lines.append(f"\n{emoji} {source}:")
            lines.append(f"   状态: {status}")
            lines.append(f"   说明: {check['message']}")
        
        lines.append("\n" + "=" * 70)
        
        return "\n".join(lines)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='数据源健康检查')
    parser.add_argument('--alert', action='store_true', help='发送告警通知')
    args = parser.parse_args()
    
    checker = DataSourceHealthChecker()
    
    # 运行检查
    results = checker.run_all_checks()
    
    # 生成报告
    report = checker.generate_report()
    print(report)
    
    # 返回退出码
    if results["overall_status"] == "healthy":
        return 0
    elif results["overall_status"] == "degraded":
        return 1
    else:
        return 2


if __name__ == "__main__":
    sys.exit(main())
