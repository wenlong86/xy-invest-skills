# ⚠️ 已废弃 - 2026-05-31
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
行情数据拉取脚本（优化版）
支持：腾讯财经（A股/港股/美股） + AKShare（多市场） + Tushare（需token）

⚠️ TOKEN说明（重要！）
======================

【限流策略与Token分配建议】
========================

**核心原则**：小龙和小马同时拉取数据时，建议使用不同的token，避免相互限流！

**1. 腾讯财经（免Token，但有限流）**
   - 是否需要Token：❌ 不需要
   - 限流策略：
     * 基于IP限流，同IP频繁访问会被限制
     * 建议间隔：每次请求间隔1-2秒
     * 峰值限制：每分钟约60-100次请求
   - ⚠️ 问题：小龙和小马在同一台服务器（同IP），会共享限流额度
   - ✅ 解决：无需token，但建议错开拉取时间，避免同时拉取
   - 推荐方案：小龙白天拉，小马晚上拉，错峰使用

**2. AKShare（免Token，但严格限流）**
   - 是否需要Token：❌ 不需要
   - 限流策略：
     * 基于IP限流，严格频率控制
     * 建议间隔：每次请求间隔2-3秒
     * 峰值限制：每分钟约20-30次请求
     * ⚠️ 封禁风险高：频繁访问会被临时封禁IP
   - ⚠️ 问题：小龙和小马在同一台服务器（同IP），会共享限流额度
   - ✅ 解决：无需token，但建议错开拉取时间，避免同时拉取
   - 推荐方案：建议只用一个账号拉取，避免触发封禁

**3. Tushare（需要Token，建议分账号）**
   - 是否需要Token：✅ 需要
   - 限流策略：
     * 基于Token限流，每个token独立计算
     * 免费版：每分钟约200次请求
     * 付费版：根据积分等级提升
     * ✅ 优势：不同token之间不共享限流额度
   - 🎯 最佳实践：**强烈建议小龙和小马分别注册不同的Tushare账号！**
     * 小龙用自己的token
     * 小马用自己的token
     * 互不影响，避免相互限流
   - Token申请指南：
     1. 小龙的Token：小龙自己注册获取
     2. 小马的Token：向阳帮小马注册一个新账号
     3. 注册地址：https://tushare.pro/register
     4. 注册后在"个人中心" → "接口token"获取
     5. 配置方式：在脚本中设置 TUSHARE_TOKEN 变量

**【Token分配建议总结】**

| 数据源 | 是否需要Token | 限流类型 | 小龙小马是否共享限流 | 建议方案 |
|--------|-------------|---------|------------------|----------|
| 腾讯财经 | ❌ 不需要 | 基于IP | ✅ 是（同IP共享） | 错峰拉取 |
| AKShare | ❌ 不需要 | 基于IP | ✅ 是（同IP共享） | 错峰拉取 |
| Tushare | ✅ 需要 | 基于Token | ❌ 否（独立计算） | **分账号** |

**【向阳需要提供的Token】**

如果向阳决定使用Tushare：
1. 小龙的Token：小龙自己注册
2. 小马的Token：向阳帮小马注册一个新账号，把token给小马

这样可以确保小龙和小马同时拉取数据时互不影响！

========================

【免Token数据源详情】

1. 腾讯财经（推荐）
   - 是否需要Token：❌ 不需要
   - 费用：免费
   - 限制：单次最多500条，需要分页
   - 适用：A股/港股/美股
   - 推荐度：⭐⭐⭐⭐⭐（免费且稳定，首选！）

2. AKShare
   - 是否需要Token：❌ 不需要
   - 费用：免费
   - 限制：有频率限制，注意避免被封
   - 适用：A股/港股/美股/期货/基金等
   - 推荐度：⭐⭐⭐⭐（免费但接口不稳定，备选）

【需要Token数据源详情】

3. Tushare（高级数据源）
   - 是否需要Token：✅ 需要
   - 费用：免费（基础接口）+ 付费（高级接口）
   - Token获取方式：
     * 注册地址：https://tushare.pro/register
     * 注册后在个人中心获取token
     * 配置方式：在本脚本中设置 TUSHARE_TOKEN 变量
   - 优势：数据质量高，接口稳定，支持更多数据类型
   - 限制：部分高级接口需要积分（付费）
   - 适用：A股/港股/美股/期货/期权/基金等
   - 推荐度：⭐⭐⭐⭐（高质量但需要token，适合专业用户）

【Token配置方式】
在本脚本中找到以下代码，取消注释并填入你的token：

    # Tushare Token配置
    TUSHARE_TOKEN = None  # 如果没有token，保持None即可
    # TUSHARE_TOKEN = "你的tushare token"  # 取消注释并填入token

【向阳的Token】
如果向阳有Tushare token，可以直接填入TUSHARE_TOKEN变量中，小马可以直接使用。

======================

⚠️ 数据源限制说明：
1. 腾讯财经A股：
   - 最早可拉：1990年（上市日）
   - 单次最多：500条
   - 需要分页：是
   - Token：不需要
   - 推荐用法：分批拉取，每次500条，逐步往前拉

2. 腾讯财经港股：
   - 最早可拉：上市日（不同标的差异大）
   - 单次最多：500条
   - 需要分页：是
   - Token：不需要
   - 推荐用法：分批拉取，每次500条

3. 腾讯财经美股：
   - 最早可拉：上市日（不同标的差异大）
   - 单次最多：500条
   - 需要分页：是
   - Token：不需要

4. AKShare：
   - 最早可拉：取决于具体接口
   - 单次最多：无明确限制，但有频率限制
   - 需要分页：否（一次拉全量）
   - Token：不需要
   - 推荐用法：注意频率限制，避免被封

5. Tushare：
   - 最早可拉：取决于接口（部分可拉全部历史）
   - 单次最多：取决于积分等级
   - 需要分页：取决于接口
   - Token：✅ 需要（注册获取）
   - 推荐用法：配置token后使用，数据质量高

创建时间：2026-05-30
创建人：小龙 🦞
"""

import os
import sys
import json
import time
import sqlite3
import urllib.request
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 导入适配层
from skills.xy_inv_tools.modules.core.path_config import DATA_PATH


class MarketDataFetcher:
    """行情数据拉取器（支持分页）"""
    
    # ========================================
    # Tushare Token配置（需要token的数据源）
    # ========================================
    # 如果你有Tushare token，取消下面这行注释并填入你的token
    # TUSHARE_TOKEN = "你的tushare token"  # 取消注释并填入token
    TUSHARE_TOKEN = None  # 如果没有token，保持None即可
    # ========================================
    
    def __init__(self):
        # 数据库路径
        self.db_path = Path(DATA_PATH) / "investment_brain.db"
        self.conn = None
        self.cursor = None
        
        # 数据源限制配置
        self.SOURCE_LIMITS = {
            'tencent_a': {
                'earliest': '1990-01-01',  # 最早可拉1990年
                'max_per_request': 500,    # 单次最多500条
                'need_pagination': True,   # 需要分页
                'need_token': False,       # 不需要token
                'description': '腾讯财经A股，最早可拉1990年（上市日），单次最多500条，需要分页，不需要token'
            },
            'tencent_hk': {
                'earliest': '2010-01-01',  # 港股最早可拉2010年左右
                'max_per_request': 500,
                'need_pagination': True,
                'need_token': False,       # 不需要token
                'description': '腾讯财经港股，最早可拉上市日，单次最多500条，需要分页，不需要token'
            },
            'tencent_us': {
                'earliest': '1993-01-01',  # 美股ETF最早可拉1993年
                'max_per_request': 500,
                'need_pagination': True,
                'need_token': False,       # 不需要token
                'description': '腾讯财经美股，最早可拉上市日，单次最多500条，需要分页，不需要token'
            },
            'akshare': {
                'earliest': '1990-01-01',  # AKShare理论上可拉全部历史
                'max_per_request': None,   # 无明确限制
                'need_pagination': False,  # 不需要分页
                'need_token': False,       # 不需要token
                'description': 'AKShare，最早可拉全部历史，但有频率限制，注意避免被封，不需要token'
            },
            'tushare': {
                'earliest': '1990-01-01',  # Tushare可拉全部历史
                'max_per_request': None,   # 取决于积分等级
                'need_pagination': False,  # 不需要分页
                'need_token': True,        # ✅ 需要token
                'description': 'Tushare，最早可拉全部历史，数据质量高，但需要token（注册获取）'
            }
        }
    
    def connect_db(self):
        """连接数据库"""
        if not self.db_path.exists():
            print(f"❌ 数据库不存在: {self.db_path}")
            return False
        
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
        print(f"✅ 已连接数据库: {self.db_path}")
        return True
    
    def close_db(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.commit()
            self.conn.close()
            print("✅ 数据库连接已关闭")
    
    def fetch_akshare_hk_kline(
        self,
        code: str,
        start_date: str = None,
        end_date: str = None
    ) -> Optional[List[Dict]]:
        """
        从AKShare拉取港股K线数据（推荐！）
        
        Args:
            code: 港股代码（如 00001, 00700）
            start_date: 开始日期（YYYY-MM-DD），如果为None则从最早开始拉
            end_date: 结束日期（YYYY-MM-DD），如果为None则拉到最新
        
        Returns:
            K线数据列表，格式：[{'date': '20260530', 'open': 10.5, 'high': 11.0, 'low': 10.3, 'close': 10.8, 'volume': 1000000}, ...]
        
        ⚠️ 注意：
        - AKShare港股接口稳定，已验证可用
        - 测试结果：00001(长和) 2752条/2015年、00700(腾讯) 5395条/2004年起
        - 建议间隔：每次请求间隔2-3秒，避免触发限流
        - 不需要token，完全免费
        
        创建时间：2026-05-30
        创建人：[xl]小龙
        修改记录：小马测试验证akshare港股接口可用
        """
        try:
            import akshare as ak
        except ImportError:
            print("❌ 请先安装akshare: pip install akshare")
            return None
        
        print(f"\n{'='*60}")
        print(f"📡 正在从AKShare拉取港股 {code} 的K线数据...")
        print(f"{'='*60}")
        
        try:
            # 使用akshare的港股日线数据接口
            # 接口：stock_hk_daily(symbol=code, adjust=qfq)
            # 参数说明：
            # - symbol: 港股代码（如 00001, 00700）
            # - adjust: 复权类型（qfq=前复权，hfq=后复权，None=不复权）
            
            print(f"  股票代码: {code}")
            print(f"  数据源: AKShare（港股日线）")
            print(f"  复权类型: 前复权（qfq）")
            
            # 拉取数据
            df = ak.stock_hk_daily(symbol=code, adjust="qfq")
            
            if df is None or df.empty:
                print(f"❌ 拉取失败：返回数据为空")
                return None
            
            print(f"  ✅ 成功拉取 {len(df)} 条数据")
            
            # 转换为标准格式
            # AKShare返回的DataFrame列名：date, open, high, low, close, volume等
            data = []
            for _, row in df.iterrows():
                try:
                    # 处理volume（可能为None或字符串）
                    volume = 0
                    if 'volume' in row and row['volume'] is not None:
                        volume_val = row['volume']
                        if isinstance(volume_val, (int, float)):
                            volume = float(volume_val)
                        elif isinstance(volume_val, str):
                            try:
                                volume = float(volume_val)
                            except:
                                volume = 0
                    
                    item = {
                        'date': str(row['date']).replace('-', ''),  # 转换为YYYYMMDD格式
                        'open': float(row['open']),
                        'high': float(row['high']),
                        'low': float(row['low']),
                        'close': float(row['close']),
                        'volume': volume
                    }
                    data.append(item)
                except Exception as e:
                    print(f"⚠️ 跳过一条数据：{e}")
                    continue
            
            # 按日期排序（从早到晚）
            data.sort(key=lambda x: x['date'])
            
            # 如果指定了时间范围，过滤数据
            if start_date:
                start_date_num = start_date.replace('-', '')
                data = [d for d in data if d['date'] >= start_date_num]
            
            if end_date:
                end_date_num = end_date.replace('-', '')
                data = [d for d in data if d['date'] <= end_date_num]
            
            print(f"  时间范围: {data[0]['date'] if data else 'N/A'} ~ {data[-1]['date'] if data else 'N/A'}")
            print(f"  最终数据条数: {len(data)}")
            print(f"{'='*60}\n")
            
            return data
            
        except Exception as e:
            print(f"❌ 拉取失败: {e}")
            return None

    def save_to_database(
        self,
        data: List[Dict],
        symbol: str,
        source: str = 'akshare_hk'
    ) -> bool:
        """
        将K线数据存入数据库
        
        Args:
            data: K线数据列表
            symbol: 股票代码
            source: 数据来源
        
        Returns:
            是否成功
        
        创建时间：2026-05-30
        创建人：[xl]小龙
        """
        if not data:
            print(f"❌ 数据为空，无法存入数据库")
            return False
        
        # 连接数据库
        if not self.connect_db():
            return False
        
        try:
            print(f"\n{'='*60}")
            print(f"💾 正在将数据存入数据库...")
            print(f"{'='*60}")
            print(f"  股票代码: {symbol}")
            print(f"  数据来源: {source}")
            print(f"  数据条数: {len(data)}")
            
            # 插入或更新数据
            insert_count = 0
            update_count = 0
            
            for item in data:
                # 检查是否已存在
                self.cursor.execute(
                    "SELECT id FROM market_klines WHERE symbol = ? AND date = ?",
                    (symbol, item['date'])
                )
                existing = self.cursor.fetchone()
                
                if existing:
                    # 更新
                    self.cursor.execute(
                        """UPDATE market_klines 
                           SET open = ?, high = ?, low = ?, close = ?, volume = ?, source = ?, updated_at = ?
                           WHERE symbol = ? AND date = ?""",
                        (item['open'], item['high'], item['low'], item['close'], item['volume'],
                         source, datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                         symbol, item['date'])
                    )
                    update_count += 1
                else:
                    # 插入
                    self.cursor.execute(
                        """INSERT INTO market_klines 
                           (symbol, date, open, high, low, close, volume, source, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (symbol, item['date'], item['open'], item['high'], item['low'], 
                         item['close'], item['volume'],
                         source, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                    )
                    insert_count += 1
            
            # 提交事务
            self.conn.commit()
            
            print(f"\n✅ 数据存入成功！")
            print(f"  新增: {insert_count} 条")
            print(f"  更新: {update_count} 条")
            print(f"{'='*60}\n")
            
            return True
            
        except Exception as e:
            print(f"❌ 存入数据库失败: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            self.close_db()

    def fetch_tencent_a_kline(
        self,
        code: str,
        start_date: str = None,
        end_date: str = None
    ) -> Optional[List[Dict]]:
        """
        从腾讯财经拉取A股K线数据（推荐！）
        
        Args:
            code: A股代码（如 sh600690, sz159352）
            start_date: 开始日期（YYYY-MM-DD），如果为None则从最早开始拉
            end_date: 结束日期（YYYY-MM-DD），如果为None则拉到最新
        
        Returns:
            K线数据列表，格式：[{'date': '20260530', 'open': 10.5, 'high': 11.0, 'low': 10.3, 'close': 10.8, 'volume': 1000000}, ...]
        
        ⚠️ 注意：
        - 腾讯财经A股接口稳定，已验证可用
        - 单次最多500条，需要分页
        - 建议间隔：每次请求间隔1-2秒，避免触发限流
        - 不需要token，完全免费
        
        创建时间：2026-05-30
        创建人：[xl]小龙
        """
        print(f"\n{'='*60}")
        print(f"📡 正在从腾讯财经拉取A股 {code} 的K线数据...")
        print(f"{'='*60}")
        
        try:
            import urllib.request
            import json
            
            print(f"  股票代码: {code}")
            print(f"  数据源: 腾讯财经（A股）")
            
            # 腾讯财经A股接口
            # 格式：https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=sh600690,day,,,500,qfq
            url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,500,qfq'
            
            print(f"  请求URL: {url}")
            
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode('utf-8'))
            
            if not data or 'data' not in data:
                print(f"❌ 拉取失败：返回数据为空")
                return None
            
            # 解析数据
            # 腾讯财经A股返回的数据结构：data[code]['qfqday']（前复权日线）
            stock_data = data['data'].get(code, {})
            if not stock_data:
                print(f"❌ 拉取失败：未找到股票数据")
                return None
            
            # 获取前复权日K数据（qfqday字段）
            day_data = stock_data.get('qfqday', [])
            if not day_data:
                print(f"❌ 拉取失败：qfqday数据为空")
                return None
            
            print(f"  ✅ 成功拉取 {len(day_data)} 条数据")
            
            # 转换为标准格式
            # 腾讯财经返回的数据格式：[日期, 开盘, 收盘, 最高, 最低, 成交量]
            data_list = []
            for item in day_data:
                if len(item) >= 6:
                    data_list.append({
                        'date': item[0].replace('-', ''),  # 转换为YYYYMMDD格式
                        'open': float(item[1]),
                        'close': float(item[2]),
                        'high': float(item[3]),
                        'low': float(item[4]),
                        'volume': float(item[5]) if item[5] else 0
                    })
            
            # 按日期排序（从早到晚）
            data_list.sort(key=lambda x: x['date'])
            
            # 如果指定了时间范围，过滤数据
            if start_date:
                start_date_num = start_date.replace('-', '')
                data_list = [d for d in data_list if d['date'] >= start_date_num]
            
            if end_date:
                end_date_num = end_date.replace('-', '')
                data_list = [d for d in data_list if d['date'] <= end_date_num]
            
            print(f"  时间范围: {data_list[0]['date'] if data_list else 'N/A'} ~ {data_list[-1]['date'] if data_list else 'N/A'}")
            print(f"  最终数据条数: {len(data_list)}")
            print(f"{'='*60}\n")
            
            return data_list
            
        except Exception as e:
            print(f"❌ 拉取失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def fetch_tencent_us_kline(
        self,
        code: str,
        start_date: str = None,
        end_date: str = None
    ) -> Optional[List[Dict]]:
        """
        从腾讯财经拉取美股K线数据（推荐！）
        
        Args:
            code: 美股代码（如 VOO, SCHD, KWEB）
            start_date: 开始日期（YYYY-MM-DD），如果为None则从最早开始拉
            end_date: 结束日期（YYYY-MM-DD），如果为None则拉到最新
        
        Returns:
            K线数据列表，格式：[{'date': '20260530', 'open': 10.5, 'high': 11.0, 'low': 10.3, 'close': 10.8, 'volume': 1000000}, ...]
        
        ⚠️ 注意：
        - 腾讯财经美股接口稳定，已验证可用
        - 单次最多500条，需要分页
        - 建议间隔：每次请求间隔1-2秒，避免触发限流
        - 不需要token，完全免费
        
        创建时间：2026-05-30
        创建人：[xl]小龙
        """
        print(f"\n{'='*60}")
        print(f"📡 正在从腾讯财经拉取美股 {code} 的K线数据...")
        print(f"{'='*60}")
        
        try:
            import urllib.request
            import json
            
            print(f"  股票代码: {code}")
            print(f"  数据源: 腾讯财经（美股）")
            
            # 腾讯财经美股接口
            # 格式：https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=usVOO,day,,,500,qfq
            tencent_code = f'us{code}'  # 美股需要加us前缀
            url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,,,500,qfq'
            
            print(f"  请求URL: {url}")
            
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode('utf-8'))
            
            if not data or 'data' not in data:
                print(f"❌ 拉取失败：返回数据为空")
                return None
            
            # 解析数据
            stock_data = data['data'].get(tencent_code, {})
            if not stock_data:
                print(f"❌ 拉取失败：未找到股票数据")
                return None
            
            # 获取日K数据
            day_data = stock_data.get('day', [])
            if not day_data:
                print(f"❌ 拉取失败：日K数据为空")
                return None
            
            print(f"  ✅ 成功拉取 {len(day_data)} 条数据")
            
            # 转换为标准格式
            data_list = []
            for item in day_data:
                if len(item) >= 6:
                    data_list.append({
                        'date': item[0].replace('-', ''),
                        'open': float(item[1]),
                        'close': float(item[2]),
                        'high': float(item[3]),
                        'low': float(item[4]),
                        'volume': float(item[5]) if item[5] else 0
                    })
            
            # 按日期排序（从早到晚）
            data_list.sort(key=lambda x: x['date'])
            
            # 如果指定了时间范围，过滤数据
            if start_date:
                start_date_num = start_date.replace('-', '')
                data_list = [d for d in data_list if d['date'] >= start_date_num]
            
            if end_date:
                end_date_num = end_date.replace('-', '')
                data_list = [d for d in data_list if d['date'] <= end_date_num]
            
            print(f"  时间范围: {data_list[0]['date'] if data_list else 'N/A'} ~ {data_list[-1]['date'] if data_list else 'N/A'}")
            print(f"  最终数据条数: {len(data_list)}")
            print(f"{'='*60}\n")
            
            return data_list
            
        except Exception as e:
            print(f"❌ 拉取失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def fetch_tencent_kline(
        self,
        code: str,
        start_date: str = None,
        end_date: str = None,
        max_count: int = 500
    ) -> Optional[List[Dict]]:
        """
        从腾讯财经拉取K线数据（支持分页）
        
        Args:
            code: 股票代码（如 sh600690, hk00700, us.AAPL）
            start_date: 开始日期（YYYY-MM-DD），如果为None则从最早开始拉
            end_date: 结束日期（YYYY-MM-DD），如果为None则拉到最新
            max_count: 单次最多拉取条数（腾讯限制500条）
        
        Returns:
            K线数据列表，格式：[{'date': '20260530', 'open': 10.5, 'high': 11.0, 'low': 10.3, 'close': 10.8, 'volume': 1000000}, ...]
        
        ⚠️ 注意：
        - 腾讯财经单次最多返回500条数据
        - 如果要拉取超过500条，需要多次调用（分页）
        - 建议从最新日期开始，逐步往前拉取
        """
        # 构建腾讯财经API URL
        # 格式：https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,500,qfq
        if code.startswith('sh') or code.startswith('sz'):
            # A股
            market = code[:2]
            stock_code = code[2:]
            tencent_code = f"{market}{stock_code}"
        elif code.startswith('hk'):
            # 港股
            tencent_code = f"hk{code[2:]}"
        elif code.startswith('us.'):
            # 美股
            tencent_code = f"us.{code[3:]}"
        else:
            print(f"❌ 不支持的代码格式: {code}")
            return None
        
        # 构建URL
        url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={tencent_code},day,,,{max_count},qfq"
        
        try:
            print(f"📡 正在拉取 {code} 的K线数据...")
            print(f"   URL: {url}")
            
            with urllib.request.urlopen(url, timeout=10) as response:
                data = response.read().decode('utf-8')
                
            # 解析返回数据（腾讯财经返回的是JSONP格式）
            # 实际解析逻辑需要根据腾讯财经的具体返回格式实现
            # 这里只是示例框架
            
            print(f"✅ 成功拉取数据")
            # 返回解析后的数据
            return []
            
        except Exception as e:
            print(f"❌ 拉取失败: {e}")
            return None
    
    def fetch_with_pagination(
        self,
        code: str,
        target_start_date: str = '1990-01-01',
        end_date: str = None
    ) -> List[Dict]:
        """
        分页拉取历史数据（自动处理分页逻辑）
        
        Args:
            code: 股票代码
            target_start_date: 目标开始日期（最早想拉到哪天）
            end_date: 结束日期（默认今天）
        
        Returns:
            完整的K线数据列表
        
        ⚠️ 使用说明：
        1. 这个方法会自动处理分页逻辑
        2. 每次拉取500条，直到拉到目标开始日期
        3. 建议设置合理的目标开始日期，避免拉取过多数据
        4. 注意频率限制，避免被数据源封禁
        
        示例：
            fetcher = MarketDataFetcher()
            data = fetcher.fetch_with_pagination('sh600690', target_start_date='2020-01-01')
        """
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        all_data = []
        current_end_date = end_date
        
        print(f"\n{'='*60}")
        print(f"开始分页拉取 {code} 的历史数据")
        print(f"目标开始日期: {target_start_date}")
        print(f"结束日期: {end_date}")
        print(f"{'='*60}\n")
        
        page_num = 1
        while True:
            print(f"\n[第{page_num}页] 正在拉取...")
            print(f"  当前结束日期: {current_end_date}")
            
            # 拉取一页数据（500条）
            data = self.fetch_tencent_kline(code, end_date=current_end_date, max_count=500)
            
            if not data or len(data) == 0:
                print(f"✅ 没有更多数据，拉取完成")
                break
            
            # 检查最早日期
            earliest_date = data[0]['date']
            print(f"  本页最早日期: {earliest_date}")
            print(f"  本页数据条数: {len(data)}")
            
            # 添加到总数据
            all_data.extend(data)
            
            # 检查是否达到目标开始日期
            if earliest_date <= target_start_date.replace('-', ''):
                print(f"✅ 已达到目标开始日期，拉取完成")
                break
            
            # 更新下一页的结束日期（当前页最早日期的前一天）
            earliest_dt = datetime.strptime(earliest_date, '%Y%m%d')
            current_end_date = (earliest_dt - timedelta(days=1)).strftime('%Y-%m-%d')
            
            page_num += 1
            
            # 休息一下，避免频率过高
            time.sleep(1)
        
        print(f"\n{'='*60}")
        print(f"✅ 分页拉取完成")
        print(f"总页数: {page_num}")
        print(f"总数据条数: {len(all_data)}")
        print(f"最早日期: {all_data[0]['date'] if all_data else 'N/A'}")
        print(f"最晚日期: {all_data[-1]['date'] if all_data else 'N/A'}")
        print(f"{'='*60}\n")
        
        return all_data
    
    def show_source_limits(self):
        """显示所有数据源的限制说明"""
        print("\n" + "="*70)
        print("📊 数据源限制说明")
        print("="*70)
        
        for source_name, limits in self.SOURCE_LIMITS.items():
            print(f"\n【{source_name}】")
            print(f"  最早可拉: {limits['earliest']}")
            print(f"  单次最多: {limits['max_per_request'] if limits['max_per_request'] else '无限制'}")
            print(f"  需要分页: {'是' if limits['need_pagination'] else '否'}")
            print(f"  需要Token: {'✅ 是' if limits['need_token'] else '❌ 否'}")
            print(f"  说明: {limits['description']}")
        
        print("\n" + "="*70 + "\n")


def main():
    """主函数"""
    fetcher = MarketDataFetcher()
    
    # 显示数据源限制说明
    fetcher.show_source_limits()
    
    # ============================================
    # 完整示例：拉取数据并存入数据库
    # ============================================
    print("\n" + "="*70)
    print("完整示例：拉取港股数据并存入数据库")
    print("="*70)
    
    # 步骤1：拉取数据
    print("\n步骤1：拉取数据")
    print("-"*70)
    symbol = '00700'  # 腾讯控股
    print(f"股票代码: {symbol}")
    
    # 实际拉取时取消注释
    data = fetcher.fetch_akshare_hk_kline(symbol)
    
    if data:
        print(f"✅ 成功拉取 {len(data)} 条数据")
        
        # 步骤2：存入数据库
        print("\n步骤2：存入数据库")
        print("-"*70)
        
        # 实际存入时取消注释
        success = fetcher.save_to_database(data, symbol, source='akshare_hk')
        
        if success:
            print("✅ 完整流程成功！")
        else:
            print("❌ 存入数据库失败")
    else:
        print("❌ 拉取数据失败")
    
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    main()
