#!/usr/bin/env python3
"""
宏观数据自动更新脚本
每日06:00自动抓取15项宏观指标
"""

import os
import sys
import json
import akshare as ak
from datetime import datetime
from typing import Dict, Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DATA_DIR = os.path.expanduser("~/market-data/macro")
os.makedirs(DATA_DIR, exist_ok=True)


def fetch_macro_data() -> Dict[str, Any]:
    """
    抓取15项宏观指标
    """
    results = {
        "update_time": datetime.now().isoformat(),
        "indicators": {}
    }
    
    # 1. 制造业PMI
    try:
        df = ak.macro_china_pmi()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["pmi"] = {
                "value": float(latest["制造业PMI"]),
                "date": str(latest["月份"]),
                "source": "akshare"
            }
            print(f"✅ PMI: {latest['制造业PMI']}")
    except Exception as e:
        print(f"❌ PMI: {str(e)[:40]}")
        results["indicators"]["pmi"] = None
    
    # 2. CPI同比
    try:
        df = ak.macro_china_cpi_yearly()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["cpi"] = {
                "value": float(latest["全国当月同比"]),
                "date": str(latest["月份"]),
                "source": "akshare"
            }
            print(f"✅ CPI: {latest['全国当月同比']}%")
    except Exception as e:
        print(f"❌ CPI: {str(e)[:40]}")
        results["indicators"]["cpi"] = None
    
    # 3. M2增速
    try:
        df = ak.macro_china_money_supply()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["m2"] = {
                "value": float(latest["M2同比增长"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ M2: {latest['M2同比增长']}%")
    except Exception as e:
        print(f"❌ M2: {str(e)[:40]}")
        results["indicators"]["m2"] = None
    
    # 4. 社融增量
    try:
        df = ak.macro_china_new_financial_credit()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["social_finance"] = {
                "value": float(latest["社会融资规模增量(亿元)"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ 社融: {latest['社会融资规模增量(亿元)']}亿元")
    except Exception as e:
        print(f"❌ 社融: {str(e)[:40]}")
        results["indicators"]["social_finance"] = None
    
    # 5. SHIBOR隔夜
    try:
        df = ak.macro_china_shibor_all()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["shibor_overnight"] = {
                "value": float(latest["O/N-定价"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ SHIBOR隔夜: {latest['O/N-定价']}%")
    except Exception as e:
        print(f"❌ SHIBOR: {str(e)[:40]}")
        results["indicators"]["shibor_overnight"] = None
    
    # 6. 10Y国债收益率
    try:
        df = ak.bond_zh_us_rate()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["bond_10y"] = {
                "value": float(latest["中国国债收益率10年"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ 10Y国债: {latest['中国国债收益率10年']}%")
    except Exception as e:
        print(f"❌ 10Y国债: {str(e)[:40]}")
        results["indicators"]["bond_10y"] = None
    
    # 7. 人民币汇率
    try:
        df = ak.currency_boc_safe()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["usd_cny"] = {
                "value": float(latest["中间价"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ USD/CNY: {latest['中间价']}")
    except Exception as e:
        print(f"❌ 汇率: {str(e)[:40]}")
        results["indicators"]["usd_cny"] = None
    
    # 8. VIX恐慌指数
    try:
        df = ak.index_us_stock_sina(symbol=".VIX")
        if df is not None and len(df) > 0:
            latest = df.iloc[-1]  # 最新一天
            results["indicators"]["vix"] = {
                "value": float(latest["close"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ VIX: {latest['close']}")
    except Exception as e:
        print(f"❌ VIX: {str(e)[:40]}")
        results["indicators"]["vix"] = None
    
    # 9. 美元指数
    try:
        df = ak.index_us_stock_sina(symbol=".DXY")
        if df is not None and len(df) > 0:
            latest = df.iloc[-1]
            results["indicators"]["dxy"] = {
                "value": float(latest["close"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ DXY: {latest['close']}")
    except Exception as e:
        print(f"❌ DXY: {str(e)[:40]}")
        results["indicators"]["dxy"] = None
    
    # 10. 10Y美债收益率
    try:
        df = ak.us_treasury_yield()
        if df is not None and len(df) > 0:
            latest = df.iloc[0]
            results["indicators"]["us_bond_10y"] = {
                "value": float(latest["10年"]),
                "date": str(latest["日期"]),
                "source": "akshare"
            }
            print(f"✅ 美债10Y: {latest['10年']}%")
    except Exception as e:
        print(f"❌ 美债10Y: {str(e)[:40]}")
        results["indicators"]["us_bond_10y"] = None
    
    # 11-15. 其他指标可以按需添加
    # 包括：2Y美债、布伦特原油、美联储利率等
    
    return results


def save_macro_data(data: Dict):
    """保存宏观数据"""
    filename = datetime.now().strftime("%Y%m%d") + "_macro.json"
    filepath = os.path.join(DATA_DIR, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return filepath


def generate_macro_summary(data: Dict) -> str:
    """生成宏观数据摘要"""
    indicators = data.get("indicators", {})
    
    summary = []
    summary.append("🌐 宏观数据更新")
    summary.append(f"更新时间: {data['update_time'][:19]}")
    summary.append("")
    
    # 国内指标
    summary.append("📊 国内指标:")
    if indicators.get("pmi"):
        summary.append(f"  PMI: {indicators['pmi']['value']}")
    if indicators.get("cpi"):
        summary.append(f"  CPI: {indicators['cpi']['value']}%")
    if indicators.get("m2"):
        summary.append(f"  M2: {indicators['m2']['value']}%")
    if indicators.get("shibor_overnight"):
        summary.append(f"  SHIBOR: {indicators['shibor_overnight']['value']}%")
    if indicators.get("bond_10y"):
        summary.append(f"  10Y国债: {indicators['bond_10y']['value']}%")
    if indicators.get("usd_cny"):
        summary.append(f"  USD/CNY: {indicators['usd_cny']['value']}")
    
    summary.append("")
    summary.append("🌍 国际指标:")
    if indicators.get("vix"):
        summary.append(f"  VIX: {indicators['vix']['value']}")
    if indicators.get("dxy"):
        summary.append(f"  DXY: {indicators['dxy']['value']}")
    if indicators.get("us_bond_10y"):
        summary.append(f"  美债10Y: {indicators['us_bond_10y']['value']}%")
    
    return "\n".join(summary)


if __name__ == "__main__":
    print("="*60)
    print("🌐 宏观数据自动更新")
    print("="*60)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    data = fetch_macro_data()
    
    # 保存
    filepath = save_macro_data(data)
    print(f"\n💾 已保存: {filepath}")
    
    # 生成摘要
    summary = generate_macro_summary(data)
    print(f"\n{'='*60}")
    print(summary)
    print("="*60)
    
    # 统计
    success_count = sum(1 for v in data["indicators"].values() if v is not None)
    total_count = len(data["indicators"])
    print(f"\n📊 成功率: {success_count}/{total_count} ({success_count/total_count*100:.1f}%)")
