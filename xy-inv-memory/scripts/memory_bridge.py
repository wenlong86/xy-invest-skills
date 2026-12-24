#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: memory_bridge.py
# CREATED_AT: 2026-07-04
# AUTHOR: 小树
# DESC: capillary-memory 调用封装层，统一入口
# DEPENDS: SCENE-006 (ISSUE-105)
# USAGE:
#   export CAPILLARY_REPO=/path/to/capillary-memory
#   python -c "from memory_bridge import MemoryBridge; mb = MemoryBridge(); mb.remember('M1', 'M1在2026年3月触顶后回落...'); print(mb.recall('M1'))"
# ========================================

"""
capillary-memory 调用封装层

功能：
1. 统一管理 MemorySystem 实例（单例模式，避免重复连接）
2. 自动注入路径配置（capillary-memory 仓库路径，从环境变量读取）
3. 封装 remember / recall / auto_extract / consolidate 四大接口
4. 支持 session_group 隔离（不同角色用不同 session_id）
5. 修正 API 参数名（context vs content，session_id vs session_group）

为什么需要这层封装：
- MemorySystem 每次 import 都要设 PYTHONPATH，很麻烦
- session_id 需要统一管理，避免各角色冲突
- 统一错误处理和日志
- 未来如果换底层实现，只需要改这里
"""

import os
import sys
import json
import uuid
import argparse
from typing import Optional, List, Dict, Any

# ===== 路径配置（相对于脚本自身位置，自动适配各角色环境）=====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)  # skills/xy-inv-memory/

# capillary-memory 仓库路径
# 优先级：环境变量 > 自动检测常见位置
# 自动检测列表（按优先级排列）
_AUTO_DETECT_PATHS = [
    os.path.expanduser("~/capillary-memory"),
    "/tmp/capillary-memory",
    "/root/capillary-memory",
    os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), "capillary-memory"),
]

CAPILLARY_REPO = os.environ.get("CAPILLARY_REPO")
if not CAPILLARY_REPO or not os.path.exists(CAPILLARY_REPO):
    for path in _AUTO_DETECT_PATHS:
        if os.path.exists(path):
            CAPILLARY_REPO = path
            break
    if not CAPILLARY_REPO or not os.path.exists(CAPILLARY_REPO):
        CAPILLARY_REPO = _AUTO_DETECT_PATHS[0]  # 默认第一个

# 把 capillary-memory 加入 Python 路径
if CAPILLARY_REPO not in sys.path:
    sys.path.insert(0, CAPILLARY_REPO)

# 加载配置文件
MEMORY_CONFIG_PATH = os.path.join(SKILL_ROOT, "config", "memory_config.json")
CONFIG = {}
if os.path.exists(MEMORY_CONFIG_PATH):
    try:
        with open(MEMORY_CONFIG_PATH, "r", encoding="utf-8") as f:
            CONFIG = json.load(f)
    except Exception:
        pass

# ===== 导入 capillary-memory 核心 ======
try:
    from core.memory import MemorySystem
except ImportError as e:
    raise ImportError(
        f"❌ 无法导入 capillary-memory: {e}\n"
        f"请确认已安装：git clone https://github.com/ni520/capillary-memory.git {CAPILLARY_REPO}\n"
        f"并设置环境变量：export CAPILLARY_REPO={CAPILLARY_REPO}"
    )


def _get_session_id(session_group: str) -> str:
    """生成固定的角色 session_id（同一角色每次运行用同一个 session_id）"""
    # 用 session_group 名字生成固定 UUID，保证一致性
    return f"sess_{session_group}"


class MemoryBridge:
    """
    capillary-memory 统一调用入口

    使用方式：
        # 先设置环境变量
        export CAPILLARY_REPO=/path/to/capillary-memory

        from memory_bridge import MemoryBridge

        mb = MemoryBridge(session_group="openclaw")  # 小龙
        mb = MemoryBridge(session_group="hermes")   # 小马

        # 记忆单个标签
        mb.remember("M1", content="M1在2026年3月触顶后回落...", importance=0.9)

        # 从文本自动提取标签并记忆
        mb.remember_auto("M1高位回落，PPI回升至3.9%，央行降息预期升温")

        # 召回
        result = mb.recall("M1")
        for r in result.get("results", []):
            print(r["tag"], r.get("context",""))

        # 列出所有标签
        tags = mb.list_tags()

        # 记忆 consolidation（透明度衰减/遗忘）
        mb.consolidate()
    """

    _instance: Optional["MemoryBridge"] = None
    _memory_system: Optional[MemorySystem] = None

    def __init__(
        self,
        session_group: str = "default",
        capillary_repo: Optional[str] = None,
    ):
        """
        初始化 MemoryBridge

        Args:
            session_group: 记忆命名空间，用于隔离不同角色。
                          openclaw / hermes / xiaoshu
            capillary_repo: capillary-memory 仓库路径，
                          默认从环境变量 CAPILLARY_REPO 读取
        """
        self.session_group = session_group
        self.session_id = _get_session_id(session_group)

        # 允许运行时覆盖 repo 路径
        repo = capillary_repo or CAPILLARY_REPO
        if repo not in sys.path:
            sys.path.insert(0, repo)

        self._init_memory_system()

    def _init_memory_system(self):
        """初始化 MemorySystem 单例"""
        if MemoryBridge._memory_system is None:
            MemoryBridge._memory_system = MemorySystem()
        self.ms = MemoryBridge._memory_system
        # 设置 session_id
        self.ms.set_session_group(self.session_id)

    # ===== 核心接口 =====

    def remember(
        self,
        tag: str,
        content: str,
        importance: float = 0.5,
        mem_type: str = "fact",
        category: str = None,
    ) -> dict:
        """
        记忆单个标签（v3.0 新增 category 支持）

        Args:
            tag: 标签名（如 "M1" 或 "M1高位回落"）
            content: 标签对应的内容/描述
            importance: 重要性 0.0~1.0，影响透明度和遗忘速度
            mem_type: 记忆类型，fact=事实 / inference=推断
            category: 分类标签（投资业务/能力建设/用户偏好/专项进展），
                     None 表示自动检测

        Returns:
            dict: 包含 status / tag_id / session_id / category
        """
        try:
            # v3.0 迭代：自动检测或接受 category，编码进 context 前缀
            from category_manager import detect_category, encode_context
            if category is None:
                category = detect_category(tag, content)
            encoded_content = encode_context(content, category)

            result = self.ms.remember_tag(
                tag=tag,
                context=encoded_content,  # 编码后写入
                importance=importance,
                session_id=self.session_id,
                source=mem_type,
            )
            return {
                "status": "ok",
                "tag": tag,
                "tag_id": result.get("tag_id"),
                "session_id": self.session_id,
                "importance": importance,
                "category": category,  # 新增返回字段
            }
        except Exception as e:
            return {
                "status": "error",
                "tag": tag,
                "error": str(e),
            }

    def remember_auto(self, text: str, importance: float = 0.5) -> dict:
        """
        从文本自动提取标签并记忆（投研词库版）

        使用 tag_extractor.py 的投研关键词库 + 场景推理链匹配，
        再对每个提取到的标签写入 capillary-memory。

        Args:
            text: 投研文本（如 "M1高位回落，PPI回升至3.9%"）
            importance: 默认重要性

        Returns:
            dict: 包含 extracted 标签列表（已写入记忆）
        """
        try:
            # Step 1: 用 tag_extractor 提取标签（投研词库）
            extracted = []
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location(
                    "tag_extractor",
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "tag_extractor.py")
                )
                te_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(te_mod)
                tag_result = te_mod.extract_tags(text)
                tags = tag_result.get("tags", [])
                scenes = tag_result.get("scenes", [])
            except Exception:
                # 降级：用 capillary 内置 auto_extract
                result = self.ms.auto_extract(text=text)
                return {
                    "status": "ok",
                    "extracted": result.get("extracted", []),
                    "session_id": self.session_id,
                    "fallback": True,
                }

            # Step 2: 对每个标签写入 capillary-memory
            for tag_info in tags:
                tag_name = tag_info.get("tag", "")
                if not tag_name:
                    continue
                content = f"{tag_name}（来源：{tag_info.get('category','')}标签提取）"
                self.ms.remember_tag(
                    tag=tag_name,
                    context=content,
                    importance=importance,
                    session_id=self.session_id,
                    source="fact",
                )
                extracted.append({
                    "status": "记住啦",
                    "tag": tag_name,
                    "source": tag_info.get("source", "keyword"),
                    "category": tag_info.get("category", ""),
                })

            # Step 3: 补充场景推理链标签
            for scene in scenes:
                keyword = scene.get("keyword", "")
                if not keyword:
                    continue
                # 检查是否已提取过
                if any(e["tag"] == keyword for e in extracted):
                    continue
                content = f"{keyword} | forward:{scene.get('forward','')} | backward:{scene.get('backward','')} | 情绪:{scene.get('emotion','')}"
                self.ms.remember_tag(
                    tag=keyword,
                    context=content,
                    importance=scene.get("importance", importance),
                    session_id=self.session_id,
                    source="scene",
                )
                extracted.append({
                    "status": "记住啦",
                    "tag": keyword,
                    "source": "scene",
                    "category": scene.get("category", ""),
                    "forward": scene.get("forward", ""),
                    "backward": scene.get("backward", ""),
                    "emotion": scene.get("emotion", ""),
                })

            return {
                "status": "ok",
                "extracted": extracted,
                "session_id": self.session_id,
                "total_extracted": len(extracted),
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
            }

    def recall(self, keyword: str) -> dict:
        """
        召回标签

        Args:
            keyword: 搜索关键词

        Returns:
            dict: 包含 results（facts / inferences / L2）
        """
        try:
            result = self.ms.recall(keyword=keyword)
            return {
                "status": "ok",
                "keyword": keyword,
                "results": result.get("results", {}),
                "total": result.get("total", 0),
                "message": result.get("message", ""),
                "session_id": self.session_id,
            }
        except Exception as e:
            return {
                "status": "error",
                "keyword": keyword,
                "error": str(e),
            }

    def recall_by_category(self, category: str, keyword: str = None, limit: int = 10) -> dict:
        """
        按 category 召回记忆（v3.0 新增）

        Args:
            category: 分类名（投资业务/能力建设/用户偏好/专项进展）
            keyword: 可选，附加关键词过滤（如果提供，会先 recall 再过滤）
            limit: 返回数量

        Returns:
            dict: 包含 filtered_facts（按 category 过滤的事实）
        """
        try:
            # Step 1: 先 recall 关键词（如果提供了）
            if keyword:
                raw = self.ms.recall(keyword=keyword)
                facts = raw.get("results", {}).get("facts", [])
            else:
                # 不提供关键词 → 列出当前 session 全部 facts
                all_tags = self.ms.list_tags().get("tags", [])
                facts = [{"tag": t.get("tag"), "context": t.get("context"),
                          "importance": t.get("importance"),
                          "confidence": t.get("confidence"),
                          "session_group": t.get("session_group")}
                         for t in all_tags]

            # Step 2: 按 category 过滤（解析 context 前缀）
            from category_manager import decode_category, CATEGORIES
            cat_prefix = f"[CAT:{category}]"
            cat_facts = []
            for f in facts:
                ctx = f.get("context", "") or ""
                if ctx.startswith(cat_prefix):
                    # 去掉前缀，露出原始 context
                    raw_ctx = ctx[len(cat_prefix):].lstrip()
                    f_copy = dict(f)
                    f_copy["context"] = raw_ctx
                    f_copy["detected_category"] = category
                    cat_facts.append(f_copy)

            return {
                "status": "ok",
                "category": category,
                "keyword": keyword,
                "count": len(cat_facts),
                "facts": cat_facts[:limit],
                "categories_available": list(CATEGORIES.keys()),
            }
        except Exception as e:
            import traceback
            return {
                "status": "error",
                "category": category,
                "error": str(e),
                "trace": traceback.format_exc()[-300:],
            }

    def consolidate(self) -> dict:
        """
        记忆 consolidation（透明度衰减/遗忘机制）
        """
        try:
            result = self.ms.auto_forget()
            return {
                "status": "ok",
                "result": result,
                "session_id": self.session_id,
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
            }

    def list_tags(self) -> dict:
        """
        列出当前 session_id 下的所有标签

        Returns:
            dict: 包含 tags 列表
        """
        try:
            raw = self.ms.list_tags()
            all_tags = raw.get("tags", [])
            
            my_tags = []
            for t in all_tags:
                sg = t.get("session_group", "")
                if isinstance(sg, list):
                    if self.session_group in sg or self.session_id in sg:
                        my_tags.append(t)
                elif isinstance(sg, dict):
                    if self.session_group in str(sg.values()) or self.session_id in str(sg.values()):
                        my_tags.append(t)
                elif isinstance(sg, str):
                    if self.session_group in sg or self.session_id in sg:
                        my_tags.append(t)
            
            if not my_tags:
                my_tags = all_tags
            
            return {
                "status": "ok",
                "tags": my_tags,
                "total": len(my_tags),
                "all_total": len(all_tags),
                "note": "capillary 单用户设计，list_tags 返回全部；recall 按 keyword 搜索，不受影响",
                "session_id": self.session_id,
                "session_group": self.session_group,
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
            }

    # ===== 工具方法 =====

    def health_check(self) -> dict:
        """健康检查"""
        try:
            raw = self.ms.list_tags()
            all_tags = raw.get("tags", [])
            my_tags = [
                t for t in all_tags
                if self.session_group in t.get("session_group", "")
                or self.session_id in t.get("session_group", "")
            ]
            return {
                "status": "ok",
                "capillary_memory": "connected",
                "session_id": self.session_id,
                "session_group": self.session_group,
                "my_tags_count": len(my_tags) if my_tags else len(all_tags),
                "total_tags": len(all_tags),
                "capillary_repo": CAPILLARY_REPO,
            }
        except Exception as e:
            return {
                "status": "error",
                "capillary_memory": "disconnected",
                "error": str(e),
            }


# ===== 命令行接口 =====

def main():
    parser = argparse.ArgumentParser(
        description="capillary-memory 调用封装层命令行工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 健康检查
  python memory_bridge.py --action health --session_group openclaw

  # 记忆标签
  python memory_bridge.py --action remember --tag M1 --content "M1在2026年3月触顶后回落" --importance 0.9

  # 召回标签
  python memory_bridge.py --action recall --tag M1

  # 从文本自动提取并记忆
  python memory_bridge.py --action remember_auto --text "M1高位回落，PPI回升至3.9%"

  # 列出所有标签
  python memory_bridge.py --action list

  # 触发遗忘（consolidation）
  python memory_bridge.py --action consolidate
        """
    )
    parser.add_argument("--action", "-a", required=True,
                       choices=["remember", "recall", "recall_by_category", "remember_auto",
                                "consolidate", "list", "health"],
                       help="操作类型")
    parser.add_argument("--tag", "-t", type=str, help="标签名")
    parser.add_argument("--content", "-c", type=str, help="记忆内容")
    parser.add_argument("--text", type=str, help="用于 remember_auto 的文本")
    parser.add_argument("--importance", type=float, default=0.5, help="重要性 0.0~1.0")
    parser.add_argument("--session_group", "-s", default="default",
                       help="session_group 命名空间（openclaw/hermes/xiaoshu）")
    parser.add_argument("--category", "-C", type=str, default=None,
                       help="分类标签（投资业务/能力建设/用户偏好/专项进展）")
    parser.add_argument("--capillary_repo", type=str, default=None,
                       help="capillary-memory 仓库路径（默认从环境变量 CAPILLARY_REPO 读取）")
    parser.add_argument("--json", "-j", action="store_true", help="输出 JSON")

    args = parser.parse_args()

    mb = MemoryBridge(
        session_group=args.session_group,
        capillary_repo=args.capillary_repo,
    )

    if args.action == "health":
        result = mb.health_check()
    elif args.action == "remember":
        if not args.tag or not args.content:
            print("❌ remember 需要 --tag 和 --content", file=sys.stderr)
            sys.exit(1)
        result = mb.remember(args.tag, args.content, importance=args.importance, category=args.category)
    elif args.action == "recall":
        if not args.tag:
            print("❌ recall 需要 --tag", file=sys.stderr)
            sys.exit(1)
        result = mb.recall(args.tag)
    elif args.action == "recall_by_category":
        if not args.category:
            print("❌ recall_by_category 需要 --category", file=sys.stderr)
            sys.exit(1)
        result = mb.recall_by_category(args.category, keyword=args.tag)
    elif args.action == "remember_auto":
        if not args.text:
            print("❌ remember_auto 需要 --text", file=sys.stderr)
            sys.exit(1)
        result = mb.remember_auto(args.text, importance=args.importance)
    elif args.action == "consolidate":
        result = mb.consolidate()
    elif args.action == "list":
        result = mb.list_tags()
    else:
        result = {"status": "error", "message": f"未知操作: {args.action}"}

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))

    sys.exit(0 if result.get("status") == "ok" else 1)


if __name__ == "__main__":
    main()
