#!/usr/bin/env python3
"""
向阳投资大脑 — 数据质量监控脚本
检查数据完整性、异常值、缺失情况
"""

import json
import os
import sys
from datetime import datetime

DATA_DIR = os.path.expanduser("~/market-data/daily")
REQUIRED_SYMBOLS = [
    "A500ETF南方", "科创50ETF", "医疗ETF华宝", "消费ETF汇添富",
    "电力ETF", "红利低波ETF", "自由现金流ETF", "海尔智家", "平安银行",
    "十年国债ETF", "腾讯控股", "盈富基金", "安硕恒生科技",
    "VOO标普500", "SCHD高股息", "KWEB", "CWEB",
    "VTV", "VEA", "VWO", "XLK", "XLV"
]

MIN_DATA_COUNT = 100  # 最少需要100条数据


def check_data_quality():
    """检查数据质量"""
    issues = []
    stats = {
        "total": len(REQUIRED_SYMBOLS),
        "ok": 0,
        "missing": 0,
        "insufficient": 0,
        "error": 0
    }
    
    print("🌻 向阳投资大脑 — 数据质量监控")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📊 检查 {len(REQUIRED_SYMBOLS)} 只标的")
    print("-" * 60)
    
    for symbol in REQUIRED_SYMBOLS:
        filepath = os.path.join(DATA_DIR, f"{symbol}.json")
        
        # 检查文件是否存在
        if not os.path.exists(filepath):
            issues.append({
                "symbol": symbol,
                "issue": "缺失",
                "severity": "高"
            })
            stats["missing"] += 1
            print(f"❌ {symbol:<15} 数据文件缺失")
            continue
        
        # 检查文件内容
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            klines = data.get("data", [])
            count = len(klines)
            
            if count == 0:
                issues.append({
                    "symbol": symbol,
                    "issue": "空数据",
                    "severity": "高"
                })
                stats["error"] += 1
                print(f"❌ {symbol:<15} 数据为空")
            elif count < MIN_DATA_COUNT:
                issues.append({
                    "symbol": symbol,
                    "issue": f"数据不足({count}条)",
                    "severity": "中"
                })
                stats["insufficient"] += 1
                print(f"⚠️  {symbol:<15} 数据不足: {count}条 (需{MIN_DATA_COUNT}+)")
            else:
                # 检查最新数据日期
                latest_date = klines[-1].get("date", "unknown")
                print(f"✅ {symbol:<15} 正常: {count}条 (最新:{latest_date})")
                stats["ok"] += 1
                
        except Exception as e:
            issues.append({
                "symbol": symbol,
                "issue": f"解析错误: {str(e)[:30]}",
                "severity": "高"
            })
            stats["error"] += 1
            print(f"❌ {symbol:<15} 解析错误: {str(e)[:30]}")
    
    print("-" * 60)
    print(f"📈 统计: ✅{stats['ok']} | ⚠️{stats['insufficient']} | ❌{stats['missing']+stats['error']}")
    
    # 生成报告
    report = {
        "check_time": datetime.now().isoformat(),
        "stats": stats,
        "issues": issues,
        "quality_score": round(stats["ok"] / stats["total"] * 100, 1)
    }
    
    # 保存报告
    log_dir = os.path.expanduser("~/xy-investment-brain/logs")
    os.makedirs(log_dir, exist_ok=True)
    report_file = os.path.join(log_dir, f"data_quality_{datetime.now().strftime('%Y%m%d')}.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"💾 报告保存: {report_file}")
    print(f"📊 质量评分: {report['quality_score']}%")
    
    # 返回状态码
    if stats["missing"] > 0 or stats["error"] > 0:
        return 1  # 有错误
    elif stats["insufficient"] > 0:
        return 2  # 有警告
    else:
        return 0  # 正常


def generate_alert(issues):
    """生成告警信息"""
    if not issues:
        return "✅ 数据质量正常"
    
    high_priority = [i for i in issues if i["severity"] == "高"]
    medium_priority = [i for i in issues if i["severity"] == "中"]
    
    lines = ["⚠️ 数据质量告警"]
    
    if high_priority:
        lines.append(f"\n🔴 严重问题 ({len(high_priority)}项):")
        for issue in high_priority:
            lines.append(f"  • {issue['symbol']}: {issue['issue']}")
    
    if medium_priority:
        lines.append(f"\n🟡 警告 ({len(medium_priority)}项):")
        for issue in medium_priority:
            lines.append(f"  • {issue['symbol']}: {issue['issue']}")
    
    return "\n".join(lines)


if __name__ == "__main__":
    exit_code = check_data_quality()
    sys.exit(exit_code)
