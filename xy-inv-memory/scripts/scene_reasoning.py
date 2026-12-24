#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: scene_reasoning.py
# CREATED_AT: 2026-07-04
# AUTHOR: 小树
# DESC: 投研场景推理链查询引擎，根据触发词返回联动逻辑
# USAGE: python scene_reasoning.py --keyword "M1高位回落"
# ========================================

"""
投研场景推理链引擎

功能：
1. 根据触发词精确匹配场景推理链
2. 支持 variants 模糊匹配（如"M1同比回落" → "M1高位回落"）
3. 支持模糊查询（部分匹配关键词）
4. 返回完整的 forward/backward/emotion/variants/forget_days

输出结构：
{
    "status": "ok",
    "keyword": "M1高位回落",
    "match_type": "exact",
    "scene": {
        "keyword": "M1高位回落",
        "forward": "企业活化资金意愿下降 → ...",
        "backward": "...",
        "emotion": "担忧",
        "variants": ["M1同比回落", ...],
        "importance": 0.95,
        "forget_days": 30,
        "category": "经济数据"
    }
}
"""

import os
import sys
import json
import argparse
from typing import Optional

# ===== 路径配置（相对于脚本自身位置，自动适配各角色环境）=====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)  # skills/xy-inv-memory/
REPO_ROOT = os.path.dirname(SKILL_ROOT)

SCENE_PACKS_PATH = os.path.join(
    SKILL_ROOT, 'data', 'shared', 'scene_packs', 'investment_scenes.json'
)

# ===== 全局缓存 ======
_scene_packs_cache = None


def load_scene_packs() -> dict:
    """加载场景推理链 JSON（带缓存）"""
    global _scene_packs_cache
    if _scene_packs_cache is None:
        if not os.path.exists(SCENE_PACKS_PATH):
            print(f"⚠️ 场景推理链文件不存在: {SCENE_PACKS_PATH}", file=sys.stderr)
            return {"scenes": []}
        with open(SCENE_PACKS_PATH, "r", encoding="utf-8") as f:
            _scene_packs_cache = json.load(f)
    return _scene_packs_cache


def match_scene(keyword: str, fuzzy: bool = False) -> tuple:
    """
    匹配场景推理链

    Args:
        keyword: 触发词
        fuzzy: 是否启用模糊匹配（部分包含）

    Returns:
        tuple: (matched_scene, match_type)
        match_type: "exact" | "variant" | "fuzzy" | None
    """
    scene_data = load_scene_packs()

    # 1. 精确匹配 keyword
    for scene in scene_data.get("scenes", []):
        if scene.get("keyword") == keyword:
            return scene, "exact"

    # 2. variants 匹配
    for scene in scene_data.get("scenes", []):
        variants = scene.get("variants", [])
        if keyword in variants:
            return scene, "variant"

    # 3. 反向 variants 匹配（场景的 variant 包含 keyword）
    for scene in scene_data.get("scenes", []):
        variants = scene.get("variants", [])
        for variant in variants:
            if variant in keyword:
                return scene, "variant"

    # 4. 模糊匹配（仅在用户**明确没提供方向词**时谨慎使用）
    # FIX: ISSUE-077 - 旧逻辑把所有方向词（回升/下行/飙升/高位/低位/触顶...）剥光，
    #      导致 "M1" / "M1触顶" 全误命中首个 scene（情绪错乱）。
    #      新逻辑：用核心 token 维度归类场景，
    #      多个 scene 共享同一 token 时，没有方向词必须 ambiguous 放弃。
    if fuzzy:
        # 基础 token 白名单——场景里"真正的核心名"
        BASE_TOKENS = {
            "M1", "M2", "PPI", "CPI", "PMI", "GDP",
            "央行", "美联储", "社融", "财政", "美债", "人民币",
            "外资", "公募", "北向", "游资", "监管", "库存", "ETF",
            "降息", "降准", "加息",
        }
        # 方向/修饰词（剥词白名单）
        DIRECTION_WORDS = [
            "高位", "低位", "大幅", "小幅", "超预期", "低于预期", "高于预期",
            "回升", "下行", "飙升", "暴涨", "暴跌", "触顶", "见顶", "启动",
            "加速", "减速", "宽松", "收紧", "见底",
        ]
        # 提取场景的 base token 集合
        def extract_base_tokens(scene_keyword: str) -> set:
            return {t for t in BASE_TOKENS if t in scene_keyword}

        # 反过来，提用户 query 里的 base tokens（带方向词的也算）
        def extract_query_tokens(keyword: str) -> set:
            tokens = {t for t in BASE_TOKENS if t in keyword}
            # query 里出现的方向词也算"信号 token"
            for d in DIRECTION_WORDS:
                if d in keyword:
                    tokens.add(d)
            return tokens

        # 收集"含有 query tokens"的所有场景
        q_tokens = extract_query_tokens(keyword)
        if not q_tokens:
            return None, None  # query 没有可识别的 token，连暧昧的语义猜测都不做

        candidates = []
        for scene in scene_data.get("scenes", []):
            scene_base = extract_base_tokens(scene.get("keyword", ""))
            # scene 至少与 query 共享一个 base token
            if scene_base & q_tokens:
                candidates.append(scene)

        if not candidates:
            return None, None
        if len(candidates) == 1:
            # 进一步确认：用户的查询没带方向词时，要确保这个候选 scene 的方向也"无歧义"
            user_has_direction = any(d in keyword for d in DIRECTION_WORDS)
            if not user_has_direction:
                # 单独 scene + 用户无方向 → 还是给，但只算 fuzzy（非精确）
                return candidates[0], "fuzzy"
            return candidates[0], "fuzzy"
        # 多场景命中同一 base 组合 → 必须歧义，**绝不瞎选**
        return None, "ambiguous"

    return None, None


def reason_scene(keyword: str, fuzzy: bool = False) -> dict:
    """
    场景推理链主查询函数

    Args:
        keyword: 触发词
        fuzzy: 是否启用模糊匹配

    Returns:
        dict: 查询结果
    """
    if not keyword or not keyword.strip():
        return {
            "status": "error",
            "message": "关键词不能为空"
        }

    scene, match_type = match_scene(keyword.strip(), fuzzy=fuzzy)

    if scene is None:
        # ambiguous 是模糊查询时方向歧义，不算 hard 失败，但需要明确告诉调用方
        msg = f"未找到匹配的场景推理链（关键词: {keyword}）"
        hint = "尝试输入更完整的关键词，如 'M1高位回落' 而非仅 'M1'"
        if match_type == "ambiguous":
            msg = f"查询 '{keyword}' 方向歧义——多个场景共享同一 base 但未带方向词"
            hint = "加上方向词再查，如 'M1高位回落' / 'M1回升'"
        return {
            "status": "ok",
            "keyword": keyword,
            "match_type": match_type,
            "scene": None,
            "message": msg,
            "hint": hint,
        }

    return {
        "status": "ok",
        "keyword": keyword,
        "match_type": match_type,
        "scene": {
            "keyword": scene.get("keyword", ""),
            "forward": scene.get("forward", ""),
            "backward": scene.get("backward", ""),
            "emotion": scene.get("emotion", ""),
            "variants": scene.get("variants", []),
            "importance": scene.get("importance", 0.5),
            "forget_days": scene.get("forget_days", 90),
            "category": scene.get("category", "未分类")
        }
    }


def list_all_scenes() -> dict:
    """列出所有场景推理链"""
    scene_data = load_scene_packs()
    scenes = scene_data.get("scenes", [])

    result = []
    for scene in scenes:
        result.append({
            "keyword": scene.get("keyword", ""),
            "category": scene.get("category", "未分类"),
            "emotion": scene.get("emotion", ""),
            "forward_preview": scene.get("forward", "")[:40] + "..." if len(scene.get("forward", "")) > 40 else scene.get("forward", ""),
            "importance": scene.get("importance", 0.5),
            "forget_days": scene.get("forget_days", 90),
            "variant_count": len(scene.get("variants", []))
        })

    return {
        "status": "ok",
        "total": len(result),
        "scenes": result
    }


def print_scene(result: dict):
    """格式化打印单个场景结果"""
    print(f"\n{'='*55}")
    print(f"🔮 场景推理链查询结果")
    print(f"{'='*55}")

    if result.get("scene") is None:
        print(f"❌ 未找到匹配：{result.get('keyword')}")
        if result.get("hint"):
            print(f"💡 提示：{result.get('hint')}")
        print(f"{'='*55}\n")
        return

    scene = result["scene"]
    match_icon = {"exact": "🎯", "variant": "🔄", "fuzzy": "🔍"}.get(result.get("match_type", ""), "❓")

    print(f"关键词: {result['keyword']} {match_icon} ({result['match_type']})")
    print(f"分类: {scene['category']} | 情绪: {scene['emotion']} | 重要性: {scene['importance']} | 遗忘: {scene['forget_days']}天")
    print(f"\n📌 forward（正向推理）:")
    for line in scene['forward'].split(';'):
        line = line.strip()
        if line:
            print(f"   {line}")

    print(f"\n📌 backward（反向溯因）:")
    for line in scene['backward'].split('→'):
        line = line.strip()
        if line:
            print(f"   ← {line}")

    if scene.get("variants"):
        print(f"\n📌 variants（同义变体）: {', '.join(scene['variants'])}")

    print(f"\n{'='*55}\n")


def print_all_scenes(result: dict):
    """格式化打印所有场景列表"""
    print(f"\n{'='*55}")
    print(f"📚 所有场景推理链（共 {result['total']} 个）")
    print(f"{'='*55}")

    for i, scene in enumerate(result["scenes"], 1):
        print(f"\n{i:2d}. {scene['keyword']} [{scene['category']}]")
        print(f"    情绪: {scene['emotion']} | 重要性: {scene['importance']} | 遗忘: {scene['forget_days']}天")
        print(f"    forward: {scene['forward_preview']}")
        if scene['variant_count'] > 0:
            print(f"    variants: {scene['variant_count']} 个")

    print(f"\n{'='*55}\n")


def main():
    parser = argparse.ArgumentParser(
        description="投研场景推理链查询引擎",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 查询单个场景
  python scene_reasoning.py --keyword "M1高位回落"
  python scene_reasoning.py --keyword "M1同比回落"    # 通过 variants 匹配
  python scene_reasoning.py --keyword "央行降息"
  python scene_reasoning.py --keyword "外资流出" --fuzzy

  # 列出所有场景
  python scene_reasoning.py --list

  # 输出 JSON
  python scene_reasoning.py --keyword "PPI回升" --json
        """
    )
    parser.add_argument("--keyword", "-k", type=str, help="触发词（如 M1高位回落）")
    parser.add_argument("--fuzzy", "-f", action="store_true", help="启用模糊匹配")
    parser.add_argument("--list", "-l", action="store_true", help="列出所有场景推理链")
    parser.add_argument("--json", "-j", action="store_true", help="输出 JSON 格式")
    parser.add_argument("--quiet", "-q", action="store_true", help="静默模式")

    args = parser.parse_args()

    # 列出所有场景
    if args.list:
        result = list_all_scenes()
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print_all_scenes(result)
        sys.exit(0)

    # 查询场景
    if not args.keyword:
        print("❌ 必须传入 --keyword 或 --list", file=sys.stderr)
        sys.exit(1)

    result = reason_scene(args.keyword, fuzzy=args.fuzzy)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if not args.quiet:
            print_scene(result)

    # 返回码：有结果=0，无结果=1
    if result.get("scene") is None:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
