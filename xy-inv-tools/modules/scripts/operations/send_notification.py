#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立的通知发送脚本 - 用于定时任务环境
使用OpenClaw命令行工具发送通知
"""

import sys
import os
import subprocess
from datetime import datetime

def log(msg, level="INFO"):
    """记录日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] [{level}] {msg}"
    print(log_msg, flush=True)

def send_notification(message):
    """发送通知到所有渠道"""
    
    log(f"📤 发送通知: {message}")
    
    SKILL_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    # 推送目标配置
    # 格式: {渠道名称: 目标地址}
    # 注意：target 不需要渠道前缀，OpenClaw 会根据 channel 自动处理
    PUSH_TARGETS = {
        "qclaw": "387916045",  # QClaw私聊（向阳）
        "qqbot": "c2c:8E53CE46FB6385E71433D8D0C4CD52BF",  # QQ私聊
        "feishu": "ou_a7d1e52b643b102eef5631b217fbf459",  # 飞书私聊
    }
    
    success_count = 0
    failed_count = 0
    
    for channel, target in PUSH_TARGETS.items():
        try:
            log(f"尝试发送到 {channel} 渠道...")
            
            # 使用 OpenClaw 命令行工具发送消息
            cmd = [
                "/root/.local/share/pnpm/openclaw", "message", "send",
                "--channel", channel,
                "--target", target,
                "--message", message
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                log(f"✅ {channel} 通知发送成功")
                success_count += 1
            else:
                log(f"❌ {channel} 通知发送失败: {result.stderr}")
                failed_count += 1
                
        except Exception as e:
            log(f"❌ {channel} 通知发送异常: {e}")
            failed_count += 1
    
    log(f"📊 通知发送结果: 成功 {success_count} 个, 失败 {failed_count} 个")
    return success_count > 0

if __name__ == "__main__":
    if len(sys.argv) > 1:
        message = sys.argv[1]
        success = send_notification(message)
        sys.exit(0 if success else 1)
    else:
        print("用法: python send_notification.py \"通知内容\"")
        print("示例: python send_notification.py \"任务执行完成，共3个任务成功\"")
        sys.exit(1)
