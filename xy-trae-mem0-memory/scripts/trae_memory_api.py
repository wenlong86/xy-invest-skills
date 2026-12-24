#!/usr/bin/env python3
"""
Trae Memory API - 本地记忆系统接口
用于 Trae 永久规则自动调用
"""

import json
from typing import List, Dict, Any, Optional

# 导入核心模块
from mem0_core import get_core
from mem0_config import DEFAULT_SEARCH_LIMIT, USER_ID


def query_related_memory(query: str, limit: int = DEFAULT_SEARCH_LIMIT) -> str:
    """
    查询相关记忆

    Args:
        query: 用户问题
        limit: 返回记忆数量，默认3

    Returns:
        JSON格式字符串，包含相关记忆
    """
    if not query:
        return json.dumps({"status": "ok", "memories": [], "message": "空查询"})

    core = get_core()
    memories = core.search_memories(query, limit)

    if not memories:
        return json.dumps({
            "status": "ok",
            "memories": [],
            "message": f"未找到与 '{query}' 相关的记忆"
        })

    # 构建返回结果
    result = {
        "status": "ok",
        "query": query,
        "count": len(memories),
        "memories": [
            {
                "id": m["id"],
                "content": m["content"],
                "created_at": m["created_at"]
            }
            for m in memories
        ]
    }

    return json.dumps(result, ensure_ascii=False, indent=2)


def save_long_memory(content: str, metadata: dict = None) -> str:
    """
    保存长期记忆

    Args:
        content: 精简总结文本
        metadata: 元数据（可选）

    Returns:
        JSON格式字符串，包含保存结果
    """
    if not content or not content.strip():
        return json.dumps({"status": "error", "message": "记忆内容不能为空"})

    core = get_core()
    memory = core.add_memory(content.strip(), metadata)

    return json.dumps({
        "status": "ok",
        "message": "记忆已保存",
        "memory": {
            "id": memory["id"],
            "content": memory["content"],
            "created_at": memory["created_at"]
        }
    }, ensure_ascii=False, indent=2)


def get_all_memories() -> str:
    """
    获取所有记忆（调试用）

    Returns:
        JSON格式字符串，包含所有记忆
    """
    core = get_core()
    memories = core.get_all_memories()

    return json.dumps({
        "status": "ok",
        "count": len(memories),
        "memories": memories
    }, ensure_ascii=False, indent=2)


def delete_memory(memory_id: str) -> str:
    """
    删除指定记忆

    Args:
        memory_id: 记忆ID

    Returns:
        JSON格式字符串，包含删除结果
    """
    core = get_core()
    success = core.delete_memory(memory_id)

    if success:
        return json.dumps({"status": "ok", "message": f"记忆 {memory_id} 已删除"})
    else:
        return json.dumps({"status": "error", "message": f"未找到记忆 {memory_id}"})


# ========== CLI 接口 ==========

if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Trae Memory API - 本地记忆系统")
    parser.add_argument("action", choices=["query", "save", "list", "delete"],
                        help="操作类型")
    parser.add_argument("--text", help="查询或保存的文本")
    parser.add_argument("--limit", type=int, default=3,
                        help="查询返回数量限制")
    parser.add_argument("--id", help="要删除的记忆ID")

    args = parser.parse_args()

    try:
        if args.action == "query":
            text = args.text or input("请输入查询内容: ")
            print(query_related_memory(text, args.limit))

        elif args.action == "save":
            if not args.text:
                print("错误: --text 参数不能为空")
                sys.exit(1)
            print(save_long_memory(args.text))

        elif args.action == "list":
            print(get_all_memories())

        elif args.action == "delete":
            if not args.id:
                print("错误: --id 参数不能为空")
                sys.exit(1)
            print(delete_memory(args.id))

    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))
        sys.exit(1)
