#!/usr/bin/env python3
"""
自动市场复盘器 v3
设计目标：每日市场走势复盘，积累市场判断经验
执行频率：每个交易日 19:00
成果输出：learning_accumulator/market_review/YYYY-MM-DD_市场复盘.md

v3改进：
- 使用多数据源聚合获取器（冗余备份 + 自动切换）
- 数据质量打分（0-100分）
- 数据来源记录（可追溯）

创建时间：2026-05-28
创建人：小龙 🦞

---
修改记录：
2026-05-28 小龙 升级到v3版本
  - 修改原因：v2版本数据源单一，akshare失败导致报告内容为空
  - 问题现象：市场复盘报告全是[待填充]，指数和板块数据获取失败
  - 解决方案：集成多数据源获取器，腾讯接口获取指数（稳定），akshare获取板块（容错处理）
2026-05-28 小龙 创建v2版本
  - 修改原因：v1版本只生成空框架，没有实际数据
  - 问题现象：报告全是[待填充]占位符，不是真正的学习
  - 解决方案：接入腾讯接口获取真实指数数据
---
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 导入多数据源获取器
from skills.xy_inv_market_data.modules.data_fetch.multi_source_fetcher import create_market_fetcher
# 导入成长性追踪器
from scripts.learning.growth_tracker import GrowthTracker


def review_market():
    """市场复盘主函数"""
    print("=" * 80)
    print("📊 自动市场复盘器 v3 启动")
    print("=" * 80)
    
    # 初始化成长性追踪器
    tracker = GrowthTracker("market_review")
    
    # 获取上次行动建议
    last_actions = tracker.get_next_actions()
    if last_actions:
        print("\n📋 上次复盘建议：")
        for action in last_actions[:3]:  # 只显示前3条
            print(f"  - {action}")
    
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    today_display = today.strftime("%Y-%m-%d %H:%M")
    
    # 创建输出目录
    output_dir = project_root / "data" / "openclaw" / "learning_accumulator" / "market_review"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # ========== 使用多数据源获取器 ==========
    print("\n📈 正在获取市场数据（多数据源模式）...")
    
    fetcher = create_market_fetcher()
    
    # 1. 获取大盘指数（多数据源）
    print("\n📊 大盘指数：")
    index_data, index_meta = fetcher.fetch_with_fallback('index')
    if index_meta['success']:
        print(f"  ✅ 来源: {index_meta['source']} | 质量: {index_meta['score']}分")
        for name, data in index_data.items():
            print(f"    {name}: {data['收盘']:.2f} ({data['涨跌幅']:+.2f}%)")
    else:
        print(f"  ❌ {index_meta['message']}")
    
    # 2. 获取市场情绪（多数据源）
    print("\n📈 市场情绪：")
    sentiment_data, sentiment_meta = fetcher.fetch_with_fallback('sentiment')
    if sentiment_meta['success']:
        print(f"  ✅ 来源: {sentiment_meta['source']} | 质量: {sentiment_meta['score']}分")
        print(f"    涨跌比: {sentiment_data.get('涨跌比', '暂无')}")
        print(f"    涨停: {sentiment_data.get('涨停数', '暂无')} | 跌停: {sentiment_data.get('跌停数', '暂无')}")
    else:
        print(f"  ❌ {sentiment_meta['message']}")
    
    # 3. 获取板块数据（多数据源）
    print("\n🔄 板块数据：")
    sector_data, sector_meta = fetcher.fetch_with_fallback('sector')
    if sector_meta['success']:
        print(f"  ✅ 来源: {sector_meta['source']} | 质量: {sector_meta['score']}分")
        if '领涨板块' in sector_data:
            print(f"    领涨: {', '.join([f'{n}({p})' for n, p in sector_data['领涨板块']])}")
        if '领跌板块' in sector_data:
            print(f"    领跌: {', '.join([f'{n}({p})' for n, p in sector_data['领跌板块']])}")
    else:
        print(f"  ❌ {sector_meta['message']}")
    
    # ========== 组装报告内容 ==========
    
    # 指数部分
    index_lines = []
    if index_meta['success'] and index_data:
        for name in ['上证指数', '深证成指', '创业板指', '恒生指数']:
            if name in index_data:
                data = index_data[name]
                change = data['涨跌幅']
                change_str = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
                index_lines.append(f"- **{name}**: {data['收盘']:.2f} ({change_str})")
    if not index_lines:
        index_lines = ["- 暂无指数数据"]
    
    # 情绪部分
    sentiment_lines = []
    if sentiment_meta['success'] and sentiment_data:
        sentiment_lines.append(f"- **涨跌比**: {sentiment_data.get('涨跌比', '暂无')}")
        sentiment_lines.append(f"- **涨停数**: {sentiment_data.get('涨停数', '暂无')}")
        sentiment_lines.append(f"- **跌停数**: {sentiment_data.get('跌停数', '暂无')}")
        sentiment_lines.append(f"- **成交量**: {sentiment_data.get('成交量', '暂无')}")
    else:
        sentiment_lines.append(f"- ⚠️ 数据获取失败: {sentiment_meta.get('message', '未知错误')}")
    
    # 板块部分
    sector_lines = []
    if sector_meta['success'] and sector_data:
        if '领涨板块' in sector_data:
            sector_lines.append("\n### 领涨板块")
            for name, pct in sector_data['领涨板块']:
                sector_lines.append(f"- {name}: {pct}")
        if '领跌板块' in sector_data:
            sector_lines.append("\n### 领跌板块")
            for name, pct in sector_data['领跌板块']:
                sector_lines.append(f"- {name}: {pct}")
    else:
        sector_lines.append(f"\n### 板块数据\n- ⚠️ 数据获取失败: {sector_meta.get('message', '未知错误')}")
    
    # 数据质量报告
    quality_lines = []
    quality_lines.append(f"- **大盘指数**: {index_meta['source']} | {index_meta['score']}分")
    quality_lines.append(f"- **市场情绪**: {sentiment_meta['source']} | {sentiment_meta['score']}分")
    quality_lines.append(f"- **板块数据**: {sector_meta['source']} | {sector_meta['score']}分")
    
    # ========== 生成复盘报告 ==========
    report_content = f"""# 市场复盘报告

**复盘日期**: {today_display}
**复盘人**: 小龙 🦞
**目标**: 积累市场判断经验，提升投资决策能力

---

## 📊 大势研判

### 指数走势
{chr(10).join(index_lines)}

### 市场情绪
{chr(10).join(sentiment_lines)}

---

## 🔄 板块轮动
{chr(10).join(sector_lines)}

---

## 📈 数据质量报告
{chr(10).join(quality_lines)}

---

## 💡 经验总结

### 今日市场特点
- [待总结]

### 关键事件影响
- [待记录]

### 明日走势预判
- [待预判]

### 操作建议
- [待给出]

---

**小龙 🦞**
*向阳投资大脑 - 市场复盘者*
"""
    
    # 写入报告
    report_file = output_dir / f"{today_str}_市场复盘.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f"\n✅ 复盘报告已生成: {report_file}")
    print("=" * 80)

if __name__ == "__main__":
    review_market()