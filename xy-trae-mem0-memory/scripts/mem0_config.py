#!/usr/bin/env python3
"""
Mem0 Config - 记忆系统配置
"""

import os

# 用户ID，固定为 wenlong86
USER_ID = "wenlong86"

# 搜索结果数量限制
DEFAULT_SEARCH_LIMIT = 3

# 项目根目录（动态计算，不硬编码）
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 技能目录
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 记忆数据库路径（统一存放在 data 目录）
HISTORY_DB_PATH = os.path.join(SKILL_DIR, "data", "mem0_history.json")

# 记忆触发关键词
TRIGGER_KEYWORDS = {
    "save_immediately": ["记住", "记得", "别忘记", "保存"],
    "preference_change": ["我喜欢", "我偏好", "我习惯", "不要"],
    "important_decision": ["决定", "确定", "同意", "就用"],
}

# 内容过滤规则
CONTENT_FILTER = {
    "must_save": ["用户偏好", "项目决策", "经验教训", "关键数据"],
    "must_not_save": ["密码", "API密钥", "token", "secret"],
}

# 自动记忆系统操作规则
MEMORY_OPERATION_RULES = """【自动记忆系统操作规则】
1. 每轮对话开始第一动作：调用 skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py 的 query_related_memory(当前用户问题, limit=3) 函数，查询相关记忆并置顶写入上下文。

2. 每轮对话结束最后动作：自动总结本轮有效信息（偏好、规则、策略、关键数据、个人要求），调用 save_long_memory(精简总结文本) 函数保存长期记忆。禁止保存废话、禁止重复冗余，只留存事实性永久记忆。

3. 存储架构：
   - 向量库：skills/xy-investment-brain/skills/xy-trae-mem0-memory/data/faiss_index（FAISS无服务文件库）
   - 原始数据库：skills/xy-investment-brain/skills/xy-trae-mem0-memory/data/mem0_memory.db（SQLite）
   - JSON备份：skills/xy-investment-brain/skills/xy-trae-mem0-memory/data/mem0_history.json
   - 用户固定ID：wenlong86

4. 权限约束：
   - 禁止清空记忆、禁止修改底层配置
   - 仅允许查询、新增记忆
   - 所有数据永久保存在本机，不上传任何云端

5. 多机共享机制：
   - 记忆数据已纳入Git管理，多台Trae可通过Git pull同步最新记忆
   - 提交代码时注意包含data目录下的记忆文件
   - 避免多台机器同时写入导致冲突

6. 本规则全局永久生效，跨会话、跨重启强制执行。

【操作命令】
- 查询记忆：python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" query --text "查询内容" --limit 3
- 保存记忆：python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" save --text "记忆内容"
- 列出所有记忆：python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" list

【参考规范】
- 详细流程参考：skills/xy-investment-brain/skills/xy-trae-mem0-memory/SKILL.md
- 配置文件：skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/mem0_config.py"""
