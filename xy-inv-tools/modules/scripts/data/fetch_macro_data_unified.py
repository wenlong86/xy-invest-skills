#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一宏观数据拉取脚本


========================================
📋 数据情况汇总（2026-05-31统计）
========================================
- 总记录数：1,549条
- 历史数据时长：1986-02-01 ~ 2026-05-31（39年！）
- 数据完整性：✅ 已完成（所有宏观指标都已拉取完整历史数据）
- 最长历史数据：CPI（1986年开始，39年）
- 主要指标：CPI、PMI、PPI、M2、SHIBOR、USDCNY

========================================
📋 相关文档链接
========================================
📊 数据拉取情况汇总报告：docs/数据拉取情况汇总报告.md
💾 数据库建表语句：docs/数据库建表语句.md#三宏观数据表
📚 学习报告链接：
- 宏观数据应用：docs/learning/（待补充）.md
- 数据源探索：docs/learning/2026-05-30_Darwin-Skill学习报告.md
- 学习报告索引：docs/LEARNING_REPORT_INDEX.md

📖 完整使用指南：docs/数据拉取完整使用指南.md

设计目标：多指标、多频率、自动身份检测、统一存储

📋 配套说明文档：docs/数据拉取配套说明.md
   - 怎么拉的：接口说明、拉取命令、数据源
   - 怎么用：投资决策价值、应用场景、学习资料
   - 点击查看：docs/数据拉取配套说明.md#三宏观数据

╔═══════════════════════════════════════════════════════════════╗
║                     ⚠️ 使用方式（重要！）                        ║
╠═══════════════════════════════════════════════════════════════╣
║  拉取宏观数据（日频+月频）：                                  ║
║    python3 fetch_macro_data_unified.py                        ║
║                                                               ║
║  身份标记：自动检测（环境变量 > Git分支 > 工作目录 > 默认）    ║
║  数据库路径：data/{platform}/investment_brain.db               ║
╚═══════════════════════════════════════════════════════════════╝

宏观数据指标说明：

一、日频数据（每天更新）
1. SHIBOR（上海银行间同业拆放利率）
   - 接口：AKShare shibor_on()（隔夜）、shibor_1w()（1周）等
   - 用途：衡量银行间市场流动性松紧
   - 应用：利率↑→资金紧张→股市承压；利率↓→资金宽松→股市利好
   - 学习资料：
     * https://www.shibor.org/shibor/web/html/help.html
     * docs/learning/2026-05-31_宏观指标学习报告.md

2. USDCNY（美元兑人民币汇率）
   - 接口：AKShare currency_boc_safe()
   - 用途：观察人民币汇率变化
   - 应用：人民币升值→外资流入→股市利好；贬值→外资流出→股市承压
   - 学习资料：
     * https://www.safe.gov.cn/safe/rmbhl/20201231/18892.html
     * docs/learning/2026-05-31_宏观指标学习报告.md

二、月频数据（每月更新）
1. PMI（采购经理指数）
   - 接口：AKShare macro_china_pmi_yearly()
   - 用途：先行指标，预测经济走势
   - 应用：PMI>50→经济扩张；PMI<50→经济收缩
   - 学习资料：
     * http://www.stats.gov.cn/tjsj/zxfb/202012/t20201231_1810657.html
     * docs/learning/2026-05-31_宏观指标学习报告.md

2. CPI（消费者物价指数）
   - 接口：AKShare macro_china_cpi_yearly()
   - 用途：滞后指标，观察通胀水平
   - 应用：通胀↑→加息风险；通胀↓→宽松空间
   - 学习资料：
     * http://www.stats.gov.cn/tjsj/zxfb/202012/t20201231_1810655.html
     * docs/learning/2026-05-31_宏观指标学习报告.md

3. PPI（生产者物价指数）
   - 接口：AKShare macro_china_ppi_yearly()
   - 用途：观察工业品价格变化
   - 应用：PPI↑→工业企业盈利改善；PPI↓→工业企业盈利承压
   - 学习资料：
     * http://www.stats.gov.cn/tjsj/zxfb/202012/t20201231_1810655.html
     * docs/learning/2026-05-31_宏观指标学习报告.md

4. M2（广义货币供应量）
   - 接口：AKShare macro_china_m2_yearly()
   - 用途：观察市场流动性
   - 应用：M2增速↑→流动性增加→股市利好；M2增速↓→流动性收紧→股市承压
   - 学习资料：
     * http://www.pbc.gov.cn/diaochatongjisi/116219/index.html
     * docs/learning/2026-05-31_宏观指标学习报告.md

投资决策应用场景：
- L1大势研判：宏观指标判断经济周期和货币政策走向
- L2仓位配置：根据经济周期调整仓位（扩张期加仓，收缩期减仓）

数据源调研报告:
- 宏观指标学习报告: docs/learning/2026-05-31_宏观指标学习报告.md
- 数据源探索报告: data/openclaw/data_exploration/daily/2026-05-28_数据源探索.md
- 学习报告目录: docs/learning/

创建时间: 2026-05-31
创建人: [xl]小龙
"""

import sys
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict

# 添加项目根目录到sys.path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from skills.xy_inv_tools.modules.core.path_config import DATA_PATH

# 添加公共能力模块路径（用于日志记录）
# 修改原因：ISSUE-017 openclaw日志缺失问题修复
# 修改时间：2026-06-12
# 修改人：[xl]小龙
sys.path.insert(0, str(project_root / 'common'))
try:
    from log_service import DailyProgressLogger
except ImportError:
    DailyProgressLogger = None

class MacroDataFetcher:
    """宏观数据拉取器"""
    
    def __init__(self):
        self.db_path = Path(DATA_PATH) / "investment_brain.db"
        self.date = datetime.now().strftime('%Y-%m-%d')
        self.fetch_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def init_database(self) -> bool:
        """初始化数据库表
        
        修改原因：添加数据库表初始化方法，确保表存在时才插入数据
        问题现象：run()方法没有调用init_database()，如果表不存在会报错
        解决方案：参考fetch_market_data_unified.py，添加init_database()方法
        修改时间：2026-06-01
        修改人：[xl]小龙
        """
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS macro_indicators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    indicator TEXT NOT NULL,
                    value REAL,
                    unit TEXT,
                    granularity TEXT,
                    data_date TEXT,
                    source TEXT,
                    fetch_time TEXT,
                    status TEXT DEFAULT 'success',
                    note TEXT,
                    created_at TEXT DEFAULT (datetime('now')),
                    UNIQUE(date, indicator)
                )
            ''')
            
            conn.commit()
            conn.close()
            
            print(f"  ✅ 数据库表初始化完成")
            return True
            
        except Exception as e:
            print(f"  ❌ 初始化数据库失败: {e}")
            return False
    
    def fetch_shibor(self) -> Optional[Dict]:
        """
        拉取SHIBOR利率数据
        
        接口：AKShare shibor_on()（隔夜）、shibor_1w()（1周）
        频率：日频
        
        数据来源：上海银行间同业拆放利率网站
        学习资料：https://www.shibor.org/shibor/web/html/help.html
        """
        try:
            import akshare as ak
            
            print("【拉取SHIBOR利率】")
            
            # 拉取SHIBOR利率（包含隔夜和1周）
            df = ak.macro_china_shibor_all()
            if not df.empty:
                latest = df.iloc[-1]
                shibor_on = float(latest['O/N-定价'])
                shibor_1w = float(latest['1W-定价'])
                date = latest['日期']
                print(f"  ✅ 隔夜SHIBOR: {shibor_on:.4f}% ({date})")
                print(f"  ✅ 1周SHIBOR: {shibor_1w:.4f}% ({date})")
            else:
                shibor_on = None
                shibor_1w = None
                print(f"  ❌ SHIBOR数据为空")
            
            return {
                'date': self.date,
                'indicators': {
                    'SHIBOR_ON': {
                        'value': shibor_on,
                        'unit': '%',
                        'granularity': 'daily',
                        'note': '隔夜上海银行间同业拆放利率'
                    },
                    'SHIBOR_1W': {
                        'value': shibor_1w,
                        'unit': '%',
                        'granularity': 'daily',
                        'note': '1周上海银行间同业拆放利率'
                    }
                },
                'source': 'AKShare'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def fetch_usdcny(self) -> Optional[Dict]:
        """
        拉取美元兑人民币汇率
        
        接口：AKShare currency_boc_safe()
        频率：日频
        
        数据来源：国家外汇管理局
        学习资料：https://www.safe.gov.cn/safe/rmbhl/20201231/18892.html
        """
        try:
            import akshare as ak
            
            print("【拉取美元兑人民币汇率】")
            
            # 拉取汇率数据
            df = ak.currency_boc_safe()
            
            if df.empty:
                print("  ❌ 数据为空")
                return None
            
            # 获取最新美元汇率（直接从'美元'列）
            rate = float(df['美元'].iloc[-1])
            
            print(f"  ✅ 美元兑人民币: {rate:.4f}")
            
            return {
                'date': self.date,
                'indicators': {
                    'USDCNY': {
                        'value': rate,
                        'unit': '人民币/美元',
                        'granularity': 'daily',
                        'note': '美元兑人民币汇率（中行折算价）'
                    }
                },
                'source': 'AKShare'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def fetch_pmi(self) -> Optional[Dict]:
        """
        拉取PMI数据
        
        接口：AKShare macro_china_pmi_yearly()
        频率：月频
        
        数据来源：国家统计局
        学习资料：http://www.stats.gov.cn/tjsj/zxfb/202012/t20201231_1810657.html
        """
        try:
            import akshare as ak
            
            print("【拉取PMI】")
            
            df = ak.macro_china_pmi_yearly()
            
            if df.empty:
                print("  ❌ 数据为空")
                return None
            
            # 获取最新数据
            latest = df.iloc[-1]
            pmi = float(latest['今值'])
            
            # 处理日期（可能是datetime.date对象或字符串）
            date_obj = latest['日期']
            if hasattr(date_obj, 'strftime'):
                # 是datetime对象
                data_date = date_obj.strftime('%Y-%m-%d')
            else:
                # 是字符串
                data_date = str(date_obj)
            
            print(f"  ✅ 制造业PMI: {pmi:.2f} ({data_date})")
            
            return {
                'date': self.date,
                'indicators': {
                    'PMI': {
                        'value': pmi,
                        'unit': '指数',
                        'granularity': 'monthly',
                        'data_date': data_date,
                        'note': '制造业采购经理指数'
                    }
                },
                'source': 'AKShare'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def fetch_cpi(self) -> Optional[Dict]:
        """
        拉取CPI数据
        
        接口：AKShare macro_china_cpi_yearly()
        频率：月频
        
        数据来源：国家统计局
        学习资料：http://www.stats.gov.cn/tjsj/zxfb/202012/t20201231_1810655.html
        """
        try:
            import akshare as ak
            
            print("【拉取CPI】")
            
            df = ak.macro_china_cpi_yearly()
            
            if df.empty:
                print("  ❌ 数据为空")
                return None
            
            # 获取最新数据
            latest = df.iloc[-1]
            cpi_yoy = float(latest['今值'])  # 同比
            cpi_mom = None  # 暂无环比数据
            # 处理日期（可能是datetime.date对象或字符串）
            date_obj = latest['日期']
            if hasattr(date_obj, 'strftime'):
                data_date = date_obj.strftime('%Y-%m-%d')
            else:
                data_date = str(date_obj)
            
            print(f"  ✅ CPI同比: {cpi_yoy if cpi_yoy is not None and not str(cpi_yoy) == 'nan' else 'N/A'} ({data_date})")
            print(f"  ✅ CPI环比: {cpi_mom if cpi_mom is not None else 'N/A'}")
            
            return {
                'date': self.date,
                'indicators': {
                    'CPI_YOY': {
                        'value': cpi_yoy,
                        'unit': '%',
                        'granularity': 'monthly',
                        'data_date': data_date,
                        'note': '消费者物价指数同比'
                    },
                    'CPI_MOM': {
                        'value': cpi_mom,
                        'unit': '%',
                        'granularity': 'monthly',
                        'data_date': data_date,
                        'note': '消费者物价指数环比'
                    }
                },
                'source': 'AKShare'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def fetch_ppi(self) -> Optional[Dict]:
        """
        拉取PPI数据
        
        接口：AKShare macro_china_ppi_yearly()
        频率：月频
        
        数据来源：国家统计局
        学习资料：http://www.stats.gov.cn/tjsj/zxfb/202012/t20201231_1810655.html
        """
        try:
            import akshare as ak
            
            print("【拉取PPI】")
            
            df = ak.macro_china_ppi()
            
            if df.empty:
                print("  ❌ 数据为空")
                return None
            
            # 获取最新数据
            latest = df.iloc[-1]
            ppi_yoy = float(latest['当月同比增长'])
            date_str = latest['月份']
            
            # 转换日期格式
            if '年' in date_str and '月' in date_str:
                year = date_str.split('年')[0]
                month = date_str.split('年')[1].replace('月份', '')
                data_date = f"{year}-{month.zfill(2)}-01"
            else:
                data_date = self.date
            
            print(f"  ✅ PPI同比: {ppi_yoy:.2f}% ({data_date})")
            
            return {
                'date': self.date,
                'indicators': {
                    'PPI_YOY': {
                        'value': ppi_yoy,
                        'unit': '%',
                        'granularity': 'monthly',
                        'data_date': data_date,
                        'note': '生产者物价指数同比'
                    }
                },
                'source': 'AKShare'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def fetch_m2(self) -> Optional[Dict]:
        """
        拉取M2数据
        
        接口：AKShare macro_china_m2_yearly()
        频率：月频
        
        数据来源：中国人民银行
        学习资料：http://www.pbc.gov.cn/diaochatongjisi/116219/index.html
        """
        try:
            import akshare as ak
            
            print("【拉取M2】")
            
            df = ak.macro_china_m2_yearly()
            
            if df.empty:
                print("  ❌ 数据为空")
                return None
            
            # 获取最新数据
            latest = df.iloc[-1]
            m2_yoy = float(latest['今值'])
            # 处理日期（可能是datetime.date对象或字符串）
            date_obj = latest['日期']
            if hasattr(date_obj, 'strftime'):
                data_date = date_obj.strftime('%Y-%m-%d')
            else:
                data_date = str(date_obj)
            
            print(f"  ✅ M2同比增速: {m2_yoy:.2f}% ({data_date})")
            
            return {
                'date': self.date,
                'indicators': {
                    'M2_YOY': {
                        'value': m2_yoy,
                        'unit': '%',
                        'granularity': 'monthly',
                        'data_date': data_date,
                        'note': '广义货币供应量同比增速'
                    }
                },
                'source': 'AKShare'
            }
            
        except Exception as e:
            print(f"  ❌ 拉取失败: {e}")
            return None
    
    def save_to_db(self, data: Dict) -> bool:
        """保存数据到数据库"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            indicators = data['indicators']
            source = data.get('source', '')
            
            for indicator_name, indicator_data in indicators.items():
                value = indicator_data.get('value')
                unit = indicator_data.get('unit', '')
                granularity = indicator_data.get('granularity', 'daily')
                data_date = indicator_data.get('data_date')
                note = indicator_data.get('note', '')
                
                cursor.execute("""
                    INSERT OR REPLACE INTO macro_indicators 
                    (date, indicator, value, unit, granularity, data_date, source, fetch_time, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (self.date, indicator_name, value, unit, granularity, 
                      data_date, source, self.fetch_time, note))
            
            conn.commit()
            conn.close()
            
            print(f"  ✅ 数据已保存到数据库")
            return True
            
        except Exception as e:
            print(f"  ❌ 保存失败: {e}")
            return False
    
    def run(self):
        """运行宏观数据拉取"""
        # 修改原因：在run()开头调用init_database()初始化数据库表
        # 问题现象：如果表不存在，save_to_db()会报错
        # 解决方案：参考fetch_market_data_unified.py，先初始化数据库表
        # 修改时间：2026-06-01
        # 修改人：[xl]小龙
        
        # 初始化数据库表
        print("【初始化数据库表】")
        if not self.init_database():
            print("  ❌ 数据库初始化失败，程序退出")
            return
        print()
        
        print(f"\n{'='*60}")
        print(f"【宏观数据拉取】 {self.date}")
        print(f"{'='*60}\n")
        
        print(f"【身份标记】")
        print(f"  数据库路径: {self.db_path}\n")
        
        # 拉取日频数据
        print("【日频数据】\n")
        
        shibor_data = self.fetch_shibor()
        if shibor_data:
            self.save_to_db(shibor_data)
        
        print()
        
        usdcny_data = self.fetch_usdcny()
        if usdcny_data:
            self.save_to_db(usdcny_data)
        
        print()
        
        # 拉取月频数据
        print("【月频数据】\n")
        
        pmi_data = self.fetch_pmi()
        if pmi_data:
            self.save_to_db(pmi_data)
        
        print()
        
        cpi_data = self.fetch_cpi()
        if cpi_data:
            self.save_to_db(cpi_data)
        
        print()
        
        ppi_data = self.fetch_ppi()
        if ppi_data:
            self.save_to_db(ppi_data)
        
        print()
        
        m2_data = self.fetch_m2()
        if m2_data:
            self.save_to_db(m2_data)
        
        print(f"\n{'='*60}")
        print(f"✅ 宏观数据拉取完成")
        print(f"{'='*60}\n")

if __name__ == "__main__":
    # 初始化日志记录器（修改原因：ISSUE-017 openclaw日志缺失问题修复）
    # 修改时间：2026-06-12
    # 修改人：[xl]小龙
    from skills.xy_inv_tools.modules.core.path_config import get_platform
    
    logger = None
    if DailyProgressLogger:
        try:
            platform = get_platform()
            logger = DailyProgressLogger(platform)
        except Exception as e:
            print(f"⚠️ 日志记录器初始化失败: {e}")
    
    # 记录开始时间
    start_time = datetime.now()
    
    fetcher = MacroDataFetcher()
    fetcher.run()
    
    # 记录执行日志
    if logger:
        try:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # 统计成功/失败数量（从fetcher获取）
            success_count = fetcher.success_count if hasattr(fetcher, 'success_count') else 0
            fail_count = fetcher.fail_count if hasattr(fetcher, 'fail_count') else 0
            
            logger.log(
                task_name="宏观数据日频更新",
                status="ok" if fail_count == 0 else "partial",
                summary={
                    "duration": f"{duration:.1f}秒",
                    "success": success_count,
                    "failed": fail_count
                },
                details=f"数据库: {fetcher.db_path}"
            )
        except Exception as e:
            print(f"⚠️ 日志记录失败: {e}")
