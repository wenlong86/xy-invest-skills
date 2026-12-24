#!/usr/bin/env python3
"""
向阳投资大脑 - GitHub健康检测脚本

功能：
- 检测GitHub各端点可达性
- 测量响应时间
- 判断健康状态并记录日志

用法：
python3 scripts/network/github_health_check.py

定时任务配置：
*/15 * * * * cd /root/.openclaw/workspace/skills/xy-investment-brain && python3 scripts/network/github_health_check.py >> logs/github_health.log 2>&1
"""

import socket
import time
import json
from datetime import datetime
from typing import Dict, Tuple

# GitHub各端点配置
GITHUB_ENDPOINTS = [
    ("github.com", 443, "GitHub主站"),
    ("api.github.com", 443, "GitHub API"),
    ("raw.githubusercontent.com", 443, "GitHub Raw文件"),
    ("gist.github.com", 443, "GitHub Gist"),
]

# 超时配置（秒）
CONNECT_TIMEOUT = 5
READ_TIMEOUT = 10

# 镜像配置
GITHUB_MIRRORS = [
    "https://gh-proxy.com/",
    "https://gh.llkk.cc/",
    "https://mirror.ghproxy.com/",
]

# 健康阈值
HEALTH_THRESHOLD = {
    "excellent": 0.5,   # <500ms 优秀
    "good": 1.0,        # <1s 良好
    "fair": 3.0,        # <3s 一般
    "poor": 5.0,        # <5s 较差
    "unreachable": None  # 超时不可达
}


def check_tcp_connection(host: str, port: int, timeout: int = CONNECT_TIMEOUT) -> Tuple[bool, float]:
    """检测TCP连接是否可达，返回(是否成功, 响应时间秒)"""
    start = time.time()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        elapsed = time.time() - start
        return (result == 0, elapsed)
    except Exception as e:
        elapsed = time.time() - start
        return (False, elapsed)


def check_http_connection(host: str, port: int = 443) -> Tuple[bool, float]:
    """检测HTTP连接（使用socket）"""
    return check_tcp_connection(host, port, CONNECT_TIMEOUT)


def get_health_status(response_time: float) -> str:
    """根据响应时间获取健康状态"""
    if response_time < HEALTH_THRESHOLD["excellent"]:
        return "excellent"
    elif response_time < HEALTH_THRESHOLD["good"]:
        return "good"
    elif response_time < HEALTH_THRESHOLD["fair"]:
        return "fair"
    elif response_time < HEALTH_THRESHOLD["poor"]:
        return "poor"
    else:
        return "unreachable"


def get_status_icon(status: str) -> str:
    """获取状态图标"""
    icons = {
        "excellent": "🟢",
        "good": "🟡",
        "fair": "🟠",
        "poor": "🔴",
        "unreachable": "⚫"
    }
    return icons.get(status, "❓")


def format_response_time(seconds: float) -> str:
    """格式化响应时间"""
    if seconds < 1:
        return f"{seconds*1000:.0f}ms"
    else:
        return f"{seconds:.2f}s"


def test_mirror(mirror_url: str) -> Tuple[bool, float]:
    """测试镜像是否可用"""
    import urllib.request
    test_url = mirror_url + "https://github.com"
    start = time.time()
    try:
        req = urllib.request.Request(test_url, method='HEAD')
        req.add_header('User-Agent', 'Mozilla/5.0')
        with urllib.request.urlopen(req, timeout=CONNECT_TIMEOUT) as response:
            elapsed = time.time() - start
            return (response.status == 200 or response.status == 301, elapsed)
    except:
        return (False, time.time() - start)


def main():
    """主函数"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results = {
        "timestamp": timestamp,
        "overall_status": "healthy",
        "endpoints": []
    }
    
    print(f"\n{'='*60}")
    print(f"🦞 GitHub健康检测 - {timestamp}")
    print(f"{'='*60}\n")
    
    all_healthy = True
    any_unreachable = False
    
    # 检测各端点
    print(f"{'端点':<35} {'状态':<12} {'响应时间':<10}")
    print("-" * 60)
    
    for host, port, name in GITHUB_ENDPOINTS:
        success, elapsed = check_tcp_connection(host, port)
        status = get_health_status(elapsed if success else 999)
        icon = get_status_icon(status)
        time_str = format_response_time(elapsed) if success else "超时"
        
        print(f"{name:<35} {icon} {status:<10} {time_str:<10}")
        
        endpoint_result = {
            "host": host,
            "port": port,
            "name": name,
            "reachable": success,
            "response_time": round(elapsed, 3),
            "status": status
        }
        results["endpoints"].append(endpoint_result)
        
        if not success:
            all_healthy = False
            any_unreachable = True
        elif status in ["poor", "unreachable"]:
            all_healthy = False
    
    print("-" * 60)
    
    # 测试镜像可用性
    print(f"\n{'镜像测速':<35} {'状态':<12} {'响应时间':<10}")
    print("-" * 60)
    
    best_mirror = None
    for mirror in GITHUB_MIRRORS:
        success, elapsed = test_mirror(mirror)
        status = "可用" if success else "不可用"
        icon = "🟢" if success else "⚫"
        time_str = format_response_time(elapsed) if success else "-"
        
        print(f"{mirror:<35} {icon} {status:<10} {time_str:<10}")
        
        if success and (best_mirror is None or elapsed < best_mirror[1]):
            best_mirror = (mirror, elapsed)
    
    print("-" * 60)
    
    # 汇总判断
    if all_healthy:
        overall = "🟢 健康"
        results["overall_status"] = "healthy"
    elif any_unreachable:
        overall = "🔴 不可达"
        results["overall_status"] = "unreachable"
    else:
        overall = "🟡 亚健康"
        results["overall_status"] = "degraded"
    
    print(f"\n总体状态: {overall}")
    
    if best_mirror:
        print(f"推荐镜像: {best_mirror[0]} (响应时间: {format_response_time(best_mirror[1])})")
        results["recommended_mirror"] = best_mirror[0]
    
    # 输出JSON格式日志
    log_file = "logs/github_health.log"
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(results, ensure_ascii=False) + "\n")
        print(f"\n日志已写入: {log_file}")
    except Exception as e:
        print(f"\n⚠️ 日志写入失败: {e}")
    
    print(f"\n{'='*60}")
    
    # 返回状态码
    return 0 if all_healthy else 1


if __name__ == "__main__":
    exit(main())