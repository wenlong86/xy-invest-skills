# xy-inv-memory 子技能规范

**负责人**: 🌳 小树  
**类型**: 工具  
**触发词**: ISSUE、问题、迭代、追踪、日志、工作日志、问题记录、迭代记录、问题管理、迭代日志、问题追踪、血管状记忆

> **2026-07-04 更新**：整合血管状记忆系统（capillary-memory）三层架构，强化投研场景推理链与遗忘机制

## 一、职责

| 职责 | 说明 |
|-----|------|
| 工作日志管理 | 管理日常工作记录 |
| 迭代过程记录 | 记录迭代过程 |
| 定期汇总挖掘 | 定期汇总分析 |
| **记忆整理与提炼** | 每日 01:00 自动整理 MEMORY.md（去重、过期归档、提炼） |
| **三层记忆架构**（2026-07-04新增） | L0 标签索引 / L1 精炼包 / L2 原始记录，配合场景推理链 |
| **投研遗忘机制**（2026-07-04新增） | 按记忆类型设定差异化遗忘周期 |

## 二、闭环结构

```
xy-inv-memory/
├── SKILL.md           # 本文件
├── scripts/           # 记忆管理脚本
│   ├── memory_consolidator.py  # 记忆整理脚本
│   ├── memory_manager.py
│   ├── mem0_rules_engine.py
│   └── trigger.py
├── data/              # 记忆数据
│   ├── shared/MEMORY.md        # L2：项目共享记忆
│   ├── openclaw/MEMORY.md      # L3：小龙专属记忆
│   ├── logs/                   # 日志文件
│   ├── iterations/             # 迭代记录
│   ├── _archive/               # 归档目录
│   └── summaries/              # 汇总报告
└── config/            # 配置
    └── cron_config_openclaw.json  # 含 memory_consolidate 任务
```

## 三、三层记忆架构（2026-07-04 新增）

> 整合自 [ni520/capillary-memory](https://github.com/ni520/capillary-memory) 血管状记忆系统

### 层级定义

| 层级 | 功能 | 存储形式 | 特性 |
|------|------|---------|------|
| **L0 标签索引** | 高频关键词快速召回 | `data/shared/tags/` JSON文件 | 500个上限，90天无调用归零 |
| **L1 精炼包** | 项目/研究阶段性总结 | `data/shared/refined/` Markdown | 节点化存储，越用越精炼 |
| **L2 原始记录** | 完整对话/数据/日志 | `data/openclaw/growth_tracking/` | 按会话组归档，按需调取 |

### 投研标签体系（L0）

```yaml
# 宏观周期类
弱复苏, 滞胀, 衰退, 强复苏, 美林时钟, 库存周期, 朱格拉周期

# 资金结构类
公募调仓, 外资流向, 游资情绪, 保险加仓, 北向资金, 南向资金

# 板块轮动类
科技TMT, 消费, 银行, 地产, 周期, 医药, 新能源, 军工

# 政策信号类
央行, 财政, 监管, 地产政策, 产业政策

# 经济数据类
PMI, CPI, PPI, M1, 社融, 出口, 零售, GDP, 工业增加值
```

### 投研场景推理链（核心创新）

场景推理链是「血管状记忆」区别于纯向量检索的本质特征——通过预定义逻辑链实现**逻辑联想**，而非单纯语义相似。

```
触发词：「央行降息」
  forward: 银行净息差收窄 → 银行基本面承压
                  → 地产销售改善预期升温
                  → 债券收益率下行 → 保险资金配置转向
                  → 汇率贬值压力 → 外资流出担忧
  backward: 经济下行压力加大 → 政策放松信号
  emotion: 谨慎（利好落地≠立即反转）
  variants: [降准, MLF下调, LPR下调]

触发词：「美债收益率飙升」
  forward: 全球无风险利率上行 → A股估值承压
                  → 外资流出 → 权重蓝筹抛压
                  → 人民币汇率贬值
  backward: 全球通胀预期升温 → 加息预期反复
  emotion: 警惕
  variants: [美债倒挂, 美债期限利差]

触发词：「M1高位回落」
  forward: 企业活化资金意愿下降 → 经济活性衰减
                  → 消费端疲弱确认
                  → 库存周期见顶信号
  backward: 此前M1上行由财政发力驱动，非内生增长
  emotion: 担忧

触发词：「公募调仓」
  forward: 调仓方向标的承压/受益
                  → 观察季报持仓变化
                  → 预期切换到新方向
  emotion: 关注（调仓往往有预期差）
```

### 精炼包（L1）生成规则

每次完成投研输出后，自动生成精炼包（Markdown格式），包含：

```markdown
## [精炼包] {研究主题}
- **研究结论**：核心判断（一句话）
- **支撑逻辑**：2-3个关键论据
- **风险因素**：反向逻辑或主要风险
- **跟踪标记**：下次需验证的数据节点
- **生成时间**：YYYY-MM-DD
- **遗忘周期**：30d / 60d / 90d（按类型）
```

### 遗忘机制适配

| 记忆类型 | 遗忘周期 | 唤醒条件 |
|---------|---------|---------|
| 宏观指标标签 | 90天 | 数据发布日 |
| 板块跟踪 | 30天 | 板块出现异动 |
| 个股研究 | 60天 | 股价大幅波动 |
| 周期判断结论 | 季度 | 下一个数据验证节点 |
| 铁律/规范 | 365天 | 不自动唤醒 |

**遗忘方式**：非删除，是「透明度」衰减至零；关键词触发时可唤醒恢复。

## 四、工作流

| 工作流 | 说明 |
|-------|------|
| W2 | 每4小时推进：process → memory → compliance → log_result |
| **W9** | **每日 01:00 记忆整理**：memory_consolidator.py 自动跑（silent 脚本，不需要 LLM） |
| **W10（2026-07-04新增）** | **投研记忆注入**：市场数据/研究报告 → 自动提取标签 + 生成精炼包 |

### W9 详细流程

```
01:00 触发 memory_consolidate（silent=true）
  ↓
1. 读 L1（~/.openclaw/workspace/MEMORY.md）
2. 读 L2（skills/xy-inv-memory/data/shared/MEMORY.md）
3. 读 L3（skills/xy-inv-memory/data/openclaw/MEMORY.md）
  ↓
4. 按重要度分 4 类：铁律/规范/经验/临时
5. 去重（标题规范化后比较）
6. 过期判定（铁律 365d/规范 180d/经验 90d/临时 7d）
  ↓
7. 备份原文件 → _archive/memory_consolidation/YYYY-MM-DD_HHMMSS/
8. 重写 MEMORY.md（去掉过期+去重）
9. 归档内容 → _archive/.../YYYY-MM-DD_archived.md
10. 写日志 → logs/openclaw/memory_consolidation.log
```

### W10 投研记忆注入流程

```
接收投研输出（报告/分析/判断）
  ↓
1. 自动提取标签（jieba实体识别 + 投研关键词过滤）
   → 写入 data/shared/tags/{tag}.json
2. 生成精炼包
   → 写入 data/shared/refined/{topic}.md
3. 原始记录归档
   → 写入 data/openclaw/growth_tracking/YYYY-MM-DD.json
  ↓
透明度更新：该标签 visibility 恢复至 1.0
```

### W10 脚本使用示例

```bash
# 环境准备（只需各角色安装一次）
export CAPILLARY_REPO=/tmp/capillary-memory  # 小树
# 小马/小龙改为自己的路径，如 ~/capillary-memory

# 1. 标签提取（从投研文本提取标签 + 场景推理链）
python scripts/tag_extractor.py --text "M1高位回落，PPI回升至3.9%，央行降息预期升温"

# 2. 场景推理链查询（输入触发词，返回 forward/backward/emotion）
python scripts/scene_reasoning.py --keyword "M1高位回落"
python scripts/scene_reasoning.py --list  # 列出全部22个场景

# 3. 记忆写入（capillary-memory L0层）
export CAPILLARY_REPO=/tmp/capillary-memory
python scripts/memory_bridge.py --action remember \
  --tag "M1高位回落" \
  --content "M1在2026年3月触顶119320亿后小幅回落，企业活化资金意愿不强" \
  --importance 0.9

# 4. 记忆召回
export CAPILLARY_REPO=/tmp/capillary-memory
python scripts/memory_bridge.py --action recall --tag "M1"

# 5. 自动提取并记忆（一次性完成标签提取+记忆写入）
export CAPILLARY_REPO=/tmp/capillary-memory
python scripts/memory_bridge.py --action remember_auto \
  --text "M1高位回落，PPI回升至3.9%"

# 6. 记忆 consolidation（遗忘机制）
export CAPILLARY_REPO=/tmp/capillary-memory
python scripts/memory_bridge.py --action consolidate

# 7. 健康检查
export CAPILLARY_REPO=/tmp/capillary-memory
python scripts/memory_bridge.py --action health --session_group openclaw
```

> **注意**：所有脚本都从 skills/xy-inv-memory/ 目录下运行，路径自动适配。

## 五、对外接口

| 接口 | 说明 |
|-----|------|
| record_log() | 记录日志 |
| get_summary() | 获取汇总 |
| search_memory() | 搜索记忆 |
| consolidate_memory(args) | 调用 memory_consolidator.py；参数：--apply/--backup/--layer/--days |
| **extract_tags(text)**（2026-07-04新增） | 从文本自动提取投研标签（调用 tag_extractor.py） |
| **recall_tags(keyword)**（2026-07-04新增） | 回忆标签 + 触发场景推理链（调用 scene_reasoning.py） |
| **capillary_remember(tag, content, importance)**（2026-07-04新增） | 写入 L0 标签索引（调用 memory_bridge.py） |
| **capillary_recall(keyword)**（2026-07-04新增） | 从 L0 召回（调用 memory_bridge.py） |
| **generate_refined_package(topic, conclusion, logic, risks, follow_up)**（2026-07-04新增） | 生成 L1 精炼包 |

## 六、迭代记录自动整理

### 6.1 整理流程

```
收集迭代记录 → 提取关键变更 → 总结经验教训 → 生成迭代报告 → 更新记忆系统
     ↑                                                          |
     └──────────────────────────────────────────────────────────┘
```

### 6.2 迭代记录分类

| 记录类型 | 说明 | 提取内容 |
|---------|------|---------|
| **问题记录** | 遇到的问题及解决方法 | 问题描述、根因、解决方案 |
| **功能变更** | 新增或修改的功能 | 变更内容、影响范围、验证结果 |
| **优化记录** | 性能或流程优化 | 优化项、优化前、优化后 |
| **经验教训** | 总结的经验和教训 | 教训内容、适用场景、避免方法 |
| **决策记录** | 重要决策过程 | 决策内容、决策依据、决策结果 |

### 6.3 自动整理规则

| 规则 | 说明 | 执行方式 |
|-----|------|---------|
| **关键字提取** | 提取迭代记录中的关键信息 | NLP分析 |
| **分类汇总** | 按类型汇总记录 | 自动分类 |
| **去重合并** | 合并重复记录 | 相似度比对 |
| **重要度排序** | 按重要度排序 | 权重计算 |
| **趋势分析** | 分析迭代趋势 | 统计分析 |

### 6.4 迭代总结报告模板

```markdown
# 迭代总结报告 - YYYY-MM-DD

## 一、迭代概览
- 迭代周期：
- 完成任务数：
- 问题解决数：

## 二、关键变更
| 变更项 | 类型 | 影响 |
|-------|------|------|

## 三、问题总结
| 问题 | 根因 | 解决方案 | 状态 |
|-----|------|---------|------|

## 四、经验教训
- [教训1]
- [教训2]

## 五、改进建议
- [建议1]
- [建议2]

## 六、迭代趋势
- 趋势分析：
- 改进方向：
```

### 6.5 整理频率和触发条件

| 触发方式 | 条件 | 频率 |
|---------|------|------|
| **定时整理** | 固定时间触发 | 每周日 |
| **事件触发** | 完成专项后触发 | 按需 |
| **手动触发** | 用户主动触发 | 随时 |

### 6.6 迭代记录整理接口

| 接口 | 说明 | 功能 |
|-----|------|------|
| collect_iterations() | 收集记录 | 收集迭代记录 |
| extract_key_info() | 提取信息 | 提取关键信息 |
| generate_summary() | 生成报告 | 生成迭代总结报告 |
| update_memory() | 更新记忆 | 更新记忆系统 |

## 七、依赖脚本

| 脚本 | 说明 |
|------|------|
| `scripts/memory_consolidator.py` | 记忆整理主脚本（带 dry-run 默认） |
| `scripts/tag_extractor.py`（2026-07-04新增） | 投研标签自动提取 ✅ 已完成（SCENE-004） |
| `scripts/scene_reasoning.py`（2026-07-04新增） | 场景推理链匹配引擎 ✅ 已完成（SCENE-005） |
| `scripts/memory_bridge.py`（2026-07-04新增） | capillary-memory 调用封装层 ✅ 已完成（SCENE-006） |
