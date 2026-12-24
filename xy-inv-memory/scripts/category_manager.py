#!/usr/bin/env python3
"""
category_manager.py - 向阳投资大脑记忆分类体系
小马迭代改进 v3.0：在不破坏 capillary DB schema 的前提下，加 category 维度

原理：
- 通过 context 前缀编码 category（[CAT:xxx]）
- 通过 trigger_keywords 注入 category 关键字
- recall_by_category 按 category 过滤 L0 结果
"""
import os
import sys
import json
import re
from typing import Optional, List, Dict, Any

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

# 向阳投资大脑分类体系（对齐 SOUL.md 4大原则 + 投资业务）
CATEGORIES = {
    "投资业务": {
        "icon": "📈",
        "sub": ["宏观指标", "政策信号", "板块跟踪", "市场结构", "投研框架"],
        "forget_days": 90,
    },
    "能力建设": {
        "icon": "🛠️",
        "sub": ["团队铁律", "SOP规范", "ISSUE教训", "工具使用", "工作流"],
        "forget_days": 365,
    },
    "用户偏好": {
        "icon": "👤",
        "sub": ["向阳决策", "报告标准", "沟通偏好"],
        "forget_days": 180,
    },
    "专项进展": {
        "icon": "📋",
        "sub": ["PROJ-编号", "会议结论", "决议记录"],
        "forget_days": 60,
    },
}


def detect_category(tag: str, content: str) -> str:
    """基于 tag + content 自动判断 category"""
    text = (tag + " " + content).lower()

    # 优先级 1: 用户偏好（命中"向阳"+"决策/偏好/标准"）
    if any(k in text for k in ["向阳", "决策模式", "日报标准", "用户偏好"]):
        return "用户偏好"
    # 优先级 2: 能力建设（命中铁律/规范/ISSUE/工具/工作流）
    if any(k in text for k in ["git", "提交", "铁律", "规范", "sop", "issue",
                                "execute_code", "工作流", "cron", "记忆系统",
                                "破坏性变更", "沉淀", "spec", "rule"]):
        return "能力建设"
    # 优先级 3: 专项进展（PROJ-编号）
    if re.search(r"proj-\d{3}", text, re.IGNORECASE):
        return "专项进展"
    # 优先级 4: 投资业务（默认）
    return "投资业务"


def encode_context(content: str, category: str) -> str:
    """把 category 编码进 context 前缀（让 trigger_keywords 自动捕获）"""
    if content.startswith("[CAT:"):
        # 已经编码过，不重复
        return content
    return f"[CAT:{category}] {content}"


def decode_category(content: str) -> Optional[str]:
    """从 context 里解出 category"""
    m = re.match(r"^\[CAT:([^\]]+)\]", content)
    return m.group(1) if m else None


def list_categories() -> Dict:
    """列出所有 category 体系"""
    return CATEGORIES
