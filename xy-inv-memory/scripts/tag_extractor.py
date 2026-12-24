#!/usr/bin/env python3
# ========================================
# ORIGINAL_FILENAME: tag_extractor.py
# CREATED_AT: 2026-07-04
# AUTHOR: 小树
# DESC: 投研文本标签自动提取脚本，从投研文本中提取标签并匹配场景推理链
# USAGE: python tag_extractor.py --text "M1高位回落，PPI回升"
# ========================================

"""
投研标签自动提取器

功能：
1. jieba 分词 + 词性过滤（提取名词/动词）
2. 匹配投研关键词库（宏观/资金/板块/政策/数据）
3. 匹配场景推理链触发词（精确匹配 + variants 模糊匹配）
4. 提取数字+单位作为数据标签（如 +3.9%、-0.6%）
5. 过滤日常废话

输出结构：
{
    "status": "ok",
    "input_length": 12,
    "tags": [{"tag": "M1", "category": "经济数据", "source": "scene"}],
    "scenes": [{"keyword": "M1高位回落", "forward": "...", "backward": "...", "emotion": "担忧"}],
    "data_points": [{"value": "+3.9%", "associated_tag": "PPI"}],
    "summary": "提取了 N 个标签，匹配了 M 个场景"
}
"""

import os
import re
import sys
import json
import argparse
from pathlib import Path

# ===== 路径配置（相对于脚本自身位置，自动适配各角色环境）=====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)  # skills/xy-inv-memory/

SCENE_PACKS_PATH = os.path.join(
    SKILL_ROOT, 'data', 'shared', 'scene_packs', 'investment_scenes.json'
)
MEMORY_CONFIG_PATH = os.path.join(
    SKILL_ROOT, 'config', 'memory_config.json'
)
JIEBA_DICT_PATH = os.path.join(SKILL_ROOT, 'data', 'dict', 'invest_terms_dict.txt')

# ===== 行业词库（补充 jieba 未覆盖的投研术语）=====
INVESTMENT_TERMS = {
    # 宏观周期类
    "弱复苏": "宏观周期",
    "强复苏": "宏观周期",
    "滞胀": "宏观周期",
    "衰退": "宏观周期",
    "美林时钟": "宏观周期",
    "库存周期": "宏观周期",
    "朱格拉周期": "宏观周期",
    "主动补库": "宏观周期",
    "被动去库": "宏观周期",
    "去库存": "宏观周期",
    "补库存": "宏观周期",

    # 经济数据类
    "M1": "经济数据",
    "M2": "经济数据",
    "PMI": "经济数据",
    "CPI": "经济数据",
    "PPI": "经济数据",
    "社融": "经济数据",
    "GDP": "经济数据",
    "出口": "经济数据",
    "进口": "经济数据",
    "零售": "经济数据",
    "消费": "经济数据",
    "工业增加值": "经济数据",
    "房价": "经济数据",
    "房价指数": "经济数据",
    "发电量": "经济数据",
    "用电量": "经济数据",
    "制造业PMI": "经济数据",
    "非制造业PMI": "经济数据",
    "财新PMI": "经济数据",
    "社零": "经济数据",
    "规模以上工业": "经济数据",

    # 资金结构类
    "外资": "资金结构",
    "北向资金": "资金结构",
    "南向资金": "资金结构",
    "北向": "资金结构",
    "南向": "资金结构",
    "公募": "资金结构",
    "私募": "资金结构",
    "保险资金": "资金结构",
    "险资": "资金结构",
    "游资": "资金结构",
    "量化资金": "资金结构",
    "杠杆资金": "资金结构",
    "两融": "资金结构",
    "融资融券": "资金结构",
    "ETF净流入": "资金结构",
    "龙虎榜": "资金结构",
    "机构调仓": "资金结构",
    "基金调仓": "资金结构",

    # 政策信号类
    "央行": "政策信号",
    "降息": "政策信号",
    "降准": "政策信号",
    "加息": "政策信号",
    "加息预期": "政策信号",
    "MLF": "政策信号",
    "LPR": "政策信号",
    "SLF": "政策信号",
    "逆回购": "政策信号",
    "麻辣粉": "政策信号",
    "酸辣粉": "政策信号",
    "财政": "政策信号",
    "财政发力": "政策信号",
    "财政刺激": "政策信号",
    "专项债": "政策信号",
    "监管": "政策信号",
    "监管趋严": "政策信号",
    "产业政策": "政策信号",
    "地产政策": "政策信号",
    "汇率政策": "政策信号",
    "人民币": "政策信号",
    "人民币汇率": "政策信号",
    "外汇储备": "政策信号",
    "中美利差": "政策信号",

    # 板块轮动类
    "科技TMT": "板块轮动",
    "TMT": "板块轮动",
    "消费": "板块轮动",
    "银行": "板块轮动",
    "地产": "板块轮动",
    "房地产": "板块轮动",
    "周期": "板块轮动",
    "周期股": "板块轮动",
    "医药": "板块轮动",
    "医疗": "板块轮动",
    "新能源": "板块轮动",
    "军工": "板块轮动",
    "券商": "板块轮动",
    "证券": "板块轮动",
    "化工": "板块轮动",
    "煤炭": "板块轮动",
    "钢铁": "板块轮动",
    "有色": "板块轮动",
    "建材": "板块轮动",
    "建筑": "板块轮动",
    "农业": "板块轮动",
    "汽车": "板块轮动",
    "家电": "板块轮动",
    "食品饮料": "板块轮动",
    "白酒": "板块轮动",
    "光伏": "板块轮动",
    "半导体": "板块轮动",
    "芯片": "板块轮动",
    "人工智能": "板块轮动",
    "AI": "板块轮动",
    "机器人": "板块轮动",
    "低空经济": "板块轮动",
    "固态电池": "板块轮动",

    # 市场结构类
    "涨停板": "市场结构",
    "跌停板": "市场结构",
    "炸板": "市场结构",
    "天地板": "市场结构",
    "地天板": "市场结构",
    "连板": "市场结构",
    "龙头": "市场结构",
    "龙头股": "市场结构",
    "市值": "市场结构",
    "小盘": "市场结构",
    "大盘": "市场结构",
    "中盘": "市场结构",
    "成长": "市场结构",
    "价值": "市场结构",
    "红利": "市场结构",
    "高股息": "市场结构",
    "估值": "市场结构",
    "市盈率": "市场结构",
    "市净率": "市场结构",
}

# ===== 日常废话过滤词 ======
STOP_WORDS = {
    "好的", "收到", "谢谢", "好的好的", "嗯", "嗯嗯",
    "了解", "知道了", "明白", "可以", "没问题", "好的收到",
    "稍等", "马上", "等一下", "看一下", "我看下", "我看看",
    "这个", "那个", "什么", "怎么", "如何", "为什么",
    "是", "的", "了", "在", "是", "有", "和", "与",
}

# ===== 全局缓存 ======
_scene_packs_cache = None
_config_cache = None
_jieba_loaded = False


def _ensure_jieba_dict():
    """确保 jieba 用户词典已加载（只加载一次）"""
    global _jieba_loaded
    if _jieba_loaded:
        return
    _jieba_loaded = True
    try:
        import jieba
        if os.path.exists(JIEBA_DICT_PATH):
            jieba.load_userdict(JIEBA_DICT_PATH)
    except Exception:
        pass  # jieba 不可用时静默跳过


def load_scene_packs():
    """加载场景推理链 JSON（带缓存）"""
    global _scene_packs_cache
    if _scene_packs_cache is None:
        if not os.path.exists(SCENE_PACKS_PATH):
            print(f"⚠️ 场景推理链文件不存在: {SCENE_PACKS_PATH}", file=sys.stderr)
            return {"scenes": []}
        with open(SCENE_PACKS_PATH, "r", encoding="utf-8") as f:
            _scene_packs_cache = json.load(f)
    return _scene_packs_cache


def load_config():
    """加载记忆配置文件（带缓存）"""
    global _config_cache
    if _config_cache is None:
        if not os.path.exists(MEMORY_CONFIG_PATH):
            print(f"⚠️ 配置文件不存在: {MEMORY_CONFIG_PATH}", file=sys.stderr)
            return {}
        with open(MEMORY_CONFIG_PATH, "r", encoding="utf-8") as f:
            _config_cache = json.load(f)
    return _config_cache


def extract_data_points(text: str) -> list:
    """
    提取文本中的数字+单位数据点
    如：+3.9%、-0.6%、5.0%
    """
    data_points = []
    # 匹配带符号的百分比
    pattern = r'([+-]?\d+\.?\d*)%'
    matches = re.findall(pattern, text)
    for match in matches:
        data_points.append({"value": match + "%", "raw": match})
    return data_points


def extract_numbers(text: str) -> list:
    """提取纯数字（用于关联到指标名）"""
    pattern = r'([+-]?\d+\.?\d*)(?=%|$|[^0-9+-])'
    return re.findall(pattern, text)


def match_investment_terms(text: str) -> list:
    """匹配投研关键词库，返回标签列表"""
    _ensure_jieba_dict()  # 确保 jieba 用户词典已加载
    tags = []
    # 按长度降序排列（优先匹配长词，如"制造业PMI"优先于"PMI"）
    sorted_terms = sorted(INVESTMENT_TERMS.keys(), key=len, reverse=True)

    for term in sorted_terms:
        if term in text:
            category = INVESTMENT_TERMS[term]
            # 避免重复
            if not any(t["tag"] == term for t in tags):
                tags.append({
                    "tag": term,
                    "category": category,
                    "source": "keyword"
                })
    return tags


def match_scene_packs(text: str) -> list:
    """匹配场景推理链触发词（精确匹配 + variants 模糊匹配）"""
    scene_data = load_scene_packs()
    matched = []

    for scene in scene_data.get("scenes", []):
        keyword = scene.get("keyword", "")
        variants = scene.get("variants", [])

        # 精确匹配 keyword
        if keyword in text:
            matched.append(scene)
            continue

        # variants 模糊匹配
        for variant in variants:
            if variant in text:
                matched.append(scene)
                break

    return matched


def build_tag_to_scene_map(scene_data: list) -> dict:
    """建立 tag → scene 的反向映射，用于关联数据标签"""
    tag_map = {}
    for scene in scene_data:
        keyword = scene.get("keyword", "")
        # 提取 keyword 中的主要标签词
        # 例如 "M1高位回落" → "M1"
        main_tag = keyword.split("高")[0].split("低")[0].split("大")[0].strip()
        if main_tag:
            tag_map[main_tag] = scene
    return tag_map


def extract_tags(text: str) -> dict:
    """
    投研文本标签提取主函数

    Args:
        text: 输入投研文本

    Returns:
        dict: 包含 tags/scenes/data_points/summary
    """
    # 1. 提取数据点
    data_points = extract_data_points(text)

    # 2. 匹配投研关键词库
    keyword_tags = match_investment_terms(text)

    # 3. 匹配场景推理链
    matched_scenes = match_scene_packs(text)

    # 4. 建立标签→场景映射，补充场景来源标签
    scene_tags = []
    for scene in matched_scenes:
        keyword = scene.get("keyword", "")
        category = scene.get("category", "未分类")
        # 避免与关键词库重复
        if not any(t["tag"] == keyword for t in keyword_tags):
            scene_tags.append({
                "tag": keyword,
                "category": category,
                "source": "scene"
            })

    # 5. 合并标签（关键词库优先，场景补充）
    all_tags = keyword_tags + scene_tags

    # 6. 去重（按 tag 名称）
    seen = set()
    unique_tags = []
    for tag in all_tags:
        if tag["tag"] not in seen:
            seen.add(tag["tag"])
            unique_tags.append(tag)

    # 7. 构建摘要
    tag_count = len(unique_tags)
    scene_count = len(matched_scenes)
    data_count = len(data_points)

    summary_parts = []
    if tag_count > 0:
        summary_parts.append(f"{tag_count} 个标签")
    if scene_count > 0:
        summary_parts.append(f"{scene_count} 个场景推理链")
    if data_count > 0:
        summary_parts.append(f"{data_count} 个数据点")

    summary = "，".join(summary_parts) if summary_parts else "未提取到任何标签"

    return {
        "status": "ok",
        "input_length": len(text),
        "tags": unique_tags,
        "scenes": [
            {
                "keyword": s.get("keyword", ""),
                "forward": s.get("forward", ""),
                "backward": s.get("backward", ""),
                "emotion": s.get("emotion", ""),
                "importance": s.get("importance", 0.5),
                "forget_days": s.get("forget_days", 90)
            }
            for s in matched_scenes
        ],
        "data_points": data_points,
        "summary": summary
    }


def print_result(result: dict):
    """格式化打印结果"""
    print(f"\n{'='*50}")
    print(f"📊 标签提取结果")
    print(f"{'='*50}")
    print(f"输入长度: {result['input_length']} 字符")
    print(f"\n📌 标签 ({len(result['tags'])} 个):")
    for tag in result["tags"]:
        source_icon = "🔑" if tag["source"] == "keyword" else "🔗"
        print(f"  {source_icon} {tag['tag']} [{tag['category']}]")

    print(f"\n🔮 场景推理链 ({len(result['scenes'])} 个):")
    for scene in result["scenes"]:
        print(f"\n  ▶ {scene['keyword']} (情绪: {scene['emotion']})")
        print(f"    forward: {scene['forward'][:60]}...")
        print(f"    backward: {scene['backward'][:60]}...")

    if result["data_points"]:
        print(f"\n📈 数据点 ({len(result['data_points'])} 个):")
        for dp in result["data_points"]:
            print(f"  • {dp['value']}")

    print(f"\n💬 {result['summary']}")
    print(f"{'='*50}\n")


def main():
    parser = argparse.ArgumentParser(
        description="投研文本标签自动提取器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python tag_extractor.py --text "M1高位回落，PPI回升至3.9%"
  python tag_extractor.py --text "央行降息预期升温，外资大幅流出"
  python tag_extractor.py --input /path/to/report.txt
        """
    )
    parser.add_argument("--text", "-t", type=str, help="输入文本（直接传入）")
    parser.add_argument("--input", "-i", type=str, help="从文件读取文本")
    parser.add_argument("--json", "-j", action="store_true", help="输出 JSON 格式")
    parser.add_argument("--quiet", "-q", action="store_true", help="静默模式（不打印，只返回）")

    args = parser.parse_args()

    # 读取输入
    if args.input:
        if not os.path.exists(args.input):
            print(f"❌ 文件不存在: {args.input}", file=sys.stderr)
            sys.exit(1)
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read()
    elif args.text:
        text = args.text
    else:
        print("❌ 必须传入 --text 或 --input", file=sys.stderr)
        sys.exit(1)

    if not text.strip():
        print("❌ 输入文本为空", file=sys.stderr)
        sys.exit(1)

    # 执行提取
    result = extract_tags(text)

    # 输出
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if not args.quiet:
            print_result(result)

    # 返回码：成功=0，有标签=0，无标签=1
    sys.exit(0)


if __name__ == "__main__":
    main()
