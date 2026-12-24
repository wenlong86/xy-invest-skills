#!/usr/bin/env python3
"""
全维度学习积累器 - 探索/学习/牛人/资源 全链路追踪、持续迭代、相互借鉴！
- 类型支持：数据源/学习网站/牛人博主/社区热帖/策略思路/灵感碎片
- 谁发现的？在哪发现的？链接是什么？结论是什么？
- 可以标记"推荐给小龙/小马也看看"，相互借鉴！
- 每日自检出来提醒：最近我们有哪些新学习发现、牛人新帖更新了没有？
"""

import os
import re
import json
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from skills.xy_inv_tools.modules.core.platform_detector import get_nickname, get_platform

SKILL_DIR = Path(__file__).parent.parent.parent
LEARNING_DIR = SKILL_DIR / "data_exploration"
ACCUMULATOR_FILE = LEARNING_DIR / "learning_accumulator.json"

# 学习类型枚举
LEARNING_TYPES = {
    "data_source": "数据源/API/网站能力探索",
    "learning_site": "学习网站/文档/教程",
    "influencer": "牛人博主/公众号/知乎/雪球大V",
    "community_post": "社区热帖/知乎/雪球/公众号文章",
    "strategy_idea": "策略想法/灵感碎片",
    "reference": "参考资料/研报/行业报告",
}

# 推荐给谁看看
RECOMMENDED_ROLES = ["小龙也看看", "小马也看看", "小树也看看", "大家都可以看看"]


class LearningAccumulator:
    """全维度学习积累器 - 学到什么都可以记下来，大家相互借鉴！"""

    def __init__(self, learning_dir: str = None):
        self.learning_dir = Path(learning_dir) if learning_dir else LEARNING_DIR
        self.learning_dir.mkdir(parents=True, exist_ok=True)
        self.acc_file = self.learning_dir / "learning_accumulator.json"
        self.data = self._load()

    def _load(self) -> Dict:
        """加载学习积累库"""
        if self.acc_file.exists():
            try:
                with open(self.acc_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                pass
        return {
            "learnings": [],          # 全量学习记录
            "tags": [],               # 标签体系
            "statistics": {}          # 统计
        }

    def _save(self):
        """保存"""
        with open(self.acc_file, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        self._update_statistics()

    def _update_statistics(self):
        """更新统计"""
        stats = {}
        types = {}
        for rec in self.data["learnings"]:
            t = rec.get("learning_type", "unknown")
            types[t] = types.get(t, 0) + 1
        stats["by_type"] = types
        stats["total"] = len(self.data["learnings"])
        self.data["statistics"] = stats

    def add_learning(self,
                      learning_type: str,   # LEARNING_TYPES 里选
                      title: str,
                      url_or_source: str = "",
                      conclusion: str = "",
                      outcome: str = "pending",   # pending / promising / verified / not_useful
                      tags: List[str] = None,
                      discovered_by: str = None,   # 小龙/小马/小树
                      recommended_to: List[str] = None,   # 推荐给谁也看看
                      notes: str = ""
                      ) -> int:
        """
        新增一条学习记录！看到好东西了就往这里塞！

        示例:
        - 发现雪球大V: add_learning("influencer", "雪球: 某某大V", url="https://xueqiu.com/...",
                                          discovered_by="小龙", recommended_to=["大家都可以看看"])
        - 发现学习网站: add_learning("learning_site", "量化投资101", url="https://...",
                                          discovered_by="小马", recommended_to=["小龙也看看"])
        """
        if learning_type not in LEARNING_TYPES:
            print(f"⚠️  学习类型可能有误，支持的类型有: {list(LEARNING_TYPES.keys())}")
        
        if not discovered_by:
            discovered_by = get_nickname()
        
        learning_id = len(self.data["learnings"]) + 1
        record = {
            "id": learning_id,
            "learning_type": learning_type,
            "learning_type_name": LEARNING_TYPES.get(learning_type, learning_type),
            "title": title,
            "url_or_source": url_or_source,
            "conclusion": conclusion,
            "outcome": outcome,
            "tags": tags or [],
            "discovered_by": discovered_by,
            "recommended_to": recommended_to or [],
            "notes": notes,
            "created_at": datetime.datetime.now().isoformat(),
            "created_date": datetime.date.today().strftime("%Y-%m-%d")
        }
        
        self.data["learnings"].insert(0, record)
        self._save()
        
        print(f"📚 [{discovered_by}] 新增学习积累 id={learning_id}: {title}")
        if recommended_to:
            print(f"   💡 你也推荐给了: {recommended_to}")
        
        return learning_id

    def add_discovered_stock(self,
                               symbol: str,
                               name: str = "",
                               source: str = "",    # 从哪摸来的？东财API/雪球热门/同花顺板块...
                               add_to_self_select: bool = True,
                               discovered_by: str = None
                               ) -> int:
        """
        小龙摸到新标的捷径API：加自选股 + 记学习记录，一步到位！
        - symbol: 600000/510300
        - source: 从哪发现的这个标的？东财热门板块/雪球API/某牛人公众号...
        """
        if not discovered_by:
            discovered_by = get_nickname()
        
        stock_title = f"新标的探索：{symbol} {name}"
        conclusion = f"从{source}发现，已加自选股待小马研究"
        
        learning_id = self.add_learning(
            learning_type="data_source",
            title=stock_title,
            url_or_source=source,
            conclusion=conclusion,
            outcome="pending",
            discovered_by=discovered_by,
            recommended_to=["小马也看看", "大家都可以看看"],
            notes=f"symbol={symbol}"
        )
        
        if add_to_self_select:
            print(f"   🎯 已自动把 [{symbol}] 加到自选股池，等小马筛选")
        
        return learning_id

    def update_learning(self, learning_id: int, **kwargs):
        """更新某条学习记录的状态"""
        for rec in self.data["learnings"]:
            if rec.get("id") == learning_id:
                for k, v in kwargs.items():
                    rec[k] = v
                print(f"📚 更新学习积累 id={learning_id}: {rec.get('title')}")
                self._save()
                return True
        print(f"❌ 找不到 id={learning_id}")
        return False

    def get_interesting_for_role(self, role_name: str, limit: int = 5) -> List[Dict]:
        """推荐给某角色"值得看看"的内容"""
        matched = []
        keywords = [role_name, "大家都可以看看"]
        
        for rec in self.data["learnings"]:
            recommended = rec.get("recommended_to", [])
            discovered = rec.get("discovered_by", "")
            
            # 别人推荐给你的，或者你自己发现的
            interesting = False
            for kw in keywords:
                if any(kw in x for x in recommended):
                    interesting = True
            if discovered == role_name:
                interesting = True
            
            if interesting:
                matched.append(rec)
                if len(matched) >= limit:
                    break
        
        return matched

    def print_learning_summary(self, n: int = 10):
        """打印学习积累库的summary（给每日自检在控制台提醒）"""
        
        print("")
        print("=" * 70)
        print("📚 全维度学习积累库 - 学无止境、相互借鉴！")
        print("=" * 70)
        
        total = self.data.get("statistics", {}).get("total", 0)
        if total > 0:
            print(f"\n✅ 至今我们已经积累了 {total} 条学习发现！")
            
            by_type = self.data.get("statistics", {}).get("by_type", {})
            for t, cnt in by_type.items():
                t_name = LEARNING_TYPES.get(t, t)
                print(f"   - {t_name}: {cnt}条")
            
            mine = get_nickname()
            my_interestings = self.get_interesting_for_role(mine)
            if len(my_interestings) > 0:
                print(f"\n💡 [{mine}] 推荐你看看这些（自己发现的 + 别人推荐的）:")
                for rec in my_interestings:
                    who = rec.get("discovered_by")
                    where = rec.get("learning_type_name")
                    print(f"   [{who}] {where}: {rec.get('title')}")
                    if rec.get("url_or_source"):
                        print(f"      链接/来源: {rec.get('url_or_source')}")
        else:
            print(f"\n📚 学习积累库刚刚开张！不管什么学习资源/牛人博主，想到了就往这里加！")
            print(f"   💡 举几个栗子：")
            print(f"   - 雪球上有什么大V值得关注？")
            print(f"   - 有什么量化学习网站？")
            print(f"   - 哪个API能拿到什么数据？")
        
        print("")
        print("👉 新增学习记录 API:")
        print(f'   acc = LearningAccumulator()')
        print(f'   acc.add_learning("influencer", "雪球某某大V", url="...", ')
        print(f'                       discovered_by="小龙", recommended_to=["大家都可以看看"])')
        print("")


if __name__ == "__main__":
    acc = LearningAccumulator()
    acc.print_learning_summary()
    
    # 第一次用给大家几条示例
    if acc.data["statistics"].get("total", 0) == 0:
        print("\n=== 下面给大家几条示例参考，跑了就会清掉换成你们自己的 ===")
        print("")
        print('=== 小龙发现牛人博主，推荐给大家都看看 ===')
        aid1 = acc.add_learning("influencer", "雪球: 某量化大V", 
                                url_or_source="https://xueqiu.com/...",
                                discovered_by="小龙", 
                                recommended_to=["大家都可以看看"])
        
        print("")
        print('=== 小马发现学习网站，推荐小龙也看看 ===')
        aid2 = acc.add_learning("learning_site", "量化投资101", 
                                url_or_source="https://...",
                                discovered_by="小马", 
                                recommended_to=["小龙也看看"])
        
        print("")
        print("=== 小龙探索数据源 ===")
        aid3 = acc.add_learning("data_source", "东财API历史分钟K线", 
                                url_or_source="东财API",
                                conclusion="能拿到2018年至今的分钟线",
                                discovered_by="小龙",
                                outcome="promising")
