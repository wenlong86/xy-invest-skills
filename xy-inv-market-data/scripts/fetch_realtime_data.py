#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时行情数据拉取脚本
设计目标: 拉取当日盘中实时数据，解决历史K线接口滞后的问题

========================================
📋 问题背景
========================================
- 历史K线接口只能拉取到昨天收盘的数据
- 盘中需要当日实时数据（午报用上午数据，晚报用全天数据）
- 腾讯云访问东方财富/新浪财经API受限

========================================
📋 解决方案
========================================
- 使用腾讯财经API（稳定可用）
- 拉取所有自选股标的的当日实时数据
- 存入数据库（日期格式：YYYYMMDD）

========================================
📋 使用方式
========================================
  拉取实时数据：
    python3 fetch_realtime_data.py

创建时间: 2026-06-02 | 创建人: [xl]小龙
"""

import requests
import json
import sqlite3
import re
from datetime import datetime, timedelta
from pathlib import Path

import akshare as ak

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent  # skills/xy-inv-market-data/ → 项目根

# 数据库路径
DB_PATH = PROJECT_ROOT / "skills" / "xy-inv-market-data" / "data" / "hermes" / "investment_brain.db"

# 腾讯财经API
TENCENT_API = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"


class RealtimeDataFetcher:
    """实时数据拉取器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.today = datetime.now().strftime('%Y%m%d')
        self.success_count = 0
        self.fail_count = 0
        self.errors = []
    
    def load_symbols(self):
        """加载标的配置"""
        config_path = PROJECT_ROOT / "config" / "shared" / "symbols.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def fetch_from_tencent(self, name, code):
        """从腾讯财经拉取实时数据"""
        try:
            # 确定市场代码
            if code.startswith('sh') or code.startswith('sz'):
                market = code[:2]
                symbol = code[2:]
                tencent_code = code
            elif code.startswith('hk'):
                market = 'hk'
                symbol = code[2:]
                tencent_code = code
            elif code.startswith('.'):
                # 美股指数
                return self.fetch_us_index_from_tencent(name, code)
            else:
                # 默认A股
                if code.startswith('6'):
                    tencent_code = f"sh{code}"
                else:
                    tencent_code = f"sz{code}"
            
            # 拉取最近35天的数据（包含今天）
            from datetime import datetime, timedelta
            end_date = datetime.now()
            start_date = end_date - timedelta(days=35)
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            
            # 构建腾讯财经URL
            url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
            params = {
                'param': f"{tencent_code},day,{start_str},{end_str},500,qfq",
            }
            
            import urllib.request
            req = urllib.request.Request(
                f"{url}?param={tencent_code},day,{start_str},{end_str},500,qfq",
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            raw = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
            
            # 解析JSON
            import json
            data = json.loads(raw)
            
            if data.get('code') != 0:
                return None
            
            # 提取数据
            data_section = data.get('data', {})
            if isinstance(data_section, list):
                return None
            
            # 确定字段名（A股用qfqday，其他用day）
            field = 'qfqday' if tencent_code.startswith('sh') or tencent_code.startswith('sz') else 'day'
            raw_data = data_section.get(tencent_code, {}).get(field, [])
            
            # 如果qfqday为空，尝试day
            if not raw_data:
                raw_data = data_section.get(tencent_code, {}).get('day', [])
            
            if not raw_data or len(raw_data) == 0:
                return None
            
            # 最新一条就是今天的数据
            latest = raw_data[-1]
            
            return {
                'date': latest[0].replace('-', ''),  # 转换为YYYYMMDD格式
                'open': float(latest[1]) if latest[1] else 0,
                'close': float(latest[2]) if latest[2] else 0,
                'high': float(latest[3]) if latest[3] else 0,
                'low': float(latest[4]) if latest[4] else 0,
                'volume': float(latest[5]) if latest[5] else 0,
            }
        except Exception as e:
            self.errors.append(f"{name}: {str(e)}")
            return None
    
    def fetch_us_index_from_tencent(self, name, code):
        """从腾讯财经拉取美股指数"""
        # 美股指数暂时跳过，使用AKShare接口
        return None

    def fetch_us_etf_from_akshare(self, name, code):
        """从AKShare拉取美股ETF/个股数据"""
        try:
            df = ak.stock_us_daily(symbol=code, adjust='qfq')
            if df is None or df.empty:
                return None

            # 找到今天或最近一天的数据
            today_str = self.today
            # 尝试找到今天的记录
            today_data = df[df['date'] == today_str]
            if not today_data.empty:
                row = today_data.iloc[-1]
            else:
                # 取最近一条
                row = df.iloc[-1]

            return {
                'date': str(row['date']).replace('-', ''),
                'open': float(row['open']),
                'close': float(row['close']),
                'high': float(row['high']),
                'low': float(row['low']),
                'volume': float(row['volume']),
            }
        except Exception as e:
            self.errors.append(f"{name}(AKShare): {str(e)}")
            return None
    
    def save_to_database(self, symbol, data):
        """保存到数据库"""
        if not DB_PATH.exists():
            print(f"❌ 数据库不存在: {DB_PATH}")
            return False
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        try:
            # 检查是否已存在
            cursor.execute('''
                SELECT COUNT(*) FROM market_klines 
                WHERE symbol = ? AND date = ?
            ''', (symbol, data['date']))
            
            if cursor.fetchone()[0] > 0:
                # 更新
                cursor.execute('''
                    UPDATE market_klines 
                    SET open = ?, close = ?, high = ?, low = ?, volume = ?
                    WHERE symbol = ? AND date = ?
                ''', (data['open'], data['close'], data['high'], data['low'], data['volume'],
                      symbol, data['date']))
            else:
                # 插入
                cursor.execute('''
                    INSERT INTO market_klines (symbol, date, open, close, high, low, volume)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (symbol, data['date'], data['open'], data['close'], data['high'], data['low'], data['volume']))
            
            conn.commit()
            return True
        except Exception as e:
            print(f"❌ 保存失败 {symbol}: {e}")
            return False
        finally:
            conn.close()
    
    def fetch_all(self):
        """拉取所有标的的实时数据"""
        symbols = self.load_symbols()
        
        print("\n" + "="*70)
        print("📊 开始拉取实时行情数据")
        print(f"日期: {self.today} {datetime.now().strftime('%H:%M:%S')}")
        print("="*70)
        
        # 过滤掉注释字段
        symbol_list = [(name, info) for name, info in symbols.items() 
                       if not name.startswith('_')]
        
        print(f"共 {len(symbol_list)} 个标的待拉取\n")
        
        for name, info in symbol_list:
            code = info.get('code', '')
            symbol_type = info.get('type', '')
            
            # 跳过美股指数（暂时）
            if code.startswith('.'):
                print(f"跳过 {name} ({code}) - 美股指数暂不支持")
                continue
            
            print(f"拉取 {name} ({code})...", end=" ")
            
            # 美股ETF/个股使用AKShare
            if symbol_type == 'us':
                data = self.fetch_us_etf_from_akshare(name, code)
            else:
                data = self.fetch_from_tencent(name, code)
            
            if data:
                # 保存到数据库
                if self.save_to_database(code, data):
                    self.success_count += 1
                    print(f"✅ 成功 - 最新价: {data['close']:.2f}")
                else:
                    self.fail_count += 1
                    print("❌ 保存失败")
            else:
                self.fail_count += 1
                print("❌ 拉取失败")
        
        print(f"\n✅ 成功: {self.success_count} 个")
        print(f"❌ 失败: {self.fail_count} 个")
        
        if self.errors:
            print("\n【错误信息】")
            for error in self.errors[:10]:  # 只显示前10个错误
                print(f"  ❌ {error}")


def main():
    """主函数"""
    fetcher = RealtimeDataFetcher()
    fetcher.fetch_all()


if __name__ == "__main__":
    main()
