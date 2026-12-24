#!/usr/bin/env python3
"""测试多渠道推送"""

import subprocess

# 推送目标配置
PUSH_TARGETS = {
    "qclaw": "qclaw:8E53CE46FB6385E71433D8D0C4CD52BF",  # QClaw私聊
    "qq": "qqbot:c2c:8E53CE46FB6385E71433D8D0C4CD52BF",  # QQ私聊
}

def test_push():
    """测试推送到所有渠道"""
    content = f"测试多渠道推送 - 修复后测试"
    
    print(f"配置的渠道数量: {len(PUSH_TARGETS)}")
    print(f"渠道列表: {list(PUSH_TARGETS.keys())}")
    
    for channel, target in PUSH_TARGETS.items():
        print(f"\n推送到 {channel}...")
        print(f"目标: {target}")
        
        cmd = [
            "openclaw", "message", "send",
            "--channel", channel,
            "--target", target,
            "--message", content
        ]
        
        print(f"命令: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print(f"✅ {channel} 推送成功")
        else:
            print(f"❌ {channel} 推送失败: {result.stderr}")

if __name__ == "__main__":
    test_push()
