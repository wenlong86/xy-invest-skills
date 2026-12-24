#!/usr/bin/env python3
"""
探索学习持续迭代追踪器 - 数据源探索永无止境，自己提醒自己！
- 记录历史探索记录
- 自检时自动提醒：上次探索到哪了？有什么结论？
- 给下一步探索方向建议
"""

import os
import re
import json
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from skills.xy_inv_tools.modules.core.platform_detector import get_nickname, is_openclaw

SKILL_DIR = Path(__file__).parent.parent.parent
DATA_EXPLORATION_DIR = SKILL_DIR / "data_exploration"
EXPLORATION_INDEX_FILE = DATA_EXPLORATION_DIR / "exploration_index.json"


class ExplorerTracker:
    """小龙/小马 数据源探索学习追踪器"""

    def __init__(self, exploration_dir: str = None):
        self.exploration_dir = Path(exploration_dir) if exploration_dir else DATA_EXPLORATION_DIR
        self.exploration_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.exploration_dir / "exploration_index.json"
        self.index = self._load_index()

    def _load_index(self) -> Dict:
        """加载探索索引"""
        if self.index_file.exists():
            try:
                with open(self.index_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                pass
        return {
            "explorations": [],
            "suggested_next_topics": []
        }

    def _save_index(self):
        """保存索引"""
        with open(self.index_file, "w", encoding="utf-8") as f:
            json.dump(self.index, f, indent=2, ensure_ascii=False)

    def record_exploration(self, 
                            topic: str, 
                            conclusion: str, 
                            outcome: str = "success", # success / failed / partial
                            findings: List[str] = None,
                            explored_at: str = None
                            ) -> str:
        """
        小龙记录一次探索活动（数据源/API/网站能力摸清楚了）
        
        Args:
            topic: 探索主题，如「2026-05-16_东财API历史K线接口探索」
            conclusion: 一句话结论，如「能拿到2018年至今的1分钟K线」
            outcome: success/failed/partial
            findings: 发现点列表
            explored_at: 探索日期YYYY-MM-DD
        """
        if not explored_at:
            explored_at = datetime.date.today().strftime("%Y-%m-%d")
        
        exploration_record = {
            "id": len(self.index["explorations"]) + 1,
            "topic": topic,
            "conclusion": conclusion,
            "outcome": outcome,
            "findings": findings or [],
            "explored_at": explored_at,
            "recorded_at": datetime.datetime.now().isoformat()
        }
        
        self.index["explorations"].insert(0, exploration_record)
        self._save_index()
        
        record_file = self.exploration_dir / f"{explored_at}_{topic.replace('/', '_')}.md"
        with open(record_file, "w", encoding="utf-8") as f:
            f.write(f"# 探索记录：{topic}\n\n")
            f.write(f"**探索日期**: {explored_at}\n")
            f.write(f"**结果**: {outcome}\n")
            f.write(f"**结论**: {conclusion}\n\n")
            if findings:
                f.write("## 发现点\n\n")
                for i, find in enumerate(findings, 1):
                    f.write(f"{i}. {find}\n")
        
        print(f"🧭 探索记录已保存: id={exploration_record['id']} {topic}")
        return str(record_file)

    def add_suggestion(self, suggestion: str):
        """自己给自己加下一步探索方向（比如今天想到了以后可以摸什么网站）"""
        if suggestion not in self.index["suggested_next_topics"]:
            self.index["suggested_next_topics"].insert(0, suggestion)
            self._save_index()
            print(f"💡 已加入待探索清单: {suggestion}")

    def finish_suggestion(self, suggestion_keyword: str, conclusion_record_id: int = None):
        """标记某个建议探索完成了"""
        to_remove = []
        for i, s in enumerate(self.index["suggested_next_topics"]):
            if suggestion_keyword in s:
                to_remove.append(i)
                if conclusion_record_id:
                    self.index["suggested_next_topics"][i] = f"✅ DONE: {s} (record_id={conclusion_record_id})"
        
        if conclusion_record_id is None:
            for i in reversed(to_remove):
                del self.index["suggested_next_topics"][i]
        
        self._save_index()

    def get_summary_for_checker(self, n: int = 5) -> Dict:
        """给每日健康Checker用的summary"""
        all_records = self.index.get("explorations", [])
        suggestions = self.index.get("suggested_next_topics", [])[:3]
        
        recent_success = [r for r in all_records if r.get("outcome") == "success"][:n]
        
        return {
            "total_explorations": len(all_records),
            "recent_success": recent_success,
            "next_suggestions": suggestions,
            "has_work_to_do": len(suggestions) > 0 or len(all_records) == 0
        }

    def print_summary(self, n: int = 3):
        """打印探索状态summary（给每日自检在控制台提醒）"""
        s = self.get_summary_for_checker(n=n)
        
        print("")
        print("=" * 70)
        print("🧭 数据源探索状态 (永无止境！多摸摸新网站新API！)")
        print("=" * 70)
        
        if s["total_explorations"] > 0:
            print(f"\n✅ 至今已完成 {s['total_explorations']} 次数据源探索:")
            for rec in s["recent_success"]:
                print(f"   [{rec.get('explored_at', '?')}] id={rec['id']} {rec['topic']}")
                print(f"      结论: {rec['conclusion']}")
        else:
            print(f"\n⚠️  数据源探索才刚刚开始！晚上没事花30分钟摸摸新网站API！")
        
        suggestions = s["next_suggestions"]
        if len(suggestions) > 0:
            print(f"\n💡 待探索清单（想到了就加进来慢慢摸）:")
            for i, sug in enumerate(suggestions, 1):
                print(f"   {i}. {sug}")
        
        print("")


if __name__ == "__main__":
    tracker = ExplorerTracker()
    tracker.print_summary()
    
    # 第一次用给大家初始化几个现成的探索方向建议
    if len(tracker.index.get("suggested_next_topics", [])) == 0:
        tracker.add_suggestion("东财API除了K线还有什么字段接口？")
        tracker.add_suggestion("有哪些免费的API可以拿到大盘PE/PB历史分位？")
        tracker.add_suggestion("股票情绪数据除了东方财富还有哪里可以抓？")
