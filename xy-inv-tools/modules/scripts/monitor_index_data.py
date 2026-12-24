#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
指数数据监控脚本（修复版）
设计目标: 监控A股/港股/美股主要指数，生成监控报告并推送

========================================
📋 指数监控范围
========================================
A股指数：
- 上证指数 (sh000001)
- 上证50指数 (sh000016)
- 沪深300指数 (sh000300)
- 中证500指数 (sh000905)
- 创业板指 (sz399006)

港股指数：
- 恒生指数 (HSI)

美股指数：
- 道琼斯指数 (.DJI)
- 纳指 (.IXIC)
- 标普500指数 (.SPX)
- VIX恐慌指数 (.VIX)

========================================
📋 配套说明文档
========================================
📊 数据使用需求分析：docs/data_source_research/指数数据使用需求分析.md
   - 业务价值：支持三层框架L1大势研判
   - 应用场景：指数监控、情绪仪表盘、大势研判
   - 点击查看：docs/data_source_research/指数数据使用需求分析.md

========================================
📋 使用方式
========================================
  监控所有指数：
    python3 monitor_index_data.py

  推送报告：
    python3 monitor_index_data.py --push

创建时间: 2026-06-02 | 创建人: [xl]小龙
修改时间: 2026-06-02 | 修改人: [xl]小龙
修改内容: 修复港股和美股指数接口调用问题
"""

import akshare as ak
import json
import os
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 指数配置
INDEX_CONFIG = {
    # A股指数
    "上证指数": {"code": "sh000001", "market": "a股", "akshare_code": "sh000001"},
    "上证50指数": {"code": "sh000016", "market": "a股", "akshare_code": "sh000016"},
    "沪深300指数": {"code": "sh000300", "market": "a股", "akshare_code": "sh000300"},
    "中证500指数": {"code": "sh000905", "market": "a股", "akshare_code": "sh000905"},
    "创业板指": {"code": "sz399006", "market": "a股", "akshare_code": "sz399006"},
    
    # 港股指数
    "恒生指数": {"code": "HSI", "market": "hk", "akshare_code": "HSI"},
    
    # 美股指数（新浪接口）
    "道琼斯指数": {"code": ".DJI", "market": "us", "akshare_code": ".DJI"},
    "纳指": {"code": ".IXIC", "market": "us", "akshare_code": ".IXIC"},
    "标普500指数": {"code": ".SPX", "market": "us", "akshare_code": ".SPX"},
    "VIX恐慌指数": {"code": ".VIX", "market": "us", "akshare_code": ".VIX"},
}


class IndexMonitor:
    """指数监控器"""
    
    def __init__(self):
        self.data = {}
        self.errors = []
    
    def fetch_a_index(self, name, code):
        """拉取A股指数数据"""
        try:
            # 使用AKShare的stock_zh_index_daily接口
            df = ak.stock_zh_index_daily(symbol=code)
            if df.empty:
                return None
            
            # 获取最新数据
            latest = df.iloc[-1]
            return {
                "date": str(latest["date"]),
                "open": float(latest["open"]),
                "close": float(latest["close"]),
                "high": float(latest["high"]),
                "low": float(latest["low"]),
                "volume": float(latest["volume"]),
            }
        except Exception as e:
            self.errors.append(f"{name}: {str(e)}")
            return None
    
    def fetch_hk_index(self, name, code):
        """拉取港股指数数据"""
        try:
            # 尝试使用stock_hk_daily接口（港股通用）
            df = ak.stock_hk_daily(symbol=code, adjust="qfq")
            if df.empty:
                return None
            
            # 获取最新数据
            latest = df.iloc[-1]
            return {
                "date": str(latest["date"]),
                "open": float(latest["open"]),
                "close": float(latest["close"]),
                "high": float(latest["high"]),
                "low": float(latest["low"]),
                "volume": float(latest.get("volume", 0)),
            }
        except Exception as e:
            self.errors.append(f"{name}: {str(e)}")
            return None
    
    def fetch_us_index(self, name, code):
        """拉取美股指数数据"""
        try:
            # 使用AKShare的index_us_stock_sina接口
            # 注意：这个接口需要使用美股指数代码（如.DJI, .IXIC, .SPX, .VIX）
            data = ak.index_us_stock_sina(symbol=code)

            if data is None or (hasattr(data, 'empty') and data.empty):
                return None
            
            # 转换为DataFrame
            if isinstance(data, list):
                df = pd.DataFrame(data)
            else:
                df = data
            
            if df.empty or len(df) == 0:
                return None
            
            # 获取最新数据
            latest = df.iloc[-1]
            
            # 尝试不同的列名
            date_val = latest.get("date", latest.get("日期", ""))
            open_val = latest.get("open", latest.get("开盘价", 0))
            close_val = latest.get("close", latest.get("收盘价", 0))
            high_val = latest.get("high", latest.get("最高价", 0))
            low_val = latest.get("low", latest.get("最低价", 0))
            volume_val = latest.get("volume", latest.get("成交量", 0))
            
            return {
                "date": str(date_val),
                "open": float(open_val) if open_val else 0.0,
                "close": float(close_val) if close_val else 0.0,
                "high": float(high_val) if high_val else 0.0,
                "low": float(low_val) if low_val else 0.0,
                "volume": float(volume_val) if volume_val else 0.0,
            }
        except Exception as e:
            self.errors.append(f"{name}: {str(e)}")
            return None
    
    def fetch_all_indices(self):
        """拉取所有指数数据"""
        print("\n" + "="*70)
        print("📊 开始拉取指数数据")
        print("="*70)
        
        for name, config in INDEX_CONFIG.items():
            market = config["market"]
            code = config["akshare_code"]
            
            print(f"拉取 {name} ({code})...", end=" ")
            
            if market == "a股":
                data = self.fetch_a_index(name, code)
            elif market == "hk":
                data = self.fetch_hk_index(name, code)
            elif market == "us":
                data = self.fetch_us_index(name, code)
            else:
                data = None
            
            if data:
                self.data[name] = data
                print(f"✅ 成功 - 最新收盘: {data['close']:.2f}")
            else:
                print("❌ 失败")
        
        print(f"\n✅ 成功: {len(self.data)} 个")
        print(f"❌ 失败: {len(self.errors)} 个")
    
    def generate_report(self):
        """生成监控报告"""
        if not self.data:
            return "⚠️ 没有获取到任何指数数据"
        
        report = []
        report.append("\n" + "="*70)
        report.append("📊 指数行情监控报告")
        report.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("="*70)
        
        # A股指数
        report.append("\n【A股指数】")
        a_indices = {k: v for k, v in self.data.items() if INDEX_CONFIG[k]["market"] == "a股"}
        if a_indices:
            report.append(f"{'指数名称':<15} {'最新价':>10} {'日期':<20}")
            report.append("-" * 50)
            for name, data in a_indices.items():
                report.append(f"{name:<15} {data['close']:>10.2f} {str(data['date']):<20}")
        else:
            report.append("⚠️ 暂无数据")
        
        # 港股指数
        report.append("\n【港股指数】")
        hk_indices = {k: v for k, v in self.data.items() if INDEX_CONFIG[k]["market"] == "hk"}
        if hk_indices:
            report.append(f"{'指数名称':<15} {'最新价':>10} {'日期':<20}")
            report.append("-" * 50)
            for name, data in hk_indices.items():
                report.append(f"{name:<15} {data['close']:>10.2f} {str(data['date']):<20}")
        else:
            report.append("⚠️ 暂无数据")
        
        # 美股指数
        report.append("\n【美股指数】")
        us_indices = {k: v for k, v in self.data.items() if INDEX_CONFIG[k]["market"] == "us"}
        if us_indices:
            report.append(f"{'指数名称':<15} {'最新价':>10} {'日期':<20}")
            report.append("-" * 50)
            for name, data in us_indices.items():
                report.append(f"{name:<15} {data['close']:>10.2f} {str(data['date']):<20}")
        else:
            report.append("⚠️ 暂无数据")
        
        # 错误信息
        if self.errors:
            report.append("\n【错误信息】")
            for error in self.errors:
                report.append(f"❌ {error}")
        
        report.append("\n" + "="*70)
        
        return "\n".join(report)
    
    def save_report(self, report):
        """保存报告到文件"""
        reports_dir = PROJECT_ROOT / "skills" / "xy-inv-tools" / "data" / "openclaw" / "reports" / "index"
        reports_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"index_monitor_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        filepath = reports_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"\n📄 报告已保存: {filepath}")
        return filepath


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='指数数据监控脚本')
    parser.add_argument('--push', action='store_true', help='推送报告到QQ/飞书/QClaw')
    args = parser.parse_args()
    
    # 创建监控器
    monitor = IndexMonitor()
    
    # 拉取数据
    monitor.fetch_all_indices()
    
    # 生成报告
    report = monitor.generate_report()
    print(report)
    
    # 保存报告
    filepath = monitor.save_report(report)
    
    # 推送报告
    if args.push:
        print("\n📤 推送报告...")
        # TODO: 实现推送逻辑
        print("⚠️ 推送功能待实现")


if __name__ == "__main__":
    main()
