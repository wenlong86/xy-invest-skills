#!/usr/bin/env python3
"""
推送早报到飞书
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openclaw_runtime import message

def push_to_feishu(report_file):
    """推送到飞书"""
    # 读取报告内容
    with open(report_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 飞书用户ID
    feishu_user_id = "ou_a7d1e52b643b102eef5631b217fbf459"
    
    # 推送到飞书
    result = message(
        action="send",
        channel="feishu",
        target=f"user:{feishu_user_id}",
        message=content
    )
    
    print(f"推送结果: {result}")
    return result

if __name__ == "__main__":
    if len(sys.argv) > 1:
        report_file = sys.argv[1]
    else:
        # 默认使用pushed目录下最新的早报
        report_file = "/root/.openclaw/workspace/skills/xy-investment-brain/pushed/daily_20260512_0800.txt.pushed"
    
    if not os.path.exists(report_file):
        print(f"错误: 文件不存在 {report_file}")
        sys.exit(1)
    
    push_to_feishu(report_file)
