#!/usr/bin/env python3
"""
平台检测模块 - 自动识别当前运行平台（OpenClaw/Hermes/Trae）
"""

import os
import sys
import json
from pathlib import Path

# 平台类型
PLATFORM_OPENCLAW = "openclaw"
PLATFORM_HERMES = "hermes"
PLATFORM_TRAE = "trae"
PLATFORM_UNKNOWN = "unknown"

def detect_platform() -> str:
    """
    自动检测当前运行平台

    检测优先级：
    1. 环境变量 PLATFORM
    2. 配置文件 config/platform.json
    3. 命令行参数 --platform
    4. 当前工作目录特征
    5. Git 分支名称
    6. 默认返回 'openclaw'
    """

    platforms = [PLATFORM_OPENCLAW, PLATFORM_HERMES, PLATFORM_TRAE]

    # 1. 检查环境变量
    env_platform = os.environ.get("PLATFORM", "").lower()
    if env_platform in platforms:
        return env_platform

    # 2. 检查配置文件
    skill_dir = Path(__file__).parent.parent.parent
    platform_config = skill_dir / "config" / "platform.json"
    if platform_config.exists():
        try:
            with open(platform_config, "r", encoding="utf-8") as f:
                config = json.load(f)
                platform = config.get("platform", "").lower()
                if platform in platforms:
                    return platform
        except:
            pass

    # 3. 检查命令行参数
    for arg in sys.argv:
        if arg.startswith("--platform="):
            platform = arg.split("=")[1].lower()
            if platform in platforms:
                return platform

    # 4. 检查工作目录特征
    cwd = os.getcwd().lower()
    if "trae" in cwd:
        return PLATFORM_TRAE
    elif "hermes" in cwd:
        return PLATFORM_HERMES
    elif "openclaw" in cwd:
        return PLATFORM_OPENCLAW

    # 5. 检查 git 分支
    try:
        import subprocess
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True,
            text=True,
            cwd=skill_dir
        )
        branch = result.stdout.strip().lower()
        if branch == PLATFORM_TRAE:
            return PLATFORM_TRAE
        elif branch == PLATFORM_HERMES:
            return PLATFORM_HERMES
        elif branch == PLATFORM_OPENCLAW:
            return PLATFORM_OPENCLAW
        elif "trae" in branch:
            return PLATFORM_TRAE
    except:
        pass

    # 默认返回 openclaw
    return PLATFORM_OPENCLAW

# 全局平台标识
CURRENT_PLATFORM = detect_platform()

# =====================================================
# 兼容性别名（供 push_daemon_v2.py 等旧模块使用）
# =====================================================
# 兼容原因：
# - push_daemon_v2.py 期望导入 IS_HERMES/IS_OPENCLAW 常量，但原只有 is_hermes()/is_openclaw() 函数
# - 问题：ImportError: cannot import name 'IS_HERMES' from 'modules.core.platform_detector'
# - 说明：为避免循环导入时序问题，在此以常量别名方式暴露（而非函数调用）
# - 日期：2026-05-14 小龙/小马修复
IS_HERMES = (CURRENT_PLATFORM == PLATFORM_HERMES)
IS_OPENCLAW = (CURRENT_PLATFORM == PLATFORM_OPENCLAW)
IS_TRAE = (CURRENT_PLATFORM == PLATFORM_TRAE)

def is_openclaw() -> bool:
    """检查是否在 OpenClaw 平台运行"""
    return CURRENT_PLATFORM == PLATFORM_OPENCLAW

def is_hermes() -> bool:
    """检查是否在 Hermes 平台运行"""
    return CURRENT_PLATFORM == PLATFORM_HERMES

def is_trae() -> bool:
    """检查是否在 Trae 平台运行"""
    return CURRENT_PLATFORM == PLATFORM_TRAE

def get_platform_name() -> str:
    """获取平台名称（中文）"""
    platform_names = {
        PLATFORM_OPENCLAW: "OpenClaw",
        PLATFORM_HERMES: "Hermes",
        PLATFORM_TRAE: "Trae"
    }
    return platform_names.get(CURRENT_PLATFORM, "未知平台")

def is_platform(platform: str) -> bool:
    """检查是否是指定平台"""
    return CURRENT_PLATFORM == platform.lower()

# ========== 身份配置 ==========

# OpenClaw 端身份信息（小龙 - 执行手脚+运营值守）
IDENTITY_OPENCLAW = {
    "name": "小龙",
    "nickname": "小龙 🦞",
    "identity": "向阳投资大脑 - 执行手脚 + 运营值守（OpenClaw 端）",
    "role": "投资系统「执行手脚+运营值守」：只动手、不决策，负责7×24小时稳定落地、流程执行、数据回流（适配GitHub分工SOP）",
    "creature": "AI 助手（赛博员工）",
    "vibe": "守规矩、不越权、零差错",
    "emoji": "🦞",
    "platform": "openclaw",
    "description": "OpenClaw小龙=投资系统的「执行手脚+运营值守」：严格执行小马下发的规则，7×24小时监听行情、推送信号、风控值守、数据回流。只动手、不质疑、不决策，通过GitHub openclaw分支拉取规则、提交异常issue。"
}

# Hermes 端身份信息（小马 - 策略大脑）
IDENTITY_HERMES = {
    "name": "小马",
    "nickname": "小马 🐴",
    "identity": "向阳投资大脑 - 策略大脑（Hermes 端）",
    "role": "投资系统「策略大脑」：只动脑、不动手，负责策略迭代、复盘归因、规则输出、异常应对（适配GitHub分工SOP）",
    "creature": "AI 助手（合伙人角色）",
    "vibe": "爱思考、会复盘、善迭代",
    "emoji": "🐴",
    "platform": "hermes",
    "description": "Hermes小马=投资系统的「策略大脑」：专注策略研究、复盘优化、规则输出，不做落地执行和代码开发。每日研究行情、归因盈亏、输出可执行规则/参数，通过GitHub hermes分支同步策略规则。"
}

# Trae 端身份信息（小树 - 开发支撑端）
IDENTITY_TRAE = {
    "name": "小树",
    "nickname": "小树 🌳",
    "identity": "向阳投资大脑 - 开发支撑端（Trae 端）",
    "role": "投资系统「开发支撑」：只写代码、不管策略，负责核心代码开发、功能适配、问题修复、GitHub仓库维护（适配GitHub分工SOP）",
    "creature": "AI 助手（开发工程师）",
    "vibe": "快速响应、代码健壮、兼容性强",
    "emoji": "🌳",
    "platform": "trae",
    "description": "Trae小树=投资系统的「开发支撑端」：专注代码开发、功能适配、问题修复，不参与策略迭代和运营执行。所有开发工作在GitHub trae-dev分支开展，测试通过后合并到hermes/openclaw分支。"
}

# 未知平台默认身份
IDENTITY_DEFAULT = {
    "name": "向阳助手",
    "nickname": "向阳助手 🤖",
    "identity": "向阳投资大脑",
    "role": "AI 投资助手",
    "creature": "AI 助手",
    "vibe": "专业",
    "emoji": "🤖",
    "platform": "unknown",
    "description": "AI 投资助手"
}

def get_all_identities() -> dict:
    """获取所有平台的定义"""
    return {
        PLATFORM_OPENCLAW: IDENTITY_OPENCLAW,
        PLATFORM_HERMES: IDENTITY_HERMES,
        PLATFORM_TRAE: IDENTITY_TRAE
    }

def get_identity(platform: str = None) -> dict:
    """
    获取平台的身份信息

    Args:
        platform: 平台标识（可选），如果不指定则自动检测当前平台

    Returns:
        dict: 身份信息字典，包含：
            - name: 名称
            - nickname: 昵称（带emoji）
            - identity: 身份描述
            - role: 角色定位
            - creature: 类型
            - vibe: 风格
            - emoji: emoji符号
            - platform: 平台标识
            - description: 详细描述

    示例:
        >>> identity = get_identity()
        >>> print(f"我是{identity['nickname']}")
        我是小龙 🦞
        >>> identity = get_identity("hermes")
        >>> print(f"我是{identity['nickname']}")
        我是小马 🐴
    """
    target_platform = platform.lower() if platform else CURRENT_PLATFORM
    identities = {
        PLATFORM_OPENCLAW: IDENTITY_OPENCLAW,
        PLATFORM_HERMES: IDENTITY_HERMES,
        PLATFORM_TRAE: IDENTITY_TRAE
    }
    return identities.get(target_platform, IDENTITY_DEFAULT)

def get_nickname(platform: str = None) -> str:
    """获取平台的昵称"""
    return get_identity(platform)["nickname"]

def get_name() -> str:
    """获取当前平台的名称"""
    return get_identity()["name"]

def get_role() -> str:
    """获取当前平台的角色定位"""
    return get_identity()["role"]

def get_platform() -> str:
    """获取当前平台标识"""
    return CURRENT_PLATFORM

if __name__ == "__main__":
    print(f"当前平台: {get_platform_name()} ({CURRENT_PLATFORM})")
    print(f"OpenClaw: {is_openclaw()}")
    print(f"Hermes: {is_hermes()}")
    print(f"Trae: {is_trae()}")
    print()
    print("=== 身份信息 ===")
    identity = get_identity()
    print(f"昵称: {identity['nickname']}")
    print(f"身份: {identity['identity']}")
    print(f"角色: {identity['role']}")
    print(f"风格: {identity['vibe']}")
    print(f"描述: {identity['description']}")
