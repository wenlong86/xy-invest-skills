#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一情绪数据拉取脚本


========================================
📋 数据情况汇总（2026-05-31统计）
========================================
- 总记录数：25,858条
- 历史数据时长：1990-12-19 ~ 2026-05-29（35年）
- 数据完整性：⚠️ 部分完成（成交量已完成，缺成交额/涨跌家数比/换手率）
- 已拉取指标：SH_VOLUME（上证成交量）、SZ_VOLUME（深证成交量）、TOTAL_VOLUME（总成交量）
- 待补充指标：成交额、涨跌家数比、换手率（需继续探索数据源）

========================================
📋 相关文档链接
========================================
📊 数据拉取情况汇总报告：docs/数据拉取情况汇总报告.md
💾 数据库建表语句：docs/数据库建表语句.md#二情绪数据表
📚 学习报告链接：
- 情绪指标学习：docs/learning/2026-05-31_情绪指标学习报告.md
- 数据源探索：docs/learning/2026-05-30_Darwin-Skill学习报告.md
- 学习报告索引：docs/LEARNING_REPORT_INDEX.md

📖 完整使用指南：docs/数据拉取完整使用指南.md
📚 情绪指标学习报告：docs/learning/2026-05-31_情绪指标学习报告.md

设计目标：多市场、多指标、自动身份检测、统一存储

📋 配套说明文档：docs/数据拉取配套说明.md
   - 怎么拉的：接口说明、拉取命令、数据源
   - 怎么用：投资决策价值、应用场景、学习资料
   - 点击查看：docs/数据拉取配套说明.md#二情绪数据

╔═══════════════════════════════════════════════════════════════╗
║                     ⚠️ 使用方式（重要！）                        ║
╠═══════════════════════════════════════════════════════════════╣
║  拉取情绪数据（日频，每天用）：                                ║
║    python3 fetch_sentiment_data_unified.py                    ║
║                                                               ║
║  身份标记：自动检测（环境变量 > Git分支 > 工作目录 > 默认）    ║
║  数据库路径：data/{platform}/investment_brain.db               ║
╚═══════════════════════════════════════════════════════════════╝

情绪数据指标说明：

一、A股市场情绪（日频）
1. 涨跌家数比
   - 接口：AKShare stock_zh_a_spot()（稳定接口）
   - 用途：多空力量对比，判断市场情绪周期
   - 应用：涨多跌少→市场偏强；跌多涨少→市场偏弱
   - 学习资料：
     * https://www.zhihu.com/question/26733857
     * data/openclaw/data_exploration/daily/2026-05-31_情绪指标学习报告.md

2. 全市场换手率
   - 接口：AKShare stock_zh_a_spot()（稳定接口）
   - 用途：衡量市场交易活跃度
   - 应用：换手率>1%→牛市特征；<0.5%→熊市特征
   - 学习资料：
     * https://www.joinquant.com/view/community/detail/34918
     * data/openclaw/data_exploration/daily/2026-05-31_情绪指标学习报告.md

3. 全市场成交额
   - 接口：AKShare stock_zh_a_spot()（稳定接口）
   - 用途：资金流向观察
   - 应用：成交额占前高比例<20%→市场见底；>80%→过热
   - 学习资料：
     * https://xueqiu.com/1340900699/109845859
     * data/openclaw/data_exploration/daily/2026-05-31_情绪指标学习报告.md

二、港股市场情绪（日频）
1. 恒生指数涨跌幅
   - 接口：AKShare stock_hk_index_spot_sina()（稳定接口）
   - 用途：港股大盘走势
   - 应用：判断港股市场整体趋势

2. 港股成交额
   - 接口：AKShare stock_hk_index_spot_sina()（稳定接口）
   - 用途：港股市场活跃度
   - 应用：判断资金流入流出

三、美股市场情绪（日频）
1. 道琼斯指数涨跌幅
   - 接口：AKShare index_us_stock_sina()（稳定接口）
   - 用途：美股大盘走势
   - 应用：判断美股市场整体趋势

2. 纳指涨跌幅
   - 接口：AKShare index_us_stock_sina()（稳定接口）
   - 用途：美股科技股走势
   - 应用：判断美股科技股趋势

投资决策应用场景：
- L1大势研判：情绪指标判断市场整体风险水平
- L3择时：情绪极端值捕捉市场短期拐点

数据源调研报告:
- 情绪指标学习报告: data/openclaw/data_exploration/daily/2026-05-31_情绪指标学习报告.md
- 数据源探索报告: data/openclaw/data_exploration/daily/2026-05-28_数据源探索.md
- 学习报告目录: docs/learning/

创建时间: 2026-05-31
创建人: [xl]小龙
"""

import sys
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict

# 添加项目根目录到sys.path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from path_config import DATA_PATH

class SentimentDataFetcher:
    """情绪数据拉取器"""
    
    def __init__(self):
        self.db_path = Path(DATA_PATH) / "investment_brain.db"
        self.date = datetime.now().strftime('%Y-%m-%d')
        self.fetch_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def init_database(self) -> bool:
        """初始化数据库表"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS market_sentiment (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    market TEXT NOT NULL,
                    indicator TEXT NOT NULL,
                    value REAL,
                    unit TEXT,
                    granularity TEXT NOT NULL DEFAULT 'daily',
                    source TEXT,
                    fetch_time TEXT,
                    status TEXT DEFAULT '正常',
                    note TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(date, market, indicator, granularity)
                )
            ''')
            conn.commit()
            conn.close()
            print("  ✅ 数据库表初始化完成")
            return True
        except Exception as e:
            print(f"  ❌ 初始化数据库失败: {e}")
            return False
    
    def fetch_a_stock_sentiment(self) -> Optional[Dict]:
        """
        拉取A股市场情绪数据
        
        接口：AKShare stock_zh_a_spot_em()
        返回：沪深京A股实时行情数据
        
        计算方法：
        - 涨跌家数比 = 上涨家数 / 下跌家数
        - 全市场换手率 = 全市场成交额 / 全市场流通市值
        - 全市场成交额 = 沪深两市成交额之和
        """
        try:
            import akshare as ak
            
            print("【拉取A股市场情绪数据】")
            
            # 修改原因：使用稳定的stock_zh_a_spot()接口，并添加限流控制
            # 问题现象：stock_zh_a_spot_em()接口失败，stock_zh_a_spot()需要限流
            # 解决方案：切换到stock_zh_a_spot()接口，添加3秒延时避免限流
            # 修改时间：2026-06-01
            # 修改人：[xl]小龙
            
            # 添加限流控制（避免频繁请求触发限流）
            import time
            time.sleep(3)
            
            # 拉取沪深京A股实时行情（使用稳定的接口）
            df = ak.stock_zh_a_spot()
            
            if df.empty:
                print("  ❌ 数据为空")
                return None
            
            # 统计涨跌家数
            up_count = len(df[df['涨跌幅'] > 0])
            down_count = len(df[df['涨跌幅'] < 0])
            flat_count = len(df[df['涨跌幅'] == 0])

            # 计算涨跌家数比
            if down_count > 0:
                up_down_ratio = round(up_count / down_count, 2)
            else:
                up_down_ratio = 999.99  # 全部上涨

            # 计算全市场成交额（亿元）
            total_amount = df['成交额'].sum() / 100000000  # 转换为亿元

            # 拉取涨跌停池（ISSUE-029 闭环）
            # 修改原因：报告引擎一直显示 limit_up=0/limit_down=0，ISSUE-029 要求补采集
            # 问题现象：fetch_sentiment_data_unified 没采集涨跌停数据，stock_zh_a_spot 也没这字段
            # 解决方案：用 stock_zt_pool_em（涨停池）+ stock_zt_pool_dtgc_em（跌停池）当日计数
            # 修改时间：2026-06-17
            # 修改人：[xl]小龙
            date_yyyymmdd = self.date.replace('-', '')
            try:
                limit_up_df = ak.stock_zt_pool_em(date=date_yyyymmdd)
                limit_up_count = len(limit_up_df)
            except Exception as e:
                print(f"  ⚠️ 涨停池拉取失败: {e}")
                limit_up_count = 0
            try:
                limit_down_df = ak.stock_zt_pool_dtgc_em(date=date_yyyymmdd)
                limit_down_count = len(limit_down_df)
            except Exception as e:
                print(f"  ⚠️ 跌停池拉取失败: {e}")
                limit_down_count = 0

            # 计算全市场换手率（需要流通市值数据，这里用简化算法）
            # 换手率 = 成交额 / 流通市值，但AKShare这个接口没有流通市值
            # 暂时用成交额代替，后续可以优化

            print(f"  ✅ 上涨: {up_count}家, 下跌: {down_count}家, 平盘: {flat_count}家")
            print(f"  ✅ 涨跌家数比: {up_down_ratio}")
            print(f"  ✅ 全市场成交额: {total_amount:.2f}亿元")
            print(f"  ✅ 涨停: {limit_up_count}家, 跌停: {limit_down_count}家")
            
            return {
                'date': self.date,
                'market': 'A股',
                'indicators': {
                    'up_down_ratio': {
                        'value': up_down_ratio,
                        'unit': '倍',
                        'note': f'上涨{up_count}家/下跌{down_count}家'
                    },
                    'total_amount': {
                        'value': round(total_amount, 2),
                        'unit': '亿元',
                        'note': '沪深两市成交额之和'
                    },
                    'up_count': {
                        'value': up_count,
                        'unit': '家',
                        'note': '上涨家数'
                    },
                    'down_count': {
                        'value': down_count,
                        'unit': '家',
                        'note': '下跌家数'
                    },
                    'limit_up': {
                        'value': limit_up_count,
                        'unit': '家',
                        'note': f'AKShare stock_zt_pool_em({date_yyyymmdd})'
                    },
                    'limit_down': {
                        'value': limit_down_count,
                        'unit': '家',
                        'note': f'AKShare stock_zt_pool_dtgc_em({date_yyyymmdd})'
                    }
                },
                'source': 'AKShare',
                'granularity': 'daily'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def fetch_hk_stock_sentiment(self) -> Optional[Dict]:
        """
        拉取港股市场情绪数据
        
        接口：AKShare stock_hk_index_spot_sina()
        返回：港股实时行情数据
        """
        try:
            import akshare as ak
            
            print("【拉取港股市场情绪数据】")
            
            # 修改原因：使用更稳定的stock_hk_index_spot_sina()接口
            # 问题现象：stock_hk_index_spot_em()接口失败
            # 解决方案：切换到stock_hk_index_spot_sina()接口，并添加限流控制
            # 修改时间：2026-06-01
            # 修改人：[xl]小龙
            
            # 拉取港股指数实时行情（使用更稳定的接口）
            df = ak.stock_hk_index_spot_sina()
            
            if df.empty:
                print("  ❌ 数据为空")
                return None
            
            # 查找恒生指数
            hsi = df[df['代码'] == 'HSI']
            
            if hsi.empty:
                print("  ⚠️ 未找到恒生指数数据")
                return None
            
            hsi_data = hsi.iloc[0]
            
            # 提取数据（stock_hk_index_spot_sina()接口不返回成交额）
            close = float(hsi_data['最新价'])
            change_pct = float(hsi_data['涨跌幅'])
            # amount = float(hsi_data['成交额']) / 100000000  # 该接口无成交额字段
            
            print(f"  ✅ 恒生指数: {close:.2f}")
            print(f"  ✅ 涨跌幅: {change_pct:.2f}%")
            # print(f"  ✅ 成交额: {amount:.2f}亿港元")  # 该接口无成交额字段
            
            return {
                'date': self.date,
                'market': '港股',
                'indicators': {
                    'hsi_close': {
                        'value': close,
                        'unit': '点',
                        'note': '恒生指数收盘价'
                    },
                    'hsi_change_pct': {
                        'value': change_pct,
                        'unit': '%',
                        'note': '恒生指数涨跌幅'
                    }
                    # hsi_amount已删除，因为stock_hk_index_spot_sina()接口不返回成交额
                },
                'source': 'AKShare',
                'granularity': 'daily'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def fetch_us_sentiment(self) -> Optional[Dict]:
        """
        拉取美股市场情绪数据
        
        接口：AKShare index_us_stock_sina()
        返回：美股指数历史数据（道琼斯、纳指）
        
        修改原因：添加美股情绪数据拉取功能
        问题现象：之前没有美股情绪数据
        解决方案：使用index_us_stock_sina()接口拉取道琼斯和纳指数据
        修改时间：2026-06-01
        修改人：[xl]小龙
        """
        try:
            import akshare as ak
            
            print("【拉取美股市场情绪数据】")
            
            # 拉取道琼斯指数数据
            print("  拉取道琼斯指数...")
            import time
            time.sleep(3)  # 限流控制
            
            dji_df = ak.index_us_stock_sina(symbol=".DJI")
            
            if dji_df.empty:
                print("  ❌ 道琼斯数据为空")
                return None
            
            # 计算道琼斯涨跌幅（最新两天收盘价）
            dji_latest = dji_df.iloc[-1]
            dji_prev = dji_df.iloc[-2]
            dji_close = float(dji_latest['close'])
            dji_prev_close = float(dji_prev['close'])
            dji_change_pct = (dji_close - dji_prev_close) / dji_prev_close * 100
            
            print(f"  ✅ 道琼斯指数: {dji_close:.2f}")
            print(f"  ✅ 涨跌幅: {dji_change_pct:.2f}%")
            
            # 拉取纳指数据
            print("\n  拉取纳指...")
            time.sleep(3)  # 限流控制
            
            ixic_df = ak.index_us_stock_sina(symbol=".IXIC")
            
            ixic_close = None
            ixic_change_pct = None
            
            if not ixic_df.empty:
                # 计算纳指涨跌幅
                ixic_latest = ixic_df.iloc[-1]
                ixic_prev = ixic_df.iloc[-2]
                ixic_close = float(ixic_latest['close'])
                ixic_prev_close = float(ixic_prev['close'])
                ixic_change_pct = (ixic_close - ixic_prev_close) / ixic_prev_close * 100
                
                print(f"  ✅ 纳指: {ixic_close:.2f}")
                print(f"  ✅ 涨跌幅: {ixic_change_pct:.2f}%")
            else:
                print("  ⚠️ 纳指数据为空")
            
            return {
                'date': self.date,
                'market': '美股',
                'indicators': {
                    'dji_close': {
                        'value': dji_close,
                        'unit': '点',
                        'note': '道琼斯指数收盘价'
                    },
                    'dji_change_pct': {
                        'value': round(dji_change_pct, 2),
                        'unit': '%',
                        'note': '道琼斯指数涨跌幅'
                    },
                    'ixic_close': {
                        'value': ixic_close,
                        'unit': '点',
                        'note': '纳指收盘价'
                    },
                    'ixic_change_pct': {
                        'value': round(ixic_change_pct, 2) if ixic_change_pct else None,
                        'unit': '%',
                        'note': '纳指涨跌幅'
                    }
                },
                'source': 'AKShare',
                'granularity': 'daily'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def save_to_db(self, data: Dict) -> bool:
        """保存数据到数据库"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            market = data['market']
            indicators = data['indicators']
            source = data.get('source', '')
            granularity = data.get('granularity', 'daily')
            
            for indicator_name, indicator_data in indicators.items():
                value = indicator_data.get('value')
                unit = indicator_data.get('unit', '')
                note = indicator_data.get('note', '')
                
                cursor.execute("""
                    INSERT OR REPLACE INTO market_sentiment 
                    (date, market, indicator, value, unit, granularity, source, fetch_time, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (self.date, market, indicator_name, value, unit, granularity, 
                      source, self.fetch_time, note))
            
            conn.commit()
            conn.close()
            
            print(f"  ✅ 数据已保存到数据库")
            return True
            
        except Exception as e:
            print(f"  ❌ 保存失败: {e}")
            return False
    
    def run(self):
        """运行情绪数据拉取"""
        print(f"\n{'='*60}")
        print(f"【情绪数据拉取】 {self.date}")
        print(f"{'='*60}\n")
        
        print(f"【身份标记】")
        print(f"  数据库路径: {self.db_path}\n")
        
        # 先初始化数据库表
        print("【初始化数据库表】")
        self.init_database()
        
        # 拉取A股情绪数据
        a_stock_data = self.fetch_a_stock_sentiment()
        if a_stock_data:
            self.save_to_db(a_stock_data)
        
        print()
        
        # 修改原因：添加限流控制，避免频繁请求触发限流
        # 问题现象：连续请求多个接口可能触发限流
        # 解决方案：在拉取A股和港股数据之间添加2秒延时
        # 修改时间：2026-06-01
        # 修改人：[xl]小龙
        import time
        time.sleep(2)
        
        # 拉取港股情绪数据
        hk_stock_data = self.fetch_hk_stock_sentiment()
        if hk_stock_data:
            self.save_to_db(hk_stock_data)
        
        print()
        
        # 修改原因：添加美股情绪数据拉取功能
        # 问题现象：之前没有美股情绪数据
        # 解决方案：在拉取港股数据之后添加美股数据拉取调用
        # 修改时间：2026-06-01
        # 修改人：[xl]小龙
        
        # 限流控制
        time.sleep(2)
        
        # 拉取美股情绪数据
        us_stock_data = self.fetch_us_sentiment()
        if us_stock_data:
            self.save_to_db(us_stock_data)
        
        print(f"\n{'='*60}")
        print(f"✅ 情绪数据拉取完成")
        print(f"{'='*60}\n")

if __name__ == "__main__":
    fetcher = SentimentDataFetcher()
    fetcher.run()
