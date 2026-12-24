#!/usr/bin/env python3
"""
情绪数据更新状态监控脚本

功能：
1. 检查情绪数据是否及时更新
2. 检查数据质量是否正常
3. 发送告警通知（如果数据过期或异常）

使用方法：
    python3 scripts/monitor_sentiment_update.py
    python3 scripts/monitor_sentiment_update.py --alert
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import argparse
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

# 添加项目根目录到Python路径
_current_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(os.path.dirname(_current_dir))
sys.path.insert(0, _project_root)

from modules.core.path_config import DATA_PATH


class SentimentMonitor:
    """情绪数据更新监控器"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(DATA_PATH, 'investment_brain.db')
        self.db_path = db_path
    
    def check_data_status(self) -> Dict:
        """
        检查情绪数据状态
        
        Returns:
            {
                'ashare': {'date': '20260506', 'total': 8400, 'status': 'ok'},
                'hk': {'date': '20260506', 'total': 2753, 'status': 'ok'},
                'overall_status': 'ok'
            }
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        result = {}
        
        # 检查A股情绪数据
        cursor.execute('''
            SELECT date, total_stocks, up_count, down_count, sentiment_score
            FROM market_sentiment 
            WHERE market = 'ashare'
            ORDER BY date DESC
            LIMIT 1
        ''')
        ashare_row = cursor.fetchone()
        
        if ashare_row:
            result['ashare'] = {
                'date': ashare_row[0],
                'total': ashare_row[1],
                'up': ashare_row[2],
                'down': ashare_row[3],
                'score': ashare_row[4]
            }
        else:
            result['ashare'] = None
        
        # 检查港股情绪数据
        cursor.execute('''
            SELECT date, total_stocks, up_count, down_count, sentiment_score
            FROM market_sentiment 
            WHERE market = 'hk'
            ORDER BY date DESC
            LIMIT 1
        ''')
        hk_row = cursor.fetchone()
        
        if hk_row:
            result['hk'] = {
                'date': hk_row[0],
                'total': hk_row[1],
                'up': hk_row[2],
                'down': hk_row[3],
                'score': hk_row[4]
            }
        else:
            result['hk'] = None
        
        conn.close()
        
        # 判断整体状态
        today = datetime.now().strftime('%Y%m%d')
        
        ashare_ok = result.get('ashare') and result['ashare']['date'] == today
        hk_ok = result.get('hk') and result['hk']['date'] == today
        
        if ashare_ok and hk_ok:
            result['overall_status'] = 'ok'
        elif ashare_ok or hk_ok:
            result['overall_status'] = 'partial'
        else:
            result['overall_status'] = 'missing'
        
        return result
    
    def check_data_quality(self) -> Dict:
        """
        检查数据质量
        
        Returns:
            {
                'ashare': {'quality': 'good', 'issues': []},
                'hk': {'quality': 'good', 'issues': []}
            }
        """
        status = self.check_data_status()
        result = {}
        
        for market in ['ashare', 'hk']:
            data = status.get(market)
            
            if not data:
                result[market] = {
                    'quality': 'missing',
                    'issues': ['数据缺失']
                }
                continue
            
            issues = []
            
            # 检查数据完整性
            if market == 'ashare' and data['total'] < 8000:
                issues.append(f"股票总数不足: {data['total']} < 8000")
            elif market == 'hk' and data['total'] < 2700:
                issues.append(f"股票总数不足: {data['total']} < 2700")
            
            # 检查数据合理性
            if data['up'] + data['down'] > data['total']:
                issues.append(f"涨跌数据异常: 涨{data['up']} + 跌{data['down']} > 总数{data['total']}")
            
            if issues:
                result[market] = {
                    'quality': 'warning',
                    'issues': issues
                }
            else:
                result[market] = {
                    'quality': 'good',
                    'issues': []
                }
        
        return result
    
    def generate_report(self, include_quality: bool = True) -> str:
        """生成监控报告"""
        status = self.check_data_status()
        
        lines = []
        lines.append("=" * 70)
        lines.append("📊 情绪数据更新监控报告")
        lines.append("=" * 70)
        lines.append(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"当前日期: {datetime.now().strftime('%Y%m%d')}")
        lines.append("=" * 70)
        
        # A股情绪数据
        lines.append("\n【A股情绪数据】")
        ashare = status.get('ashare')
        if ashare:
            lines.append(f"  日期: {ashare['date']}")
            lines.append(f"  总数: {ashare['total']}")
            lines.append(f"  涨跌: 涨{ashare['up']} / 跌{ashare['down']}")
            lines.append(f"  评分: {ashare['score']}")
            
            today = datetime.now().strftime('%Y%m%d')
            if ashare['date'] == today:
                lines.append("  状态: ✅ 今日已更新")
            else:
                days_ago = (datetime.now() - datetime.strptime(ashare['date'], '%Y%m%d')).days
                lines.append(f"  状态: ⚠️ 数据过期（{days_ago}天前）")
        else:
            lines.append("  状态: ❌ 数据缺失")
        
        # 港股情绪数据
        lines.append("\n【港股情绪数据】")
        hk = status.get('hk')
        if hk:
            lines.append(f"  日期: {hk['date']}")
            lines.append(f"  总数: {hk['total']}")
            lines.append(f"  涨跌: 涨{hk['up']} / 跌{hk['down']}")
            lines.append(f"  评分: {hk['score']}")
            
            today = datetime.now().strftime('%Y%m%d')
            if hk['date'] == today:
                lines.append("  状态: ✅ 今日已更新")
            else:
                days_ago = (datetime.now() - datetime.strptime(hk['date'], '%Y%m%d')).days
                lines.append(f"  状态: ⚠️ 数据过期（{days_ago}天前）")
        else:
            lines.append("  状态: ❌ 数据缺失")
        
        # 整体状态
        lines.append("\n" + "=" * 70)
        overall = status.get('overall_status', 'unknown')
        if overall == 'ok':
            lines.append("✅ 整体状态: 正常")
        elif overall == 'partial':
            lines.append("⚠️ 整体状态: 部分数据过期或缺失")
        else:
            lines.append("❌ 整体状态: 数据过期或缺失")
        
        # 数据质量检查
        if include_quality:
            lines.append("\n" + "=" * 70)
            lines.append("📋 数据质量检查")
            lines.append("=" * 70)
            
            quality = self.check_data_quality()
            
            for market, q in quality.items():
                market_name = "A股" if market == "ashare" else "港股"
                lines.append(f"\n{market_name}:")
                lines.append(f"  质量: {q['quality']}")
                if q['issues']:
                    for issue in q['issues']:
                        lines.append(f"  - {issue}")
        
        lines.append("\n" + "=" * 70)
        
        return "\n".join(lines)
    
    def send_alert(self, message: str):
        """发送告警通知"""
        # 这里可以集成到消息推送系统
        print(f"[ALERT] {message}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='情绪数据更新监控')
    parser.add_argument('--alert', action='store_true', help='发送告警通知')
    parser.add_argument('--quality', action='store_true', help='检查数据质量')
    
    args = parser.parse_args()
    
    monitor = SentimentMonitor()
    
    # 生成监控报告
    report = monitor.generate_report(include_quality=args.quality)
    print(report)
    
    # 检查是否需要发送告警
    status = monitor.check_data_status()
    
    if args.alert and status['overall_status'] != 'ok':
        # 发送告警
        if status['overall_status'] == 'missing':
            monitor.send_alert("情绪数据缺失，请立即检查！")
        elif status['overall_status'] == 'partial':
            monitor.send_alert("部分情绪数据过期或缺失，请检查！")
    
    # 返回退出码
    if status['overall_status'] == 'ok':
        return 0
    elif status['overall_status'] == 'partial':
        return 1
    else:
        return 2


if __name__ == "__main__":
    sys.exit(main())
