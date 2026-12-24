#!/usr/bin/env python3
"""
数据健康检查脚本

功能：
1. 检查行情数据是否新鲜
2. 检查情绪数据是否新鲜
3. 检查宏观数据是否新鲜
4. 检查推送队列是否有滞留文件

使用方法：
    python3 scripts/operations/check_data_freshness.py
    python3 scripts/operations/check_data_freshness.py --notify  # 发送告警通知

输出格式：JSON
"""

import os
import sys
import json
import argparse
from datetime import datetime

# 添加项目根目录到sys.path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from skills.xy_inv_market_data.modules.macro.macro_data_v3 import DataHealthChecker


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='数据健康检查')
    parser.add_argument('--notify', action='store_true', help='发送告警通知')
    parser.add_argument('--json', action='store_true', help='输出JSON格式')
    args = parser.parse_args()
    
    # 创建检查器并运行检查
    checker = DataHealthChecker()
    result = checker.run_all_checks()
    
    # 输出结果
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_data_health_report(result)
    
    # 如果有告警且启用了通知
    if args.notify and (result["summary"]["warning"] > 0 or result["summary"]["error"] > 0):
        send_notification(result)
    
    # 返回退出码
    if result["summary"]["error"] > 0:
        sys.exit(1)
    elif result["summary"]["warning"] > 0:
        sys.exit(2)
    else:
        sys.exit(0)


def print_data_health_report(result: dict):
    """打印数据健康报告"""
    print("=" * 60)
    print(f"📊 数据健康检查报告")
    print(f"⏰ 检查时间: {result['check_time']}")
    print("=" * 60)
    
    # 打印各检查项
    for check in result["checks"]:
        item = check["item"]
        status = check["status"]
        message = check["message"]
        
        status_icon = {
            "ok": "✅",
            "warning": "⚠️",
            "error": "❌"
        }.get(status, "❓")
        
        print(f"\n{status_icon} {item.upper()}: {message}")
        
        if check.get("details"):
            for key, value in check["details"].items():
                print(f"   └─ {key}: {value}")
    
    # 打印汇总
    print("\n" + "=" * 60)
    summary = result["summary"]
    print(f"📈 检查汇总: OK={summary['ok']} | WARNING={summary['warning']} | ERROR={summary['error']}")
    
    if summary["error"] > 0:
        print("❌ 存在错误，请检查数据！")
    elif summary["warning"] > 0:
        print("⚠️ 存在警告，请关注！")
    else:
        print("✅ 所有检查通过！")
    
    print("=" * 60)


def send_notification(result: dict):
    """发送告警通知"""
    try:
        # 构造通知消息
        message = f"🔔 数据健康检查告警\n\n"
        message += f"检查时间: {result['check_time']}\n\n"
        
        # 添加问题项
        problem_items = []
        for check in result["checks"]:
            if check["status"] != "ok":
                problem_items.append(f"• {check['item']}: {check['message']}")
        
        if problem_items:
            message += "问题列表:\n" + "\n".join(problem_items) + "\n\n"
        
        # 添加汇总
        summary = result["summary"]
        message += f"汇总: OK={summary['ok']} | WARNING={summary['warning']} | ERROR={summary['error']}"
        
        # 调用通知脚本
        import subprocess
        subprocess.run([
            "python3",
            os.path.join(project_root, "scripts/operations/send_notification.py"),
            "--message", message
        ])
        
        print("✅ 告警通知已发送")
        
    except Exception as e:
        print(f"❌ 发送通知失败: {e}")


if __name__ == "__main__":
    main()
