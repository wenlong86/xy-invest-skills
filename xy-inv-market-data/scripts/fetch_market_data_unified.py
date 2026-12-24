#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一行情数据拉取脚本
设计目标:多市场、多数据源、自动降级、交叉验证、数据质量校验

========================================
📋 数据情况汇总（2026-05-31统计）
========================================
- 总记录数：220,585条
- 历史数据时长：1993-11-19 ~ 2026-05-29（33年）
- 数据完整性：✅ 已完成（所有标的都已拉取完整历史数据）
- 最长历史数据：海尔智家（1993年上市）

========================================
📋 相关文档链接
========================================
📊 数据拉取情况汇总报告：docs/数据拉取情况汇总报告.md
💾 数据库建表语句：docs/数据库建表语句.md#一行情数据表
📖 完整使用指南：docs/数据拉取完整使用指南.md
📚 学习报告链接：
- 行情数据应用：docs/行情数据拉取使用指南.md
- 数据源探索：docs/learning/2026-05-30_Darwin-Skill学习报告.md
- 学习报告索引：docs/LEARNING_REPORT_INDEX.md



📋 配套说明文档：docs/数据拉取配套说明.md
   - 怎么拉的：接口说明、拉取命令、数据源
   - 怎么用：投资决策价值、应用场景、学习资料
   - 点击查看：docs/数据拉取配套说明.md#一行情数据

数据拉取全貌文档: docs/data_source_research/DATA_FETCH_OVERVIEW.md

渠道排序（三市场各2-3渠道，2026-05-31确定）:
- A股: ①AKShare ②TickFlow ③腾讯财经
- 港股: ①AKShare ②TickFlow ③腾讯财经
- 美股: ①AKShare ②TickFlow ③腾讯财经

数据起点: 2000-01-01
赋权方式: 统一存储前复权（qfq）数据
  - AKShare: adjust='qfq'
  - TickFlow: adjust='forward'
  - 腾讯财经: param=...,qfq
  ⚠️ 禁止：不复权或其他复权方式混用！

实时行情接口（2026-05-31新增）:
  背景：历史K线接口在收盘后才能拉取当日数据，盘中无法获取
  解决：盘中使用实时接口拉取当日数据，确保午报能用上午的数据
  
  A股实时接口: stock_zh_a_spot_em（东方财富-沪深京A股实时行情）
  港股实时接口: 待研究
  美股实时接口: 待研究
  
  增量拉取策略:
  1. 先尝试实时接口拉取当日数据
  2. 再用历史接口拉取最近30天数据
  3. 合并两者：实时数据覆盖当日的历史数据

╔═══════════════════════════════════════════════════════════════╗
║                     ⚠️ 使用方式（重要！）                        ║
╠═══════════════════════════════════════════════════════════════╣
║  增量拉取（默认，最近30天，每天盘中多次）：                    ║
║    python3 fetch_market_data_unified.py                       ║
║                                                               ║
║  全量拉取（2000年至今，每周六用）：                            ║
║    python3 fetch_market_data_unified.py --full                ║
║                                                               ║
║  身份标记：自动检测（环境变量 > Git分支 > 工作目录 > 默认）    ║
║  数据库路径：data/{platform}/investment_brain.db               ║
║  小龙：data/openclaw/investment_brain.db                      ║
║  小马：skills/xy-inv-market-data/data/hermes/investment_brain.db                        ║
╚═══════════════════════════════════════════════════════════════╝

安全保障（全量模式）:
  ① 自动备份数据库到 data/{platform}/backups/
  ② INSERT OR IGNORE - 已有数据不会被覆盖
  ③ 验证数据质量，失败时告警

创建时间: 2026-05-30 | 创建人: [xl]小龙
修改时间: 2026-05-31 | 修改人: [xl]小龙
修改内容: 添加实时行情接口，解决盘中无法拉取当日数据的问题

---
修改记录:
2026-05-30 [xl]小龙: 创建高级版统一入口
2026-05-31 [xl]小龙: 重构
  ①更新渠道排序(TickFlow首选)
  ②添加TickFlow方法(fetch_from_tickflow)
  ③实现交叉验证(cross_source_validate)
  ④实现腾讯财经港股(fetch_from_tencent)
  ⑤修复AKShare A股(stock_zh_a_hist被封→改stock_zh_a_daily)
  ⑥修复日期格式问题(datetime.date和str混合格式→统一normalize_date)
2026-05-31 [xl]小龙: 
  ①修复identify_market()识别港股tencent/hk_stock类型
  ②新增--mode full|incremental参数，支持全量/增量两种模式
  ③新增init_database()初始化数据库表
  ④全量模式：交叉验证+降级，适合建库
  ⑤增量模式：只拉最近30天+不做交叉验证，适合盘中多次更新
"""
import sqlite3
import json
import time
import argparse
import socket
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta

# 添加项目根目录到sys.path，以便导入modules模块
import sys
# 【技能拆分修复】结构变为 skills/xy-inv-market-data/scripts/ → parents[2] 为 skills/ 根目录
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# 使用统一路径配置模块（自动带身份标记）
from path_config import DATA_PATH, get_role_nickname, get_platform

# 添加公共能力模块路径（用于日志记录）
# 【技能拆分修复】parents[2]→parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'common'))
try:
    from log_service import DailyProgressLogger
except ImportError:
    DailyProgressLogger = None

# 【技能拆分修复】结构变为 skills/xy-inv-market-data/scripts/ → parents[1] 为子技能根目录
BASE_DIR = Path(__file__).resolve().parents[1]
# 修改原因：删除硬编码的DATA_PATH定义，使用path_config导入的DATA_PATH（自动带身份标记）
# 问题现象：数据拉取失败，日志显示"数据库不存在: data/investment_brain.db"
# 解决方案：使用path_config的DATA_PATH（data/openclaw/investment_brain.db 或 skills/xy-inv-market-data/data/hermes/investment_brain.db）
# 修改时间：2026-06-01
# 修改人：[xl]小龙
# 注释掉硬编码的DATA_PATH，使用导入的DATA_PATH
# DATA_PATH = BASE_DIR / "data"

MARKET_DATA_SOURCES = {
    'hk': {
        'name': '港股',
        'sources': [
            {'name': 'akshare',  'priority': 1},  # 专业数据源，复权算法可靠
            {'name': 'tickflow', 'priority': 2},  # 备选
            {'name': 'tencent',  'priority': 3},  # 第三备选
        ]
    },
    'a_etf': {
        'name': 'A股ETF',
        'sources': [
            {'name': 'tencent',  'priority': 1},  # 腾讯财经A股最稳定
            {'name': 'akshare', 'priority': 2},  # 备选
            {'name': 'tickflow', 'priority': 3},  # 第三备选
        ]
    },
    'a_stock': {
        'name': 'A股股票',
        'sources': [
            {'name': 'tencent',  'priority': 1},  # 腾讯财经A股最稳定
            {'name': 'akshare', 'priority': 2},  # 备选
            {'name': 'tickflow', 'priority': 3},  # 第三备选
        ]
    },
    'us': {
        'name': '美股',
        'sources': [
            {'name': 'akshare',  'priority': 1},  # 专业数据源
            {'name': 'tickflow', 'priority': 2},  # 备选
        ]
    },
    'a_index': {
        'name': 'A股指数',
        'sources': [
            {'name': 'akshare',  'priority': 1},  # AKShare指数接口
            {'name': 'tencent',  'priority': 2},  # 腾讯财经备选
        ]
    },
    'us_index': {
        'name': '美股指数',
        'sources': [
            {'name': 'akshare',  'priority': 1},  # AKShare美股指数接口
        ]
    },
    'vix': {
        'name': 'VIX恐慌指数',
        'sources': [
            {'name': 'cboe',  'priority': 1},  # CBOE官方CSV
        ]
    },
}


class UnifiedMarketDataFetcher:
    def __init__(self):
        """
        初始化统一行情数据拉取器
        
        说明：数据库路径自动带身份标记，无需传参
        - 小龙运行时：data/openclaw/investment_brain.db
        - 小马运行时：skills/xy-inv-market-data/data/hermes/investment_brain.db
        
        身份检测优先级：环境变量 > Git分支 > 工作目录 > 默认
        """
        # 数据库路径：data/{platform}/investment_brain.db（自动带身份标记）
        self.db_path = Path(DATA_PATH) / "investment_brain.db"
        
        # 确保数据库目录存在
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.conn = None
        self.cursor = None
        self.stats = {
            'total': 0, 'success': 0, 'failed': 0, 'skipped': 0,
            'cross_check': 0, 'cross_alert': 0, 'invalid_data': 0,
            'details': []  # 记录每个标的的详细情况
        }

    def connect_db(self) -> bool:
        if not self.db_path.exists():
            # 数据库不存在时，先创建空文件（init_database会负责建表）
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self.db_path.touch()
            print(f"📝 创建新数据库: {self.db_path}")
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        return True

    def close_db(self):
        if self.conn:
            self.conn.close()

    def init_database(self) -> bool:
        """初始化数据库表"""
        try:
            self.connect_db()
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS market_klines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    date TEXT NOT NULL,
                    open REAL, high REAL, low REAL, close REAL, volume REAL,
                    source TEXT,
                    ktype TEXT DEFAULT 'K_DAY',
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now')),
                    UNIQUE(symbol, date, ktype)
                )
            ''')
            self.conn.commit()
            return True
        except Exception as e:
            print(f"       ❌ 初始化数据库失败: {e}")
            return False
        finally:
            self.close_db()

    def normalize_date(self, val) -> str:
        """统一转换为 YYYYMMDD 格式（处理datetime.date和str两种）"""
        s = str(val)
        return s.replace('-', '') if '-' in s else s

    def to_tickflow_code(self, code: str, market: str) -> str:
        c = code.lower()
        if market == 'hk':
            return c.replace('hk', '').zfill(5) + '.HK'
        elif market in ['a_etf', 'a_stock']:
            return c.replace('sh', '').replace('sz', '').zfill(6) + '.SH'
        elif market == 'us':
            return c.upper() + '.US'
        return code

    def to_akshare_code(self, code: str, market: str) -> str:
        c = code.lower()
        if market == 'hk':
            return c.replace('hk', '').zfill(5)
        elif market in ['a_etf', 'a_stock', 'a_index']:
            # A股ETF、A股股票、A股指数：保持sh/sz前缀
            # 修改原因：修复深圳股票被错误补sh前缀的bug
            # 问题现象：002/003开头的深市股票被补sh前缀，导致腾讯/AKShare接口返回空数据
            # 解决方案：按代码首位自动判断深沪前缀（0/3→sz, 6/5/9→sh）
            # 修改时间：2026-06-17
            # 修改人：[xl]小龙
            if not c.startswith('sh') and not c.startswith('sz'):
                c = self._infer_a_share_prefix(c.zfill(6))
            return c
        elif market in ['us', 'us_index']:
            # 美股、美股指数：保持原样（大写）
            return c.upper()
        return code

    def to_tencent_code(self, code: str, market: str) -> str:
        c = code.lower()
        if market == 'hk':
            # 修改原因：修复港股代码重复加hk前缀的bug
            # 问题现象：原始代码hk00700被转换成hkhk00700，导致接口失败
            # 解决方案：检查是否已经包含hk前缀，避免重复添加
            # 修改时间：2026-06-03
            # 修改人：[xl]小龙
            if c.startswith('hk'):
                return c
            else:
                return 'hk' + c.zfill(5)
        elif market in ['a_etf', 'a_stock']:
            # 修改原因：修复深圳股票被错误补sh前缀的bug
            # 修改时间：2026-06-17
            # 修改人：[xl]小龙
            if not c.startswith('sh') and not c.startswith('sz'):
                c = self._infer_a_share_prefix(c.zfill(6))
            return c
        elif market == 'us':
            return 'us' + c.upper() + '.OQ'
        return code

    def _infer_a_share_prefix(self, code6: str) -> str:
        """根据6位A股代码推断深沪前缀
        沪市(sh): 6xxxxx(主板)、5xxxxx(基金/ETF)、9xxxxx(B股)
        深市(sz): 0xxxxx(主板/中小板)、3xxxxx(创业板)、2xxxxx(B股)、1xxxxx(深市ETF/分级基金)
        """
        if not code6 or len(code6) != 6 or not code6.isdigit():
            return 'sh' + code6  # 兜底，按原逻辑
        first = code6[0]
        if first in ('6', '5', '9'):
            return 'sh' + code6
        if first in ('0', '3', '2', '1'):
            return 'sz' + code6
        return 'sh' + code6

    def fetch_from_tickflow(self, code: str, market: str) -> Optional[List[Dict]]:
        try:
            from tickflow import TickFlow
            tf = TickFlow.free()
            symbol = self.to_tickflow_code(code, market)
            # 使用前复权(adjust='forward')，与AKShare的qfq保持一致
            df = tf.klines.get(symbol, period='1d', count=10000, adjust='forward', as_dataframe=True)
            if df is None or df.empty:
                return None
            data = []
            for _, row in df.iterrows():
                try:
                    data.append({
                        'date': self.normalize_date(row['trade_date']),
                        'open': float(row['open']),
                        'high': float(row['high']),
                        'low': float(row['low']),
                        'close': float(row['close']),
                        'volume': float(row['volume']) if row['volume'] else 0
                    })
                except:
                    continue
            data.sort(key=lambda x: x['date'])
            return data if data else None
        except Exception as e:
            print(f"       TickFlow拉取失败: {e}")
            return None

    def fetch_vix_from_cboe(self) -> Optional[List[Dict]]:
        """从CBOE官网拉取VIX恐慌指数历史数据
        VIX是CBOE（芝加哥期权交易所）的波动率指数
        数据源：https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv
        覆盖范围：1990年1月至今，每日更新，适合全量拉取
        增量拉取时由fetch_from_akshare_incremental的_vix路由调用，在Python层面过滤日期
        """
        try:
            import csv, io, urllib.request
            url = 'https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv'
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'text/csv',
                'Referer': 'https://www.cboe.com/'
            })
            try:
                resp = urllib.request.urlopen(req, timeout=30)
            except (TimeoutError, socket.timeout, urllib.error.URLError) as e:
                print(f"       CBOE VIX拉取超时: {e}")
                return None
            text = resp.read().decode('utf-8')
            reader = csv.reader(io.StringIO(text))
            rows = list(reader)
            if len(rows) < 2:
                return None
            data = []
            for row in rows[1:]:
                try:
                    if len(row) < 5:
                        continue
                    parts = row[0].strip().split('/')
                    if len(parts) != 3:
                        continue
                    data.append({
                        'date': f"{parts[2]}{parts[0]}{parts[1]}",
                        'open': float(row[1]),
                        'high': float(row[2]),
                        'low': float(row[3]),
                        'close': float(row[4]),
                        'volume': 0,
                    })
                except:
                    continue
            data.sort(key=lambda x: x['date'])
            print(f"       CBOE VIX: {len(data)}条数据 ({data[0]['date']} ~ {data[-1]['date']})")
            return data if data else None
        except Exception as e:
            print(f"       CBOE VIX拉取失败: {e}")
            return None

    def fetch_from_akshare(self, code: str, market: str) -> Optional[List[Dict]]:
        try:
            import akshare as ak
            symbol = self.to_akshare_code(code, market)
            df = None
            error_msg = None

            if market == 'hk':
                df = ak.stock_hk_daily(symbol=symbol, adjust='qfq')
            elif market == 'a_etf':
                # 先试stock_zh_a_hist_tx，不行就腾讯财经
                try:
                    df = ak.stock_zh_a_hist_tx(symbol=symbol, start_date='20000101', end_date='20261231')
                except Exception as e:
                    if 'Length mismatch' in str(e):
                        # 某些ETF（159352等）stock_zh_a_hist_tx不支持，改用腾讯财经
                        return self.fetch_from_tencent_etf_fallback(code)
                    raise
            elif market == 'a_stock':
                # 注意：stock_zh_a_daily 需要纯代码（如 002371），不需要 sh/sz 前缀
                # 但 to_akshare_code 返回 sz002371，因此这里要 strip 前缀
                pure_code = symbol[2:] if symbol.startswith('sh') or symbol.startswith('sz') else symbol
                try:
                    df = ak.stock_zh_a_daily(symbol=pure_code, adjust='qfq')
                except (KeyError, ValueError) as e:
                    # 部分标的（如 002371/002475/002028）akshare 接口 KeyError:'date'，降级到腾讯
                    return self.fetch_from_tencent(code, market)
                except TimeoutError:
                    # ISSUE-048 timeout后降级腾讯重试
                    print(f'       AKShare timeout，降级腾讯重试...')
                    return self.fetch_from_tencent(code, market)
            elif market == 'us':
                df = ak.stock_us_daily(symbol=symbol, adjust='qfq')
            elif market == 'a_index':
                # A股指数：使用stock_zh_index_daily接口
                df = ak.stock_zh_index_daily(symbol=symbol)
            elif market == 'us_index':
                # 美股指数：使用index_us_stock_sina接口
                # 修改原因：添加美股指数数据拉取支持
                # 问题现象：美股指数无法拉取数据
                # 解决方案：使用AKShare的index_us_stock_sina接口
                # 修改时间：2026-06-03
                # 修改人：[xl]小龙
                df = ak.index_us_stock_sina(symbol=symbol)
            elif market == 'vix':
                return self.fetch_vix_from_cboe()

            if df is None or df.empty:
                return None

            data = []
            for _, row in df.iterrows():
                try:
                    d = row['date'] if 'date' in row else row.get('trade_date', '')
                    data.append({
                        'date': self.normalize_date(d),
                        'open': float(row['open']),
                        'high': float(row['high']),
                        'low': float(row['low']),
                        'close': float(row['close']),
                        'volume': float(row['volume']) if row['volume'] else 0
                    })
                except:
                    continue
            data.sort(key=lambda x: x['date'])
            return data if data else None
        except Exception as e:
            print(f"       AKShare拉取失败: {e}")
            return None

    def fetch_from_tencent_etf_fallback(self, code: str) -> Optional[List[Dict]]:
        """腾讯财经ETF备选（用于某些AKShare不支持的ETF）"""
        try:
            import urllib.request
            symbol = self.to_tencent_code(code, 'a_etf')
            all_data = []
            for year in range(2000, 2027):
                url = (f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
                       f'?param={symbol},day,{year}-01-01,{year}-12-31,500,qfq')
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                raw = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
                d = json.loads(raw)
                if d.get('code') != 0:
                    continue
                data_section = d.get('data', {})
                if isinstance(data_section, list):
                    continue
                raw_data = data_section.get(symbol, {}).get('qfqday', [])
                if not raw_data:
                    raw_data = data_section.get(symbol, {}).get('day', [])
                for item in raw_data:
                    try:
                        all_data.append({
                            'date': self.normalize_date(item[0]),
                            'open': float(item[1]) if item[1] else 0,
                            'high': float(item[3]) if item[3] else 0,
                            'low': float(item[4]) if item[4] else 0,
                            'close': float(item[2]) if item[2] else 0,
                            'volume': float(item[5]) if item[5] else 0
                        })
                    except:
                        continue
            all_data.sort(key=lambda x: x['date'])
            return all_data if all_data else None
        except Exception as e:
            print(f"       腾讯财经ETF备选拉取失败: {e}")
            return None

    def fetch_from_akshare_incremental(self, code: str, market: str) -> Optional[List[Dict]]:
        """"AKShare增量拉取：拉全量+内存过滤最近35天（覆盖30个工作日）"""
        try:
            import akshare as ak
            from datetime import datetime, timedelta
            symbol = self.to_akshare_code(code, market)
            end = datetime.now()
            cutoff = (end - timedelta(days=35)).strftime('%Y%m%d')

            df = None
            if market == 'hk':
                df = ak.stock_hk_daily(symbol=symbol, adjust='qfq')
            elif market == 'a_etf':
                try:
                    df = ak.stock_zh_a_hist_tx(symbol=symbol)  # 无日期过滤，全量拉
                except Exception as e:
                    if 'Length mismatch' in str(e):
                        # 某些ETF（159352等）stock_zh_a_hist_tx不支持，改用腾讯财经
                        return self.fetch_from_tencent_incremental_etf_fallback(code)
                    raise
            elif market == 'a_stock':
                # 注意：stock_zh_a_daily 需要纯代码（如 002371），不需要 sh/sz 前缀
                # 但 to_akshare_code 返回 sz002371，因此这里要 strip 前缀
                pure_code = symbol[2:] if symbol.startswith('sh') or symbol.startswith('sz') else symbol
                try:
                    df = ak.stock_zh_a_daily(symbol=pure_code, adjust='qfq')
                except (KeyError, ValueError) as e:
                    # 部分标的（如 002371/002475/002028）akshare 接口 KeyError:'date'，降级到腾讯
                    return self.fetch_from_tencent(code, market)
                except TimeoutError:
                    # ISSUE-048 timeout后降级腾讯重试
                    print(f'       AKShare增量timeout，降级腾讯重试...')
                    return self.fetch_from_tencent(code, market)
            elif market == 'us':
                df = ak.stock_us_daily(symbol=symbol, adjust='qfq')
            elif market == 'a_index':
                # A股指数：使用stock_zh_index_daily接口
                df = ak.stock_zh_index_daily(symbol=symbol)
            elif market == 'us_index':
                # 美股指数：使用index_us_stock_sina接口
                df = ak.index_us_stock_sina(symbol=symbol)
            elif market == 'vix':
                return self.fetch_vix_from_cboe()
            if df is None or df.empty:
                return None

            date_col = 'date' if 'date' in df.columns else 'trade_date'
            cutoff_str = str(cutoff)
            data = []
            for _, row in df.iterrows():
                try:
                    d = self.normalize_date(row[date_col])
                    if d < cutoff_str:  # 跳过35天前的数据
                        continue
                    data.append({
                        'date': d,
                        'open': float(row['open']),
                        'high': float(row['high']),
                        'low': float(row['low']),
                        'close': float(row['close']),
                        'volume': float(row['volume']) if row['volume'] else 0
                    })
                except:
                    continue
            data.sort(key=lambda x: x['date'])
            return data if data else None
        except Exception as e:
            print(f"       AKShare增量拉取失败: {e}")
            return None

    def fetch_from_tencent(self, code: str, market: str) -> Optional[List[Dict]]:
        try:
            import urllib.request
            symbol = self.to_tencent_code(code, market)
            all_data = []
            for year in range(2000, 2027):
                url = (f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
                       f'?param={symbol},day,{year}-01-01,{year}-12-31,500,qfq')
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                raw = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
                d = json.loads(raw)
                if d.get('code') != 0:
                    continue
                data_section = d.get('data', {})
                if isinstance(data_section, list):
                    continue
                field = 'qfqday' if market in ['a_etf', 'a_stock'] else 'day'
                raw_data = data_section.get(symbol, {}).get('qfqday', [])
                if not raw_data:
                    raw_data = data_section.get(symbol, {}).get('day', [])
                for item in raw_data:
                    try:
                        all_data.append({
                            'date': self.normalize_date(item[0]),
                            'open': float(item[1]) if item[1] else 0,
                            'high': float(item[3]) if item[3] else 0,
                            'low': float(item[4]) if item[4] else 0,
                            'close': float(item[2]) if item[2] else 0,
                            'volume': float(item[5]) if item[5] else 0
                        })
                    except:
                        continue
            all_data.sort(key=lambda x: x['date'])
            return all_data if all_data else None
        except Exception as e:
            print(f"       腾讯财经拉取失败: {e}")
            return None

    def fetch_from_tencent_incremental_etf_fallback(self, code: str) -> Optional[List[Dict]]:
        """腾讯财经ETF增量备选（用于某些AKShare不支持的ETF如159352）"""
        try:
            import urllib.request
            from datetime import datetime, timedelta
            symbol = self.to_tencent_code(code, 'a_etf')
            end = datetime.now()
            start = end - timedelta(days=35)
            start_str = start.strftime('%Y-%m-%d')
            end_str = end.strftime('%Y-%m-%d')
            url = (f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
                   f'?param={symbol},day,{start_str},{end_str},500,qfq')
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            raw = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
            d = json.loads(raw)
            if d.get('code') != 0:
                return None
            data_section = d.get('data', {})
            if isinstance(data_section, list):
                return None
            raw_data = data_section.get(symbol, {}).get('qfqday', [])
            all_data = []
            for item in raw_data:
                try:
                    all_data.append({
                        'date': self.normalize_date(item[0]),
                        'open': float(item[1]) if item[1] else 0,
                        'high': float(item[3]) if item[3] else 0,
                        'low': float(item[4]) if item[4] else 0,
                        'close': float(item[2]) if item[2] else 0,
                        'volume': float(item[5]) if item[5] else 0
                    })
                except:
                    continue
            all_data.sort(key=lambda x: x['date'])
            return all_data if all_data else None
        except Exception as e:
            print(f"       腾讯财经ETF增量备选失败: {e}")
            return None

    def fetch_from_tencent_incremental(self, code: str, market: str) -> Optional[List[Dict]]:
        """腾讯财经增量拉取：最近35天（一次请求搞定，不用按年分批）"""
        try:
            import urllib.request
            symbol = self.to_tencent_code(code, market)
            end = datetime.now()
            start = end - timedelta(days=35)
            start_str = start.strftime('%Y-%m-%d')
            end_str = end.strftime('%Y-%m-%d')
            url = (f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
                   f'?param={symbol},day,{start_str},{end_str},500,qfq')
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            try:
                raw = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
            except (TimeoutError, socket.timeout, urllib.error.URLError) as e:
                print(f"       腾讯财经ETF增量备选超时: {e}")
                return None
            d = json.loads(raw)
            if d.get('code') != 0:
                return None
            data_section = d.get('data', {})
            if isinstance(data_section, list):
                return None
            field = 'qfqday' if market in ['a_etf', 'a_stock'] else 'day'
            raw_data = data_section.get(symbol, {}).get(field, [])
            if not raw_data and market in ['a_etf', 'a_stock']:
                raw_data = data_section.get(symbol, {}).get('day', [])
            all_data = []
            for item in raw_data:
                try:
                    all_data.append({
                        'date': self.normalize_date(item[0]),
                        'open': float(item[1]) if item[1] else 0,
                        'high': float(item[3]) if item[3] else 0,
                        'low': float(item[4]) if item[4] else 0,
                        'close': float(item[2]) if item[2] else 0,
                        'volume': float(item[5]) if item[5] else 0
                    })
                except:
                    continue
            all_data.sort(key=lambda x: x['date'])
            return all_data if all_data else None
        except Exception as e:
            print(f"       腾讯财经增量拉取失败: {e}")
            return None
    
    def fetch_realtime_from_akshare(self, code: str, market: str) -> Optional[Dict]:
        """
        使用AKShare实时行情接口拉取当日数据
        
        背景：历史K线接口在收盘后才能拉取当日数据，盘中无法获取
        解决：使用实时行情接口获取盘中当日数据
        
        接口：
        - A股：stock_zh_a_spot_em（东方财富-沪深京A股实时行情）
        - 港股：stock_hk_spot_em（待研究）
        - 美股：stock_us_spot_em（待研究）
        
        返回：当日单条数据（包含开高低收、成交量等）
        """
        try:
            import akshare as ak
            from datetime import datetime
            
            today = datetime.now().strftime('%Y%m%d')
            
            # A股实时行情（包括ETF）
            if market in ['a_stock', 'a_etf']:
                try:
                    # 拉取所有A股实时行情
                    df = ak.stock_zh_a_spot_em()
                    
                    # 查找目标股票
                    # code格式：600690 或 159352
                    target = df[df['代码'] == code]
                    
                    if target.empty:
                        print(f"       实时接口未找到股票: {code}")
                        return None
                    
                    row = target.iloc[0]
                    
                    # 提取实时数据
                    data = {
                        'date': today,
                        'open': float(row['今开']) if row['今开'] else 0,
                        'high': float(row['最高']) if row['最高'] else 0,
                        'low': float(row['最低']) if row['最低'] else 0,
                        'close': float(row['最新价']) if row['最新价'] else 0,
                        'volume': float(row['成交量']) if row['成交量'] else 0
                    }
                    
                    print(f"       ✅ 实时接口成功: {code} 最新价={data['close']}")
                    return data
                    
                except Exception as e:
                    print(f"       A股实时接口失败: {e}")
                    return None
            
            # 港股实时行情（待实现）
            elif market == 'hk':
                # TODO: 研究港股实时接口
                print(f"       港股实时接口待研究")
                return None
            
            # 美股实时行情（待实现）
            elif market == 'us':
                # TODO: 研究美股实时接口
                print(f"       美股实时接口待研究")
                return None
            
            return None
            
        except Exception as e:
            print(f"       实时接口失败: {e}")
            return None

    def check_data_quality(self, data: List[Dict], code: str) -> bool:
        if not data or len(data) < 5:
            return False
        for item in data[:3]:
            if item.get('high', 0) < item.get('low', 0):
                return False
            if item.get('close', 0) <= 0:
                return False
        return True

    def cross_source_validate(self, data1: List[Dict], data2: List[Dict],
                              source1: str, source2: str) -> Tuple[bool, List[Dict], str]:
        """
        交叉验证：对比两个数据源的同日期close价格
        - 一致率>=95% → 通过，使用主数据源
        - 一致率<95% → 告警但不阻断，返回主数据源
        - 无共同日期 → 跳过验证，直接使用主数据源

        Returns: (is_acceptable, preferred_data, log)
        """
        if not data1:
            return False, data2, f"{source2}无可用数据"
        if not data2:
            return True, data1, f"{source1}无可用数据进行对比"

        map1 = {item['date']: item for item in data1}
        map2 = {item['date']: item for item in data2}
        common_dates = set(map1.keys()) & set(map2.keys())

        ten_years_ago = str(2016 * 10000)
        common_dates_10y = sorted(d for d in common_dates if d >= ten_years_ago)

        if not common_dates_10y:
            return True, data1, f"{source1}和{source2}近10年无共同日期，跳过交叉验证"

        inconsistent = []
        checked = 0
        for date in common_dates_10y:
            c1 = round(map1[date]['close'], 2)
            c2 = round(map2[date]['close'], 2)
            if c1 != c2:
                inconsistent.append(date)
            else:
                checked += 1

        total = checked + len(inconsistent)
        rate = checked / total * 100 if total > 0 else 100

        if inconsistent:
            example = inconsistent[0]
            alert = (f"⚠️ 交叉验证告警: {source1} vs {source2} "
                    f"在{len(inconsistent)}/{total}个日期存在差异，一致率{rate:.1f}% "
                    f"(示例: {example} {source1}={map1[example]['close']} "
                    f"{source2}={map2[example]['close']})")
            print(f"       {alert}")
            self.stats['cross_alert'] += 1
            return (True, data1, f"一致率{rate:.1f}%可接受") if rate >= 95 \
                   else (False, data1, f"一致率{rate:.1f}%过低({len(inconsistent)}个不一致)")

        return True, data1, f"✅ 交叉验证通过: {checked}个日期全部一致"

    def fetch_with_cross_validation(self, code: str, market: str) -> Tuple[Optional[List[Dict]], str, str]:
        """全量拉取：主→备→第三逐级尝试，前两个做交叉验证"""
        config = MARKET_DATA_SOURCES.get(market)
        if not config:
            return None, 'unknown', '未找到市场配置'

        sources = config['sources']
        results = {}

        for src in sources:
            name = src['name']
            print(f"     [{name}] 尝试拉取...")
            data = None
            if name == 'tickflow':
                data = self.fetch_from_tickflow(code, market)
            elif name == 'akshare':
                data = self.fetch_from_akshare(code, market)
            elif name == 'tencent':
                data = self.fetch_from_tencent(code, market)
            elif name == 'cboe':
                data = self.fetch_vix_from_cboe()

            if data and self.check_data_quality(data, code):
                results[name] = data
                print(f"       ✅ {name}: {len(data)}条")
            else:
                print(f"       ❌ {name}: 拉取失败或数据质量不合格")

        available = list(results.keys())
        if len(available) >= 2:
            s1, s2 = available[0], available[1]
            is_ok, preferred, log = self.cross_source_validate(results[s1], results[s2], s1, s2)
            print(f"       {log}")
            self.stats['cross_check'] += 1
            return preferred, s1, log
        elif len(available) == 1:
            return results[available[0]], available[0], f"仅{available[0]}可用，跳过交叉验证"

        return None, 'failed', '所有数据源都失败'

    def fetch_incremental_single(self, code: str, market: str) -> Tuple[Optional[List[Dict]], str, str]:
        """
        增量拉取：先尝试实时接口拉取当日数据，再用历史接口拉取最近30天
        
        背景：历史K线接口在收盘后才能拉取当日数据，盘中无法获取
        解决：盘中使用实时接口拉取当日数据，确保午报能用上午的数据
        
        策略：
        1. A股：尝试实时接口拉取当日数据（stock_zh_a_spot_em），再用历史接口拉取最近30天
        2. 港股和美股：直接使用腾讯财经增量接口（支持盘中实时数据）
        3. 合并两者：实时数据覆盖当日的数据，历史数据补充其他日期
        
        修改原因：港股和美股需要实时行情接口支持
        问题现象：港股和美股在增量拉取时无法获取当日实时数据
        解决方案：港股和美股使用腾讯财经增量接口（支持盘中实时数据）
        修改时间：2026-06-03
        修改人：[xl]小龙
        """
        from datetime import datetime
        
        # 1. A股：尝试实时接口拉取当日数据
        realtime_data = None
        realtime_source = None
        
        if market in ['a_stock', 'a_etf']:
            print(f"     [实时接口] 尝试拉取当日数据...")
            realtime_data = self.fetch_realtime_from_akshare(code, market)
            if realtime_data:
                realtime_source = 'akshare_realtime'
                print(f"       ✅ 实时接口成功: 当日数据")
            else:
                print(f"       ⚠️ 实时接口失败，将使用历史接口")
        
        # 2. 港股和美股：优先使用腾讯财经增量接口（支持盘中实时数据）
        if market in ['hk', 'us']:
            print(f"     [腾讯财经增量] 拉取最近35天（包含当日实时数据）...")
            data = self.fetch_from_tencent_incremental(code, market)
            if data and self.check_data_quality(data, code):
                print(f"       ✅ 腾讯财经增量: {len(data)}条")
                return data, 'tencent_incremental', "腾讯财经增量拉取完成（包含当日实时数据）"
            else:
                print(f"       ⚠️ 腾讯财经增量失败，尝试其他数据源...")
        
        # 3. A股：尝试历史接口拉取最近30天数据
        config = MARKET_DATA_SOURCES.get(market)
        if not config:
            # 如果没有历史数据，但有实时数据，返回实时数据
            if realtime_data:
                return [realtime_data], realtime_source, "仅实时数据可用"
            return None, 'unknown', '未找到市场配置'
        
        sources = config['sources']
        historical_data = None
        historical_source = None
        
        for src in sources:
            name = src['name']
            print(f"     [{name}] 拉取最近30天...")
            data = None
            try:
                if name == 'tickflow':
                    data = self.fetch_from_tickflow(code, market)
                elif name == 'akshare':
                    data = self.fetch_from_akshare_incremental(code, market)
                elif name == 'tencent':
                    data = self.fetch_from_tencent_incremental(code, market)
                elif name == 'cboe':
                    data = self.fetch_vix_from_cboe()
                if data and self.check_data_quality(data, code):
                    print(f"       ✅ {name}: {len(data)}条")
                    historical_data = data
                    historical_source = name
                    break
                else:
                    print(f"       ❌ {name}: 拉取失败或数据质量不合格")
            except Exception as e:
                print(f"       ❌ {name}异常: {e}")
                continue
        
        # 4. 合并实时数据和历史数据（仅A股）
        if realtime_data and historical_data:
            # 实时数据覆盖当日的历史数据
            today = realtime_data['date']
            merged_data = [item for item in historical_data if item['date'] != today]
            merged_data.append(realtime_data)
            merged_data.sort(key=lambda x: x['date'])
            print(f"       📊 合并完成: 实时+历史共{len(merged_data)}条")
            return merged_data, historical_source, "实时+历史数据合并成功"
        
        elif realtime_data:
            # 只有实时数据
            return [realtime_data], realtime_source, "仅实时数据可用"
        
        elif historical_data:
            # 只有历史数据
            return historical_data, historical_source, "增量拉取完成（无实时数据）"
        
        else:
            # 都失败
            return None, 'failed', '所有数据源都失败'

    def _check_data_valid(self, item: Dict) -> bool:
        """检查单条数据是否有效（明显错误值检查）"""
        try:
            open_p = float(item.get('open', 0))
            high = float(item.get('high', 0))
            low = float(item.get('low', 0))
            close = float(item.get('close', 0))
            
            # 1. 价格不能为0或负数
            if open_p <= 0 or close <= 0:
                return False
            
            # 2. 价格不能是NaN或无穷
            import math
            for v in [open_p, high, low, close]:
                if math.isnan(v) or math.isinf(v):
                    return False
            
            # 3. OHLC逻辑：high >= max(open,close), low <= min(open,close)
            if high < max(open_p, close) or low > min(open_p, close):
                return False
            
            return True
        except:
            return False

    def save_to_database(self, data: List[Dict], symbol: str, source: str, ktype: str = 'K_DAY') -> Tuple[bool, int, int]:
        """
        返回: (是否成功, 插入数量, 无效数据数量)
        """
        if not data or not self.connect_db():
            return False, 0, 0
        try:
            inserted = 0
            skipped = 0
            # 使用 INSERT OR IGNORE - 已有数据不会被覆盖（核心安全保障）
            for item in data:
                # 入库前检查数据有效性（防止明显错误值）
                if not self._check_data_valid(item):
                    skipped += 1
                    continue
                
                self.cursor.execute(
                    "INSERT OR IGNORE INTO market_klines (symbol,date,open,high,low,close,volume,source,ktype,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'))",
                    (symbol, item['date'], item['open'], item['high'], item['low'], item['close'], item['volume'], source, ktype)
                )
                if self.cursor.rowcount > 0:
                    inserted += 1
            self.conn.commit()
            print(f"       💾 存入数据库: 新增{inserted}条")
            return True, inserted, skipped
        except Exception as e:
            print(f"       ❌ 存入数据库失败: {e}")
            return False, 0, 0
        finally:
            self.close_db()

    def load_symbols(self) -> Dict:
        # symbols.json在skills/xy-inv-market-data/config/shared/目录下
        # BASE_DIR=skills/xy-inv-market-data, 正确路径直接用config/shared
        path = BASE_DIR / "config" / "shared" / "symbols.json"
        if not path.exists():
            # 备选路径：data/shared
            path_alt = BASE_DIR / "data" / "shared" / "symbols.json"
            if path_alt.exists():
                path = path_alt
            else:
                print(f"❌ symbols.json不存在: {path} (备选: {path_alt})")
                return {}
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def identify_market(self, info) -> str:
        """根据symbols.json的info字段或code格式识别市场"""
        if isinstance(info, dict):
            t = info.get('type', '')
            code = info.get('code', '').lower()

            # 港股判断（symbols.json里港股type是tencent/hk_stock/index）
            if t in ('hk', 'hk_stock'):
                return 'hk'
            if t == 'tencent' and code.startswith('hk'):
                return 'hk'
            
            # 指数判断（A股指数、港股指数、美股指数）
            if t == 'index':
                if code.startswith('sh') or code.startswith('sz'):
                    return 'a_index'  # A股指数
                if code.startswith('hk'):
                    return 'hk'  # 港股指数
                if code.startswith('.'):
                    return 'us_index'  # 美股指数
            
            if t == 'vix':
                return 'vix'

            if t == 'etf':
                return 'a_etf'
            if t == 'stock':
                return 'a_stock'
            if t == 'us':
                return 'us'

        code = str(info.get('code', info) if isinstance(info, dict) else info).lower()
        if code.startswith('hk'):
            return 'hk'
        if code in ('hkHSI', 'hkHSCEI', 'hkHSTECH'):
            return 'hk'
        return 'unknown'

    # 修改原因：删除重复的_print_summary()方法，保留第939行的正确版本
    # 问题现象：第892-938行有嵌套错误的旧_print_summary()方法，导致代码结构混乱
    # 解决方案：删除旧代码，保留正确的_print_summary()方法（第939行开始）
    # 修改时间：2026-06-01
    # 修改人：[xl]小龙

    def _print_summary(self):
        """打印拉取汇总报告"""
        print("\n" + "=" * 70)
        print("📊 拉取完成汇总")
        print("=" * 70)
        print(f"✅ 成功: {self.stats['success']} 个")
        print(f"❌ 失败: {self.stats['failed']} 个")
        print(f"⚠️ 跳过: {self.stats['skipped']} 个")
        print(f"📋 总计: {self.stats['total']} 个")
        print(f"🔍 交叉验证: {self.stats['cross_check']} 次")
        print(f"⚠️ 交叉验证告警: {self.stats['cross_alert']} 次")
        
        if self.stats['details']:
            success_list = [d for d in self.stats['details'] if d['status'] == 'success']
            if success_list:
                print(f"\n✅ 成功写入 ({len(success_list)}个):")
                for d in success_list:
                    print(f"   {d['name']}: {d['inserted']}条")
            
            warning_list = [d for d in self.stats['details'] if d['status'] == 'warning']
            if warning_list:
                print(f"\n⚠️ 有告警 ({len(warning_list)}个):")
                for d in warning_list:
                    print(f"   {d['name']}: 写入{d['inserted']}条, 拦截{d['invalid']}条异常数据")
            
            failed_list = [d for d in self.stats['details'] if d['status'] == 'failed']
            if failed_list:
                print(f"\n❌ 失败 ({len(failed_list)}个):")
                for d in failed_list:
                    print(f"   {d['name']}: 写入失败")
            
            skipped_list = [d for d in self.stats['details'] if d['status'] == 'skipped']
            if skipped_list:
                print(f"\n⚠️ 跳过 ({len(skipped_list)}个):")
                for d in skipped_list:
                    print(f"   {d['name']}: {d.get('reason', '无数据')}")
        
        if self.stats['invalid_data'] > 0:
            print(f"\n⚠️⚠️⚠️ 数据质量告警 ⚠️⚠️⚠️")
            print(f"   共拦截 {self.stats['invalid_data']} 条无效数据（价格0/NaN/逻辑错误）")
            print(f"   这些数据未写入数据库，请检查数据源质量")

    def _fetch_single_symbol(self, stock_name: str, info: dict, mode: str) -> dict:
        """
        【ISSUE-048 并行化改造】
        单独拉取单个标的的数据（不含数据库写入，供并行调用）
        返回: dict {
            'stock_name': str,
            'display_name': str,
            'api_code': str,
            'market': str,
            'market_name': str,
            'data': list or None,
            'primary_source': str,
            'log': str,
            'error': str or None
        }
        """
        display_name = info.get('name', stock_name) if isinstance(info, dict) else stock_name
        api_code = info.get('code', stock_name) if isinstance(info, dict) else stock_name
        market = self.identify_market(info)
        market_name = MARKET_DATA_SOURCES.get(market, {}).get('name', market)
        
        try:
            if mode == 'incremental':
                data, primary_source, log = self.fetch_incremental_single(api_code, market)
            else:
                data, primary_source, log = self.fetch_with_cross_validation(api_code, market)
            return {
                'stock_name': stock_name,
                'display_name': display_name,
                'api_code': api_code,
                'market': market,
                'market_name': market_name,
                'data': data,
                'primary_source': primary_source,
                'log': log,
                'error': None
            }
        except Exception as e:
            return {
                'stock_name': stock_name,
                'display_name': display_name,
                'api_code': api_code,
                'market': market,
                'market_name': market_name,
                'data': None,
                'primary_source': '',
                'log': f'并行拉取异常: {e}',
                'error': str(e)
            }

    def _process_symbols(self, mode: str):
        """
        统一处理逻辑【ISSUE-048并行化改造】
        - 第一阶段：ThreadPoolExecutor并发拉取所有标的（10并发）
        - 第二阶段：串行写入数据库（SQLite单写安全）
        - 动态间隔：成功0.3s/0.5s，失败0.5s/1.0s（已在各标的拉取后执行）
        修改原因：86个标的串行处理约90s+固定1s间隔=约3分钟，优化后目标1-2分钟
        修改时间：2026-06-21
        修改人：[xl]小龙
        """
        symbols = self.load_symbols()
        if not symbols:
            print("❌ symbols.json为空或不存在")
            return

        # 过滤元数据key
        meta_keys = {'_comment', '_owner', '_why_important', '_source'}
        filtered = {k: v for k, v in symbols.items() if k not in meta_keys and isinstance(v, dict)}
        total_symbols = len(filtered)
        print(f"✅ 加载成功: {total_symbols} 个标的（模式: {mode}）\n")

        # ============================================================
        # 第一阶段：并发拉取（10并发）
        # ============================================================
        print(f"🚀 开始并发拉取（10并发）...")
        fetch_start = time.time()
        fetch_results = []
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            # 提交所有任务
            future_to_stock = {
                executor.submit(self._fetch_single_symbol, stock_name, info, mode): stock_name
                for stock_name, info in filtered.items()
            }
            
            # 按完成顺序收集结果
            completed = 0
            for future in as_completed(future_to_stock):
                completed += 1
                stock_name = future_to_stock[future]
                try:
                    result = future.result()
                    fetch_results.append(result)
                    print(f"\n[{completed}/{total_symbols}] {result['display_name']} ({result['stock_name']}) - {result['market_name']}")
                    if result['error']:
                        print(f"  ⚠️ 拉取异常: {result['error']}")
                    elif result['data']:
                        print(f"  ✅ 成功 ({result['primary_source']})")
                    else:
                        print(f"  ⚠️ 跳过: {result['log']}")
                except Exception as e:
                    print(f"\n[{completed}/{total_symbols}] {stock_name} - 并行执行异常: {e}")
                    fetch_results.append({
                        'stock_name': stock_name,
                        'display_name': stock_name,
                        'api_code': stock_name,
                        'market': '',
                        'market_name': '',
                        'data': None,
                        'primary_source': '',
                        'log': f'并行执行异常: {e}',
                        'error': str(e)
                    })
        
        fetch_elapsed = time.time() - fetch_start
        print(f"\n✅ 并发拉取完成！耗时: {fetch_elapsed:.1f}s，平均 {fetch_elapsed/total_symbols:.2f}s/标的\n")

        # ============================================================
        # 第二阶段：串行写入数据库（保持事务安全）
        # ============================================================
        print(f"💾 开始写入数据库...")
        write_start = time.time()
        
        for i, result in enumerate(fetch_results, 1):
            self.stats['total'] += 1
            
            if result['data']:
                success, inserted, invalid = self.save_to_database(
                    result['data'], result['stock_name'], result['primary_source']
                )
                if success:
                    self.stats['success'] += 1
                    print(f"  ✅ 写入成功")
                    self.stats['details'].append({
                        'name': result['display_name'],
                        'code': result['api_code'],
                        'inserted': inserted,
                        'invalid': invalid,
                        'status': 'warning' if invalid > 0 else 'success'
                    })
                    if invalid > 0:
                        self.stats['invalid_data'] += invalid
                else:
                    self.stats['failed'] += 1
                    print(f"  ❌ 写入失败")
                    self.stats['details'].append({
                        'name': result['display_name'],
                        'code': result['api_code'],
                        'inserted': 0,
                        'invalid': 0,
                        'status': 'failed'
                    })
            else:
                self.stats['skipped'] += 1
                print(f"  ⚠️ 跳过")
                self.stats['details'].append({
                    'name': result['display_name'],
                    'code': result['api_code'],
                    'inserted': 0,
                    'invalid': 0,
                    'status': 'skipped',
                    'reason': result['log']
                })
            
            # 动态间隔
            if i < len(fetch_results):
                last_result = self.stats['details'][-1] if self.stats['details'] else None
                if last_result and last_result['status'] == 'success':
                    time.sleep(0.3 if mode == 'incremental' else 0.5)
                else:
                    time.sleep(0.5 if mode == 'incremental' else 1.0)
        
        write_elapsed = time.time() - write_start
        print(f"\n✅ 数据库写入完成！耗时: {write_elapsed:.1f}s")
        print(f"📊 总耗时: {fetch_elapsed + write_elapsed:.1f}s (拉取{fetch_elapsed:.1f}s + 写入{write_elapsed:.1f}s)")
        
        self._print_summary()

    def backup_database(self) -> bool:
        """备份数据库（全量拉取前调用）"""
        import shutil
        from datetime import datetime
        
        backup_dir = BASE_DIR / "data" / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = backup_dir / f"investment_brain_{timestamp}.db"
        
        try:
            shutil.copy2(self.db_path, backup_file)
            print(f"✅ 数据库已备份: {backup_file.name}")
            
            # 清理旧备份，只保留最近4份
            backups = sorted(backup_dir.glob('investment_brain_*.db'))
            if len(backups) > 4:
                for old in backups[:-4]:
                    old.unlink()
                    print(f"   清理旧备份: {old.name}")
            
            return True
        except Exception as e:
            print(f"❌ 备份失败: {e}")
            return False

    def validate_after_full_fetch(self) -> Tuple[bool, str]:
        """全量拉取后验证数据质量"""
        if not self.connect_db():
            return False, "无法连接数据库"
        
        try:
            # 1. 检查总行数
            self.cursor.execute("SELECT COUNT(*) FROM market_klines")
            total = self.cursor.fetchone()[0]
            if total < 100000:  # 正常应该有10万+条
                return False, f"数据总量异常: {total} < 100000"
            
            # 2. 检查标的数量
            self.cursor.execute("SELECT COUNT(DISTINCT symbol) FROM market_klines")
            symbols = self.cursor.fetchone()[0]
            if symbols < 50:  # 正常应该有50+个标的
                return False, f"标的数量异常: {symbols} < 50"
            
            # 3. 检查OHLC逻辑（high >= max(open,close), low <= min(open,close)）
            self.cursor.execute("""
                SELECT COUNT(*) FROM market_klines 
                WHERE high < open OR high < close OR low > open OR low > close
            """)
            invalid = self.cursor.fetchone()[0]
            if invalid > 100:
                return False, f"OHLC数据异常: {invalid}条记录逻辑错误"
            
            return True, f"✅ 验证通过: {total}行数据, {symbols}个标的"
        except Exception as e:
            return False, f"验证异常: {e}"
        finally:
            self.close_db()

    def run_full(self):
        """全量拉取：2000年至今，带交叉验证，适合建库"""
        self._process_symbols('full')

    def run_incremental(self):
        """增量拉取：最近30天，快速无交叉验证，适合盘中多次更新"""
        self._process_symbols('incremental')

    def run(self, mode: str = 'full'):
        """统一入口"""
        print("\n" + "=" * 70)
        print("🚀 统一行情数据拉取脚本")
        print("=" * 70)
        print(f"模式: {'全量拉取（2000年至今）' if mode == 'full' else '增量拉取（最近30天）'}")
        print("特性: 多市场 | 多数据源 | 自动降级 | 交叉验证 | 数据质量校验")
        print("=" * 70 + "\n")

        # 先初始化数据库
        self.init_database()

        if mode == 'incremental':
            self.run_incremental()
        else:
            # 全量模式：备份 → 拉取 → 验证
            print("📦 全量模式：自动备份数据库...")
            if not self.backup_database():
                print("❌ 备份失败，终止拉取")
                return
            
            print("\n🚀 开始全量拉取...")
            self.run_full()
            
            print("\n🔍 验证数据质量...")
            ok, msg = self.validate_after_full_fetch()
            print(msg)
            if not ok:
                print("⚠️ 验证失败！数据库已备份，请检查问题后重试")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='统一行情数据拉取脚本')
    parser.add_argument('--full', action='store_true',
                        help='全量拉取(2000年至今，每周六用)，默认为增量(最近30天，每天用)')
    args = parser.parse_args()

    mode = 'full' if args.full else 'incremental'
    
    # ⚠️ 输出明显的模式提示
    print("\n" + "="*70)
    if mode == 'full':
        print("【全量拉取模式】")
        print("  数据范围: 2000-01-01 至今")
        print("  用途: 建库/周更新")
        print("  注意: 已有数据不会被覆盖（INSERT OR IGNORE）")
    else:
        print("【增量拉取模式】")
        print("  数据范围: 最近30天")
        print("  用途: 盘中多次更新")
        print("  注意: 快速更新，不做交叉验证")
    
    # 显示身份标记和数据库路径
    print("\n【身份标记】")
    platform = get_platform()
    nickname = get_role_nickname(platform)
    print(f"  当前身份: {nickname} ({platform})")
    print(f"  数据库路径: {DATA_PATH}/investment_brain.db")
    print("="*70 + "\n")
    
    # 初始化日志记录器（修改原因：ISSUE-017 openclaw日志缺失问题修复）
    # 修改时间：2026-06-12
    # 修改人：[xl]小龙
    logger = None
    if DailyProgressLogger:
        try:
            logger = DailyProgressLogger(platform)
        except Exception as e:
            print(f"⚠️ 日志记录器初始化失败: {e}")
    
    # 记录开始时间
    start_time = datetime.now()
    
    # 创建拉取器并运行
    fetcher = UnifiedMarketDataFetcher()
    fetcher.run(mode=mode)
    
    # 记录执行日志
    if logger:
        try:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 获取执行结果统计
            success_count = fetcher.success_count if hasattr(fetcher, 'success_count') else 0
            fail_count = fetcher.fail_count if hasattr(fetcher, 'fail_count') else 0
            
            logger.log(
                task_name=f"行情数据{'全量' if mode == 'full' else '增量'}拉取",
                status="ok" if fail_count == 0 else "partial",
                summary={
                    "mode": mode,
                    "duration": f"{duration:.1f}秒",
                    "success": success_count,
                    "failed": fail_count,
                    "total": success_count + fail_count
                },
                details=f"数据库: {DATA_PATH}/investment_brain.db"
            )
        except Exception as e:
            print(f"⚠️ 日志记录失败: {e}")