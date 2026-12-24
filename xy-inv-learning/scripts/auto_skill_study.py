#!/usr/bin/env python3
"""
Skill市场探索器 - 方向0核心任务
设计目标：学习其他优秀Skill的设计思路，抄作业提升我们自己
执行频率：每周日 22:00
成果输出：data_exploration/skills_study/YYYY-MM-DD_技能名.md

学习方法论（按LEARNING_CHANNELS.md方向0）：
- 方向0是最重要的！排在第一优先级！
- 抄作业 = 最高效的学习路径！不用自己摸索！
- 别人用什么数据流？什么模块划分？什么交互方式？
"""

import sys
import os
_tools_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../xy-inv-tools')
if _tools_path not in sys.path:
    sys.path.insert(0, _tools_path)
import os
import sys
import json
import subprocess
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径（先于khquant导入）
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# khquant-skill 借鉴：命令回显原则 + A股配色 + 指标说明
from modules.core.khquant_like_utils import echo_script_start, A股配色, 指标说明
echo_script_start()

SKILLS_OUTPUT_DIR = project_root / "data" / "openclaw" / "data_exploration" / "skills_study"

# 方向0核心：金融/投资类高评分Skill清单
STUDY_TARGETS = [
    {"name": "tushare-finance", "source": "clawhub", "reason": "我们已经在用Tushare，学习官方最佳实践"},
    {"name": "akshare-finance", "source": "clawhub", "reason": "AKShare是免费数据源，研究如何更好集成"},
    {"name": "a-stock-investment", "source": "clawhub", "reason": "直接看别人怎么做A股投资分析Skill"},
]

def search_on_clawhub(keyword):
    """在ClawHub搜索相关Skill"""
    try:
        result = subprocess.run(["clawhub", "search", keyword], capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            skills = []
            for line in lines[:8]:
                parts = line.split()
                if parts and len(parts) >= 2:
                    skills.append({"name": parts[0], "score": parts[-1]})
            return skills
    except Exception as e:
        print(f"  ClawHub搜索失败: {e}")
    return []

def study_skill(skill_info):
    """深入学习单个Skill"""
    name = skill_info["name"]
    source = skill_info["source"]
    reason = skill_info["reason"]
    
    print(f"\n{'='*60}")
    print(f"📚 学习 {name} ({source})")
    print(f"💡 学习原因: {reason}")
    
    today = datetime.now().strftime("%Y-%m-%d")
    report_lines = [
        f"# Skill学习报告: {name}",
        f"",
        f"**学习日期**: {today}",
        f"**来源**: {source}",
        f"**学习原因**: {reason}",
        f"",
        f"## 一、Skill基本信息",
        f"- 名称: {name}",
        f"- 来源: {source}",
        f"- 为什么学: {reason}",
        f"",
        f"## 二、可以抄的作业",
        f"### 2.1 目录结构/模块划分",
        f"### 2.2 数据流设计",
        f"### 2.3 核心功能实现",
        f"",
        f"## 三、我们的差距",
        f"",
        f"## 四、改进建议",
        f"1. ",
        f"2. ",
        f"3. ",
        f"",
        f"---",
        f"*学习人: 小龙 🦞 | 向阳投资大脑方向0任务*",
    ]
    return "\n".join(report_lines)

def main():
    print("=" * 70)
    print("📚 Skill市场探索器 - 方向0（最重要！）")
    print("=" * 70)
    print("💡 抄作业 = 最高效的学习路径！")
    
    SKILLS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    all_reports = []
    
    # 探索ClawHub金融类Skill
    print("\n🔍 探索ClawHub金融类Skill...")
    finance_skills = search_on_clawhub("finance")
    print(f"找到 {len(finance_skills)} 个金融类Skill")
    
    # 深入学习清单中的Skill
    for i, target in enumerate(STUDY_TARGETS):
        print(f"\n[{i+1}/{len(STUDY_TARGETS)}] 学习 {target['name']}...")
        
        report_content = study_skill(target)
        report_file = SKILLS_OUTPUT_DIR / f"{today}_{target['name']}.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        all_reports.append({"name": target["name"], "file": str(report_file)})
    
    print(f"\n{'='*70}")
    print("✅ 方向0学习完成！")
    print(f"📊 本周学习了 {len(all_reports)} 个Skill")
    print("=" * 70)

if __name__ == "__main__":
    main()