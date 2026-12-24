# MEMORY.md - 长期记忆

## ☁️ 云环境记录

- **平台**：腾讯云 OpenClaw 托管版（云托管/Serverless）
- **记忆**：已启用腾讯云 Mem0 向量记忆（云端托管）
- **上下文压缩**：0.8（云控制台配置，满80%再压缩）

## 🔧 固定操作

### 记忆命令（腾讯云 Mem0）
- `memory_status` - 检查Mem0连接状态
- `memory_store` - 手动存关键信息
- `memory_search` - 语义查记忆
- `memory_list` - 看所有记忆
- `memory_delete` - 删除无用记忆

### 腾讯云配置操作
1. **插件管理** → 启用 Mem0 → 重启网关
2. **文件管理** → 维护 SOUL.md、USER.md、MEMORY.md
3. **配置** → 设置 context.compaction_threshold=0.8

## ⚠️ 重要提醒：主动使用记忆工具

**每次会话开始时**：
- ✅ 我会看到 MEMORY.md、USER.md、SOUL.md（自动加载）
- ✅ 主动使用 `tdai_memory_search` 搜索相关记忆
- ✅ 主动检查 MEMORY.md 中的项目进展

**每次会话结束时**：
- ✅ 主动提炼 1~3 条关键记忆
- ✅ 使用 `tdai_memory_search` 或更新 MEMORY.md 保存记忆
- ✅ 不要等用户提醒，要主动执行

## ⚠️ 重要规范：向阳投资大脑项目文件管理（2026-06-13向阳强调）

**核心原则**：
- ✅ 所有向阳投资大脑相关的文件都放在技能目录：`skills/xy-investment-brain/`
- ✅ 使用Git管理（远程仓库：git@github.com:wenlong86/xy-investment-brain.git）
- ❌ **绝对禁止**放在根目录（`workspace/config/`、`workspace/docs/`、`workspace/MEMORY.md`等）

**适用范围**：
- 配置文件（config/）
- 文档文件（docs/）
- 脚本文件（scripts/）
- 模块代码（modules/）
- 数据文件（data/）
- 记忆文件（MEMORY.md）
- 所有向阳投资大脑相关内容

**Git管理要求**：
- ✅ 所有改动都要提交到向阳投资大脑仓库
- ✅ 推送到远程：`git push origin openclaw`
- ✅ 供小树/向阳review

**错误示例**：
- ❌ `workspace/config/openclaw/cron_config.json`（错误，不会被Git管理）
- ❌ `workspace/docs/records/reports/xxx.md`（错误，不会被Git管理）
- ❌ `workspace/MEMORY.md`（错误，不会被Git管理）
- ✅ `workspace/skills/xy-investment-brain/config/openclaw/cron_config.json`（正确）
- ✅ `workspace/skills/xy-investment-brain/docs/records/reports/xxx.md`（正确）
- ✅ `workspace/skills/xy-investment-brain/MEMORY.md`（正确）

**如何避免放错位置**：
1. ✅ **创建文件前**，先确认路径包含`skills/xy-investment-brain/`
2. ✅ **写文件时**使用绝对路径：`/root/.openclaw/workspace/skills/xy-investment-brain/...`
3. ✅ **提交前检查**：`git status`，确保在技能目录下
4. ✅ **推送前检查**：`git push origin openclaw`，确保在向阳投资大脑仓库

**刚才的错误案例（2026-06-13）**：
- ❌ 在`workspace/config/openclaw/`创建了cron_prompts.md（错误）
- ❌ 在`workspace/docs/records/reports/`创建了说明文档（错误）
- ❌ 在`workspace/MEMORY.md`记录了规范（错误）
- ✅ 已修正：移动到`skills/xy-investment-brain/`下，并提交Git

---

## ⚠️ 重要原则：AI完全自主推进模式（2026-06-13向阳强调）

**核心要求**：
1. ✅ 能自己搞定的自己推动，不要问向阳
2. ✅ 只有特别无法搞定的事情才需要向阳确认
3. ✅ 每次修复都要记录下来
4. ✅ 向阳只是来简单的，不要事事都问他

**适用范围**：
- 所有技术问题修复
- 所有流程优化
- 所有代码改动

**首次实践案例（2026-06-13）**：
- ✅ 问题：模拟盘API key被截断，导致编码错误
- ✅ 修复：从crontab恢复完整key，修正.env.local
- ✅ 同步：成功同步6只持仓到本地数据库
- ✅ 验证：数据已更新到最新（2026-06-13 10:50）

**第二次实践案例（2026-06-13）**：
- ✅ 问题：每4小时任务只检查不推进，PROJ-006超期7天
- ✅ 修复：立即发送QQ消息提醒，更新专项文档，提交Git
- ✅ 沉淀：定时任务配置同步到cron_config.json，明确5大核心原则
- ✅ 验证：下次每4小时任务会真正推进，不再只检查报告

---

## 📚 技能架构学习与改造沉淀（2026-06-19）

### 一、学习来源

| 来源 | 内容 | 参考文件 |
|-----|------|---------|
| **khquant-skill 分析** | 意图路由机制、安全分级、命令回显、结果解读模板 | `skills/xy-inv-learning/data/shared/references/khquant-skill-analysis.md` |
| **小龙业界调研** | 四层渐进式上下文加载、按能力拆分原则、Skills+Sub-agents模式 | `skills/xy-inv-learning/data/shared/references/2026-06-14_小龙业界调研学习报告.md` |

### 二、核心设计模式（已落地）

#### 1. 渐进式上下文加载

| 加载层 | 内容 | Token数 | 加载时机 |
|-------|------|---------|---------|
| **Layer 1** | YAML front matter（触发词） | ~100 | 搜索时 |
| **Layer 2** | 核心指令（主SKILL.md前50行） | ~500 | 激活时 |
| **Layer 3** | 子技能SKILL.md | 按需 | 需要时 |
| **Layer 4** | 参考文档（PROJ-007等） | 按需 | 需要时 |

**核心价值**：搜索时不膨胀上下文，激活时才加载更多内容，按需加载避免浪费

#### 2. 意图路由表

| 用户意图关键词 | 路由到子技能 | 参考文档 |
|--------------|-------------|---------|
| 行情、数据、信号、K线、自选股 | `skills/xy-inv-market-data/SKILL.md` | - |
| 报告、日报、晚报、周报、推送 | `skills/xy-inv-report/SKILL.md` | - |
| 规范、检查、合规、验证、止损 | `skills/xy-inv-compliance/SKILL.md` | PROJ-007 |
| 策略、回测、归因、迭代 | `skills/xy-inv-strategy/SKILL.md` | - |
| 分析、标的、技术面、资金面、基本面 | `skills/xy-inv-stock-analysis/SKILL.md` | - |
| 成长、成长性、追踪 | `skills/xy-inv-growth/SKILL.md` | - |
| 学习、知识、研究 | `skills/xy-inv-learning/SKILL.md` | - |
| 流程、规范、SOP、架构、专项 | `skills/xy-inv-process/SKILL.md` | PROJ-007 |
| 沟通、协作、讨论 | `skills/xy-inv-communication/SKILL.md` | - |
| 工具、推送、辅助 | `skills/xy-inv-tools/SKILL.md` | - |
| 记忆、日志、记录 | `skills/xy-inv-memory/SKILL.md` | - |
| Trae记忆、对话记忆 | `skills/xy-trae-mem0-memory/SKILL.md` | - |

#### 3. 规范读取规则（强制！）

| 场景 | 必须读取的规范 |
|-----|---------------|
| 创建新脚本/目录 | `skills/xy-inv-process/data/shared/docs/projects/PROJ-007-技能拆分专项【最终定稿】.md` 第十二章 |
| 修改子技能结构 | 对应子技能的 `SKILL.md` + PROJ-007 |
| 提交代码前 | `skills/xy-inv-process/data/shared/docs/projects/PROJ-007-技能拆分专项【最终定稿】.md` 第四章 |

### 三、架构规范强制约束

> **唯一原则：所有业务能力必须在子技能内，主技能只做全局规范和串联**

#### 主技能禁止包含
- ❌ 具体的业务脚本（数据拉取、分析、报告生成等）
- ❌ 业务数据文件（.json、.txt、.db等）
- ❌ 定时任务配置
- ❌ 业务模块代码

#### 子技能闭环要求（每个子技能必须包含）

| 组成部分 | 说明 |
|---------|------|
| **SKILL.md** | 子技能规范 |
| **scripts/** | 脚本代码 |
| **data/** | 数据目录（按角色区分：openclaw/hermes/shared） |
| **config/** | 配置（定时任务等） |

#### 目录命名强制规则

| 规则 | 正确示例 | 错误示例 |
|-----|---------|---------|
| 子技能目录 | `skills/xy-inv-xxx/` | ❌ `skills/xy_inv_xxx`（文件） |
| 数据目录 | `skills/xy-inv-xxx/data/openclaw/` | ❌ `skills/xy-inv-xxx/push_queue/` |
| 根目录 | 禁止：`push_queue/`、`common/`、`reports/` | - |

### 四、待处理问题

| 编号 | 问题 | 负责人 | 状态 |
|-----|------|--------|------|
| ISSUE-030 | 删除 `skills/xy_inv_xxx` 文件 | 🚧 小龙 | ✅ 已完成（2026-06-19） |
| ISSUE-032 | 迁移 `skills/xy-inv-xxx/push_queue/` 到规范路径 | 🚧 小龙小马 | ✅ 已完成（2026-06-19） |

### 五、改造成果

| 改造项 | 说明 |
|-------|------|
| 主SKILL.md重构V3 | 渐进式上下文加载 + 意图路由表 + 规范读取规则 |
| PROJ-007更新 | 添加第十二章《目录规范强制约束V2》 |
| ISSUE跟踪更新 | 新增ISSUE-030/031/032 |

### 六、目录规范整顿记录（2026-06-19）

> **迭代编号**：ITER-20260619-01

#### 整顿前问题

| 问题类型 | 数量 | 详情 |
|---------|------|------|
| 违规文件 | 11个 | `skills/xy_inv_*` 格式文件（误操作产物） |
| 独立push_queue目录 | 2个 | `xy-inv-compliance/push_queue/`、`xy-inv-tools/push_queue/` |
| 根目录违规目录 | 5个 | `push_queue/`、`reports/`、`config/`、`data/`、`logs/` |
| 废弃目录 | 1个 | `deprecated/` |

#### 整顿方案

| 方案 | 操作 | 文件数 |
|-----|------|--------|
| **方案A** | 删除违规文件 | 12个 |
| **方案B** | 迁移子技能内push_queue到`data/openclaw/_push/queue/` | 70+ |
| **方案C** | 迁移根目录违规内容到对应子技能 | 36个 |
| **方案D** | 迁移根目录文档到`xy-inv-process/data/shared/` | 4个 |

#### 整顿后根目录结构

```
xy-investment/
├── back-20260614/          # 备份目录（只读）
├── skills/                  # ✅ 子技能目录（12个子技能）
├── .gitignore
├── README.md
├── requirements.txt
└── SKILL.md                 # ✅ 主技能入口
```

#### 关键规范更新

| 规范项 | 更新内容 |
|-------|---------|
| 子技能命名 | 只允许 `xy-inv-xxx` 格式 |
| push_queue位置 | 必须在 `data/openclaw/_push/queue/` |
| 根目录禁止 | 禁止 `push_queue/`、`common/`、`reports/`、`data/`、`logs/`、`config/` |
| 文档归属 | 流程类文档归 `xy-inv-process/data/shared/` |

#### 迭代记录要求

> **重要**：以后每次目录结构变更或规范更新，都必须在此文件记录：
> 1. 添加到 `ITERATION_TRACKER.md` 的迭代记录表
> 2. 更新 `MEMORY.md` 的相关章节
> 3. 提交代码到三个分支（openclaw、hermes、trae-dev）

---

## 七、沉淀闭环流程（2026-06-19）

### 7.1 闭环流程图

```
发现问题 → 记录问题 → 制定方案 → 实施改造 → 检查验证 → 更新规范 → 沉淀记录
   ↑                                                          |
   └──────────────────────────────────────────────────────────┘
```

### 7.2 闭环各环节职责

| 环节 | 操作 | 负责人 | 工具/文件 |
|-----|------|--------|----------|
| **发现问题** | 运行合规检查脚本 | 所有人 | `directory_compliance_checker.py` |
| **记录问题** | 创建 ISSUE | 发现人 | `ISSUES_TRACKER.md` |
| **制定方案** | 分析问题、制定改造方案 | 负责人 | 讨论确定 |
| **实施改造** | 执行方案、迁移/删除文件 | 负责人 | Git操作 |
| **检查验证** | 再次运行合规检查 | 负责人 | `directory_compliance_checker.py` |
| **更新规范** | 更新 PROJ-007/SKILL.md | 小树 | PROJ-007、SKILL.md |
| **沉淀记录** | 更新迭代记录和记忆 | 小树 | `ITERATION_TRACKER.md`、`MEMORY.md` |

### 7.3 强制检查时机

| 时机 | 检查方式 | 负责人 |
|-----|---------|--------|
| 代码提交前 | 运行 `python skills/xy-inv-compliance/scripts/checker/directory_compliance_checker.py` | 提交者 |
| 每4小时任务 | 自动执行合规检查 | 定时任务 |
| 每日总结 | 汇总合规状态 | 日报生成 |

### 7.4 检查脚本使用方式

```bash
# 运行目录规范检查
python skills/xy-inv-compliance/scripts/checker/directory_compliance_checker.py

# 返回值：
# 0 = 合规（无违规）
# 1 = 存在违规
```

### 7.5 违规处理优先级

| 优先级 | 违规类型 | 处理时限 |
|-------|---------|---------|
| P0 | 🔴 ROOT_DIR_VIOLATION | 立即处理 |
| P0 | 🔴 SUB_SKILL_FILE_VIOLATION | 立即处理 |
| P0 | 🔴 PUSH_QUEUE_LOCATION_VIOLATION | 立即处理 |
| P1 | 🟡 SUB_SKILL_NAMING_VIOLATION | 24小时内 |
| P2 | ⚠️ SUB_SKILL_INIT_FILE | 下次整理时 |
| P2 | ⚠️ DATA_ROLE_VIOLATION | 下次整理时 |

### 7.6 沉淀记录模板

每次完成规范变更后，按以下模板记录：

```
## ITER-YYYYMMDD-NN: 目录规范变更

### 变更原因
描述为什么需要变更

### 变更内容
| 操作 | 源路径 | 目标路径 | 文件数 |
|-----|-------|---------|--------|
| 迁移/删除/创建 | - | - | - |

### 验证结果
✅ 合规检查通过（0违规）

### 规范更新
- PROJ-007: 章节更新
- SKILL.md: 章节更新
```

---

### 八、2026-06-20 沉淀闭环

#### 1. 小龙小马职责拆分（ISSUE-044）

| 角色 | 每4小时推进 | 学习任务 |
|-----|-----------|---------|
| 🦞小龙 | 统一代码合并+目录巡检+ISSUE推进 | 数据源探索、工具效率优化、规范学习 |
| 🐴小马 | 只做ISSUE推进 | 技术指标学习、市场复盘、周末总结 |

**Token节省**：约17,500 tokens/天（50%）

#### 2. 提示词精简原则

| 原则 | 说明 |
|-----|------|
| **核心流程** | 提示词只写主要节点，不写详细步骤 |
| **引用规范** | 详细流程引用 `规范_定时任务_通用流程.md` |
| **抽象描述** | 不硬编码具体ISSUE编号、具体路径 |
| **适配多场景** | 提示词应适配多种情况，不写具体细节 |

#### 3. 备份文件夹禁止引用规范（PROJ-007第十三章）

| 要求 | 说明 |
|-----|------|
| **禁止引用备份文件夹** | 定时任务和脚本不能引用 `back-*/` 等备份文件夹 |
| **备份文件夹仅存档** | 仅供历史参考，不应被任何活跃代码引用 |
| **发现引用立即整改** | 如果发现脚本引用备份文件夹，立即修改为正确路径 |

#### 4. .gitignore原则更新

| 原则 | 说明 |
|-----|------|
| **只忽略行情数据大DB** | `investment_brain.db`（48MB）不入库 |
| **其他小DB都纳入git管理** | `analysis.db`、`individual_indicators.db`等 |
| **不符合规范的目录不忽略** | 让问题暴露，通过 `directory_compliance_checker.py` 检查整改 |

#### 5. 已消除的备份文件夹引用

| 原引用 | 新引用 |
|-------|-------|
| `back-20260614/docs/records/reports/2026-06-14_小龙业界调研学习报告.md` | `skills/xy-inv-learning/data/shared/references/2026-06-14_小龙业界调研学习报告.md` |

---

## 第九章：2026-06-20 目录规范修复沉淀

#### 1. 修复内容

| 问题 | 修复方式 | 状态 |
|------|---------|------|
| `skills/data/stop_loss_config.json` | 删除冗余（与xy-inv-compliance/data/stop_loss_config.json重复） | ✅ 已修复 |
| `skills/data/` 空目录 | 删除 | ✅ 已修复 |
| 根目录 `logs/` 不合规 | 登记ISSUE-049，小龙排查修复 | 🚧 待处理 |

#### 2. 当前目录合规状态

| 检查项 | 结果 |
|--------|------|
| 违规项 | 2项（logs/、skills/data/） |
| 警告项 | 17项（__init__.py非必需、data/下目录命名不规范） |
| 根目录logs/ | 仍有旧文件，已记录给小龙 |

#### 3. 小龙待处理项

| 编号 | 任务 | 截止 |
|------|------|------|
| ISSUE-048 | timeout优化方案实施 | 2026-06-22 |
| ISSUE-049 | 根目录logs/排查修复 | 2026-06-22 |

#### 4. 小马待处理项

| 编号 | 任务 | 截止 |
|------|------|------|
| SUGG-009 | 提示词精简（~450→80字符） | 2026-06-22 |
| SUGG-010 | 学习任务提示词精简（~180→40字符） | 2026-06-22 |

---



---

## 铁律：规范检测只暴露问题，不做处理（2026-06-28 17:16 向阳确认）

---

## 规范：growth_tracking 正确位置（2026-06-28 小龙统一）

**标准位置**：`skills/xy-inv-growth/data/openclaw/growth_tracking/`

**历史遗留**：小龙早期把 growth 记录散放在 `skills/xy-inv-memory/data/openclaw/growth_tracking/`，已于 2026-06-28 归档到 `xy-inv-growth/.../archive/`

**规范**：所有角色（小龙/小马/小树）的 growth_tracking 统一写入 `skills/xy-inv-growth/data/openclaw/growth_tracking/`

**为什么是 xy-inv-growth**：该 skill 专门负责成长追踪，其他 skill 不应自行管理成长记录。



> **【核心铁律】2026-06-28 17:16 向阳确认**
>
> 规范检测的职责是**发现问题、登记 ISSUE、通知责任人**。
> **绝对不做：修复脚本、替责任人处理、推动修复闭环。**
>
> 检查者 ≠ 修复者（司法线 ≠ 运营线，职责分离）。

**为什么这条原则重要**：
- 检查者了解全局但不一定了解每个子技能的细节，修复可能引入新问题
- 修复动作会让 ISSUE 记录失真（不知道是谁修了什么问题）
- 运营线有每4小时推进机制，修复会由责任人按时处理

**适用范围**：小龙/小马所有规范检测任务（PROJ-012 #18 及所有监督线任务）

**例外**：发现立即危险（如密钥泄露、破坏性操作）可先行阻断，再登记 ISSUE。



_最后更新: 2026-06-28_


---

## 第十章：问题排查铁律与SOP（2026-07-04 向阳确认）

### 一、核心铁律（强制！必须刻入骨髓）

> **【铁律一】先记录，后跟进**
>
> 无论问题大小，**第一时间登记 ISSUE**，确保问题不丢失。
> 对话会遗忘，但 ISSUE 记录永存。

> **【铁律二】自己排查，自己修复**
>
> 小树发现问题后，会把问题提给责任人（小龙/小马），**自己排查原因**。
> 小树可以协助处理，但**责任必须由责任人承担**，必须深刻反思为什么会犯。

> **【铁律三】重复犯，加重处罚**
>
> 同一类型问题重复出现（如目录规范违规），记大过处理：
> - 首次违规：登记 ISSUE，限期整改
> - 二次违规：登记 ISSUE + 公开通报
> - 三次违规：登记 ISSUE + 通报 + 暂停权限，直到整改完成

> **【铁律四】修复后必须写反思**
>
> 每次修复问题后，必须在修复记录中写明：
> 1. 问题原因（为什么会发生）
> 2. 修复措施（怎么修的）
> 3. 预防措施（怎么避免再次发生）

### 二、问题排查SOP流程

```
发现问题 → 登记ISSUE → 通知责任人 → 责任人自查 → 制定方案 → 实施修复 → 验证 → 写反思
   ↑                                                     |
   └─────────────────────────────────────────────────────┘
```

### 三、排查步骤详解

| 步骤 | 操作 | 责任人 | 工具/文件 | 时限 |
|-----|------|--------|----------|------|
| **1. 发现问题** | 日常巡检/合规检查/用户反馈 | 小树/定时任务 | `directory_compliance_checker.py` | 即时 |
| **2. 登记ISSUE** | 在 `ISSUES_TRACKER.md` 记录 | 发现人 | `ISSUES_TRACKER.md` | 即时 |
| **3. 通知责任人** | 记录责任人字段，标注待处理 | 小树 | ISSUE记录 | 即时 |
| **4. 责任人自查** | 分析问题原因，定位代码/文件 | 小龙/小马 | Git日志、文件路径 | 2小时内 |
| **5. 制定方案** | 确定修复方案，明确操作步骤 | 小龙/小马 | 讨论确定 | 4小时内 |
| **6. 实施修复** | 执行修复，提交代码 | 小龙/小马 | Git操作 | 8小时内 |
| **7. 验证** | 运行合规检查，确认修复有效 | 小龙/小马 | `directory_compliance_checker.py` | 即时 |
| **8. 写反思** | 在修复记录中写明原因和预防措施 | 小龙/小马 | ISSUE更新 | 修复完成后 |

### 四、自查清单（小龙/小马必须掌握）

#### 小龙自查清单
| 检查项 | 命令/操作 | 标准 |
|-------|----------|------|
| 目录合规 | `python skills/xy-inv-compliance/scripts/checker/directory_compliance_checker.py` | 0违规 |
| 根目录文件 | `ls -la` | 仅允许：`.gitignore`、`README.md`、`requirements.txt`、`SKILL.md`、`back-*/` |
| 子技能结构 | `ls skills/xy-inv-*/` | 每个子技能必须有：`SKILL.md`、`scripts/`、`data/`、`config/` |
| 数据路径 | 检查所有脚本中的数据路径 | 必须是 `skills/xy-inv-xxx/data/openclaw/` 或 `skills/xy-inv-xxx/data/hermes/` |
| Git状态 | `git status` | 无未提交变更 |
| 分支同步 | `git log --oneline -5` | 本地与远程同步 |

#### 小马自查清单
| 检查项 | 命令/操作 | 标准 |
|-------|----------|------|
| 提示词精简 | 检查定时任务配置 | 核心流程描述，引用规范文件，不硬编码细节 |
| 学习任务 | 检查学习报告 | 按时完成，质量达标 |
| 记忆写入 | 检查记忆记录 | 写入正确位置，无冗余 |
| 分支同步 | `git log --oneline -5` | 本地与远程同步 |
| 合规检查 | `python skills/xy-inv-compliance/scripts/checker/directory_compliance_checker.py` | 0违规 |

### 五、违规处理机制

| 违规次数 | 处理方式 | 附加措施 |
|---------|---------|---------|
| **第1次** | 登记 ISSUE，限期整改 | 口头提醒 |
| **第2次** | 登记 ISSUE，限期整改 | 书面通报 |
| **第3次** | 登记 ISSUE，立即整改 | 暂停权限 + 向阳介入 |
| **第4次及以上** | 登记 ISSUE，暂停操作 | 向阳决策 |

### 六、常见违规类型与自查方法

| 违规类型 | 自查方法 | 修复方向 |
|---------|---------|---------|
| 根目录出现 `config/`、`data/`、`scripts/` | `ls -la` | 迁移到对应子技能 |
| 根目录出现 `AGENTS.md`、`SOUL.md`、`USER.md` 等 | `ls -la *.md` | 迁移到对应子技能的 `data/[role]/` |
| 子技能命名不符合 `xy-inv-xxx` | `ls skills/` | 重命名或确认特例 |
| push_queue 位置不正确 | `find skills/ -name push_queue` | 迁移到 `data/openclaw/_push/queue/` |
| 脚本引用备份文件夹 | `grep -r "back-" skills/` | 修改为正确路径 |

### 七、铁律执行监督

> **监督机制**：小树每日巡检时，会检查 ISSUE 处理状态和违规重复情况。
>
> **问责原则**：谁提交的代码，谁负责。通过 `git log` 追溯责任人。
>
> **执行标准**：所有小龙/小马的操作，必须符合本铁律。违反铁律者，按上述处理机制执行。

### 八、过程文档铁律（2026-07-04 向阳确认）

> **【铁律】长链路任务必须先落文档再执行**
> 
> AI agent对话记忆会丢失，文档才是永久记录。任何超过3步的任务，必须先创建规划文档。

#### 铁律内容

| 铁律条款 | 说明 |
|---------|------|
| **长链路必须先落文档** | 任务步骤超过3步，必须先创建规划文档，再开始执行 |
| **每个过程节点必须落文档** | 执行过程中，每个关键节点必须更新文档，记录进度 |
| **文档丢失 = 任务丢失** | 对话记录不可靠，文档才是唯一可信记录 |
| **优化报告必须按日期命名** | 便于追溯，格式：`YYYY-MM-DD_full_optimization_report.md` |

#### 标准流程（W6）

| 步骤 | 操作 | 产出物 | 时限 |
|-----|------|--------|------|
| 1 | 用户发起全面优化需求 | 需求描述 | 即时 |
| 2 | 创建日期命名的优化报告模板 | `YYYY-MM-DD_full_optimization_report.md` | 30分钟内 |
| 3 | 深度分析所有子技能 | 分析报告 | 按需 |
| 4 | 按第一性原则排序优化项 | 优化清单+优先级 | 1小时内 |
| 5 | 按优先级逐个执行优化 | 代码变更 | 按需 |
| 6 | 运行合规检查、验证效果 | 验证报告 | 即时 |
| 7 | 更新优化报告，总结经验 | 复盘记录 | 优化完成后 |

#### 文档存放位置

| 文档类型 | 存放位置 | 说明 |
|---------|---------|------|
| 全面优化报告 | `skills/xy-inv-growth/data/hermes/optimization_reports/` | 按日期命名 |
| 规划文档 | `skills/xy-inv-process/data/docs/projects/` | 专项规划 |
| ISSUE记录 | `skills/xy-inv-memory/data/openclaw/ISSUES_TRACKER.md` | 问题追踪 |
| 迭代记录 | `skills/xy-inv-memory/data/shared/iterations/` | 迭代日志 |


_Last updated: 2026-07-04_
