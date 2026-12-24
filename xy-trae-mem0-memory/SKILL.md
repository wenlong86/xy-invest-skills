# xy-trae-mem0-memory 子技能规范

**负责人**: 🌳 小树  
**类型**: 工具  
**触发词**: 记忆、回忆、历史、追踪、记录、长期记忆、记忆查询、记忆存储、对话记忆、历史查询

## 一、职责

| 职责 | 说明 |
|-----|------|
| 长期记忆管理 | 管理系统长期记忆数据 |
| 记忆查询 | 提供记忆检索功能 |
| 记忆存储 | 持久化存储记忆数据 |
| 对话追踪 | 追踪对话历史和上下文 |

## 二、闭环结构

```
xy-trae-mem0-memory/
├── SKILL.md           # 本文件
├── scripts/           # 记忆管理脚本
│   ├── mem0_config.py
│   ├── mem0_core.py
│   ├── mem0_rules_engine.py
│   ├── trae_memory_api.py
│   └── trigger.py
├── data/              # 记忆数据（PROJ-007角色目录规范）
│   ├── openclaw/      # 🦞 小龙的数据
│   │   ├── chat_records/  # 对话记录
│   │   └── work_logs/     # 工作日志
│   ├── hermes/        # 🐴 小马的数据
│   └── shared/        # 共享数据
│       ├── faiss_index/   # FAISS索引
│       ├── mem0_history.json
│       ├── mem0_memory.db
│       ├── iterations/     # 迭代记录
│       ├── dict/           # 投研词库
│       ├── scene_packs/    # 场景推理包
│       └── archive/        # 归档
└── config/            # 配置
    └── config.json    # 配置文件
```

## 三、工作流

| 工作流 | 说明 |
|-------|------|
| 记忆查询 | 接收查询请求 → 检索记忆 → 返回结果 |
| 记忆存储 | 接收存储请求 → 处理数据 → 持久化存储 |
| 对话追踪 | 记录对话内容 → 提取关键信息 → 更新记忆 |

## 四、对外接口

| 接口 | 说明 |
|-----|------|
| query_related_memory() | 查询相关记忆 |
| save_long_memory() | 保存长期记忆 |
| search_memory() | 搜索记忆 |
| get_memory_summary() | 获取记忆摘要 |
| get_memory_rules() | 获取自动记忆系统操作规则 |

## 五、自动记忆系统操作规则

### 核心规则

1. **对话开始**：调用 `skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py` 的 `query_related_memory(当前用户问题, limit=3)` 函数，查询相关记忆并置顶写入上下文。

2. **对话结束**：自动总结本轮有效信息（偏好、规则、策略、关键数据、个人要求），调用 `save_long_memory(精简总结文本)` 函数保存长期记忆。禁止保存废话、禁止重复冗余，只留存事实性永久记忆。

3. **存储架构**：
   - 向量库：`skills/xy-investment-brain/skills/xy-trae-mem0-memory/data/faiss_index`（FAISS无服务文件库）
   - 原始数据库：`skills/xy-investment-brain/skills/xy-trae-mem0-memory/data/mem0_memory.db`（SQLite）
   - JSON备份：`skills/xy-investment-brain/skills/xy-trae-mem0-memory/data/mem0_history.json`
   - 用户固定ID：`wenlong86`

4. **权限约束**：
   - 禁止清空记忆
   - 禁止修改底层配置
   - 仅允许查询、新增记忆
   - 所有数据永久保存在本机，不上传任何云端

5. **多机共享机制**：
   - 记忆数据已纳入Git管理，多台Trae可通过Git pull同步最新记忆
   - 提交代码时注意包含data目录下的记忆文件
   - 避免多台机器同时写入导致冲突

6. **全局生效**：本规则跨会话、跨重启强制执行。

### 操作命令

```bash
# 查询记忆
python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" query --text "查询内容" --limit 3

# 保存记忆
python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" save --text "记忆内容"

# 列出所有记忆
python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" list

# 查看操作规则
python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" rules
```

### 换机器配置

在新机器上配置 Trae 永久规则时，直接运行以下命令获取规则文本并复制：

```bash
python "skills/xy-investment-brain/skills/xy-trae-mem0-memory/scripts/trae_memory_api.py" rules
```

## 六、记忆衰减和刷新机制

### 6.1 衰减模型

```
记忆强度 = 初始强度 × e^(-时间衰减因子 × 时间) × (使用频率因子)
```

### 6.2 衰减参数配置

| 参数 | 值 | 说明 |
|-----|-----|------|
| **初始强度** | 1.0 | 新记忆的初始强度 |
| **时间衰减因子** | 0.01/天 | 每天衰减1% |
| **使用频率因子** | 0.1/次 | 每次使用增加0.1 |
| **衰减阈值** | 0.1 | 低于此值触发清理 |
| **刷新阈值** | 0.5 | 低于此值触发刷新提醒 |

### 6.3 记忆类型和衰减周期

| 记忆类型 | 衰减周期 | 说明 |
|---------|---------|------|
| **策略参数** | 90天 | 策略参数变更后旧参数衰减 |
| **市场洞察** | 30天 | 市场情况变化较快 |
| **投资决策** | 180天 | 决策记录需要长期保留 |
| **经验教训** | 365天 | 教训需要长期记忆 |
| **配置信息** | 永久 | 配置信息不衰减 |
| **临时记忆** | 7天 | 临时信息快速衰减 |

### 6.4 记忆刷新机制

| 刷新方式 | 触发条件 | 操作 |
|---------|---------|------|
| **自动刷新** | 使用记忆时自动增加强度 | 记录使用时间，增加强度 |
| **定期刷新** | 每周检查，低于刷新阈值 | 生成刷新提醒 |
| **手动刷新** | 用户主动刷新 | 重置记忆强度 |

### 6.5 记忆清理流程

```
定期检查 → 评估强度 → 判断阈值 → 清理/保留 → 更新索引
     ↑                                          |
     └──────────────────────────────────────────┘
```

### 6.6 清理策略

| 强度等级 | 处理策略 |
|---------|---------|
| ≥0.8 | 保留，无需处理 |
| 0.5-0.8 | 保留，建议刷新 |
| 0.2-0.5 | 保留，标记为"可能过期" |
| <0.2 | 清理，移入归档 |

### 6.7 记忆归档

| 归档类型 | 说明 | 保留时间 |
|---------|------|---------|
| **冷归档** | 衰减记忆 | 6个月 |
| **历史归档** | 已清理记忆 | 1年 |
| **永久归档** | 重要历史记录 | 永久 |

### 6.8 衰减机制接口

| 接口 | 说明 | 功能 |
|-----|------|------|
| decay_memory() | 衰减记忆 | 按时间衰减记忆强度 |
| refresh_memory() | 刷新记忆 | 增加记忆强度 |
| clean_expired() | 清理过期 | 清理低于阈值的记忆 |
| check_decay_status() | 检查状态 | 获取记忆衰减状态 |