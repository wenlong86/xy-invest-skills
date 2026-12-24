# ⚠️ 已废弃 - 2026-05-31
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一行情数据拉取脚本
功能：读取symbols.json，自动识别市场，调用对应数据源，统一存入数据库

使用方法：
    python3 scripts/data/fetch_all_market_data.py

创建时间：2026-05-30
创建人：[xl]小龙

---
修改记录：
2026-05-30 [xl]小龙：创建统一入口脚本
  - 修改原因：向阳要求一个脚本入口，内部自动按标的分流处理
  - 问题现象：小马需要分别调用不同方法拉取不同市场数据
  - 解决方案：创建统一入口，读取symbols.json自动分流
---
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import List, Dict, Optional

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.data.fetch_market_data_with_pagination import MarketDataFetcher


def load_symbols() -> Dict:
    """加载symbols.json配置文件"""
    symbols_path = Path(__file__).parent.parent.parent / "data" / "symbols.json"
    
    if not symbols_path.exists():
        print(f"❌ symbols.json不存在: {symbols_path}")
        return {}
    
    with open(symbols_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def identify_market(code: str) -> str:
    """
    识别标的市场类型
    
    Args:
        code: 标的代码
    
    Returns:
        市场类型：'hk'（港股）, 'a_etf'（A股ETF）, 'a_stock'（A股股票）, 'us'（美股）, 'index'（指数）, 'unknown'
    """
    # 优先判断指数（特殊规则）
    # 指数：sh000001（上证指数）、sz399001（深证成指）等
    if (code.startswith('sh000') or code.startswith('sz399') or 
        code in ['sh000001', 'sh000300', 'sz399001', 'sz399006']):
        return 'index'
    
    # 港股：hk00700, HK.00001 等
    if code.startswith('hk') or code.startswith('HK.'):
        return 'hk'
    
    # A股ETF：159352, 588000 等（6位数字，以1或5开头）
    if len(code) == 6 and code.isdigit():
        if code.startswith('1') or code.startswith('5'):
            return 'a_etf'
        # A股股票：600690, 000001 等
        else:
            return 'a_stock'
    
    # A股股票（带前缀）：sh600690, sz000001 等
    if code.startswith('sh') or code.startswith('sz'):
        return 'a_stock'
    
    # 美股：VOO, SCHD, KWEB 等（大写字母）
    if code.isupper() and code.isalpha():
        return 'us'
    
    return 'unknown'


def fetch_single_symbol(fetcher: MarketDataFetcher, code: str, name: str) -> Optional[List[Dict]]:
    """
    拉取单个标的的数据
    
    Args:
        fetcher: 数据拉取器
        code: 标的代码
        name: 标的名称
    
    Returns:
        K线数据列表
    """
    market = identify_market(code)
    
    print(f"\n{'='*70}")
    print(f"📊 正在拉取: {name} ({code}) - 市场: {market}")
    print(f"{'='*70}")
    
    try:
        data = None
        
        if market == 'hk':
            # 港股：使用AKShare
            # 提取港股代码（去掉hk或HK.前缀）
            hk_code = code.replace('hk', '').replace('HK.', '').zfill(5)
            data = fetcher.fetch_akshare_hk_kline(hk_code)
            
        elif market == 'a_etf':
            # A股ETF：使用腾讯财经
            # 添加sz前缀（ETF主要在深圳交易所）
            tencent_code = f'sz{code}'
            data = fetcher.fetch_tencent_a_kline(tencent_code)
            
        elif market == 'a_stock':
            # A股股票：使用腾讯财经
            # 如果已经有sh/sz前缀，直接使用；否则根据首字符判断
            if code.startswith('sh') or code.startswith('sz'):
                tencent_code = code
            else:
                # 6开头是上证，其他是深证
                if code.startswith('6'):
                    tencent_code = f'sh{code}'
                else:
                    tencent_code = f'sz{code}'
            data = fetcher.fetch_tencent_a_kline(tencent_code)
            
        elif market == 'us':
            # 美股：暂时跳过（需要找替代方案）
            print(f"⚠️ 美股数据源受限，暂时跳过")
            print(f"   腾讯财经只能拉取最新一天数据")
            print(f"   后续将探索yfinance等替代方案")
            return None
            
        elif market == 'index':
            # 指数：使用腾讯财经
            data = fetcher.fetch_tencent_a_kline(code)
            
        else:
            print(f"❌ 无法识别市场类型: {code}")
            return None
        
        if data:
            print(f"✅ 成功拉取 {len(data)} 条数据")
            return data
        else:
            print(f"❌ 拉取失败")
            return None
            
    except Exception as e:
        print(f"❌ 拉取失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """主函数"""
    print("\n" + "="*70)
    print("🚀 统一行情数据拉取脚本")
    print("="*70)
    print("功能：读取symbols.json，自动识别市场，调用对应数据源，统一存入数据库")
    print("="*70 + "\n")
    
    # 1. 加载symbols.json
    print("【步骤1】加载symbols.json")
    print("-"*70)
    symbols = load_symbols()
    
    if not symbols:
        print("❌ symbols.json为空或不存在")
        return
    
    print(f"✅ 加载成功，共 {len(symbols)} 个标的")
    
    # 2. 创建数据拉取器
    print("\n【步骤2】创建数据拉取器")
    print("-"*70)
    fetcher = MarketDataFetcher()
    print("✅ 数据拉取器创建成功")
    
    # 3. 统计各市场数量
    print("\n【步骤3】统计各市场数量")
    print("-"*70)
    market_count = {}
    for code, info in symbols.items():
        market = identify_market(code)
        market_count[market] = market_count.get(market, 0) + 1
    
    print(f"市场分布：")
    for market, count in sorted(market_count.items()):
        print(f"  {market}: {count} 个")
    
    # 4. 开始拉取数据
    print("\n【步骤4】开始拉取数据")
    print("-"*70)
    
    success_count = 0
    fail_count = 0
    skip_count = 0
    
    for i, (code, info) in enumerate(symbols.items(), 1):
        name = info.get('name', code)
        
        print(f"\n进度: {i}/{len(symbols)}")
        
        # 拉取数据
        data = fetch_single_symbol(fetcher, code, name)
        
        if data:
            # 存入数据库
            symbol = code  # 使用原始代码作为symbol
            market = identify_market(code)
            source = f'tencent_{market}' if market in ['a_etf', 'a_stock', 'index'] else f'akshare_{market}'
            
            success = fetcher.save_to_database(data, symbol, source=source)
            
            if success:
                success_count += 1
                print(f"✅ {name} ({code}) 拉取并存储成功")
            else:
                fail_count += 1
                print(f"❌ {name} ({code}) 存储失败")
        else:
            skip_count += 1
            print(f"⚠️ {name} ({code}) 跳过")
        
        # 控制频率，避免被封
        if i < len(symbols):
            print(f"   ⏳ 等待2秒...")
            time.sleep(2)
    
    # 5. 汇总结果
    print("\n" + "="*70)
    print("📊 拉取完成汇总")
    print("="*70)
    print(f"✅ 成功: {success_count} 个")
    print(f"❌ 失败: {fail_count} 个")
    print(f"⚠️ 跳过: {skip_count} 个（美股等）")
    print(f"📋 总计: {len(symbols)} 个")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
