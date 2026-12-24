# 文档结构规范

## 一、顶级目录文件精简原则

### 核心原则：顶级目录只保留**绝对必要**的入口文件，具体业务文档下沉到子技能

### 当前顶级文件分析

| 文件 | 当前状态 | 是否必要 | 建议位置 | 说明 |
|-----|---------|---------|---------|------|
| `SKILL.md` | ✅ 存在 | **必需** | 顶级 | 主技能规范，核心原则、角色分工、协作机制 |
| `README.md` | ✅ 存在 | **必需** | 顶级 | 快速入门，架构概览 |
| `WORKFLOW.md` | ✅ 存在 | **必需** | 顶级 | 工作流编排，子技能配合流程 |
| `MIGRATION_PLAN.md` | ❌ 已删除 | 临时 | 顶级（迁移完成后删除） | 迁移进度跟踪，2026-07-04 迁移完成后删除 |
| `FILE_PLACEMENT_GUIDE.md` | ✅ 存在 | 建议保留 | 顶级或xy-inv-process | 文件放置规范 |

### 备份目录中的顶级文件分析

| 文件 | 是否需要迁移 | 建议位置 | 说明 |
|-----|---------|---------|------|
| `CHANGELOG.md` | 需要 | `xy-inv-process/data/shared/` | 变更日志 |
| `MEMORY.md` | 需要 | `xy-trae-mem0-memory/data/` | 记忆系统说明 |
| `PROJECT_STATUS.md` | 需要 | `xy-inv-process/data/shared/` | 项目状态报告 |
| `ROADMAP.md` | 需要 | `xy-inv-process/data/shared/` | 路线图规划 |

### 顶级目录最终建议结构

```
skills/xy-investment-brain/
├── SKILL.md                    # 必需：核心原则与协作机制
├── README.md                   # 必需：快速入门
├── WORKFLOW.md                 # 必需：工作流编排
├── FILE_PLACEMENT_GUIDE.md     # 建议：文件放置规范
├── back-20260614/             # 备份目录（只读）
└── skills/                     # 子技能目录
```

---

## 二、docs目录文件迁移规划

### 备份目录 docs/ 结构分析

```
docs/
├── collaboration/              # 协作规范 → xy-inv-communication
├── owner/                      # Owner职责 → xy-inv-process
├── projects/                   # 专项项目 → xy-inv-process
├── learning/                   # 学习资料 → xy-inv-learning
├── data_source_research/       # 数据源研究 → xy-inv-market-data
├── reports/                    # 报告模板 → xy-inv-report
└── references/                 # 参考文档 → 对应子技能
```

### 迁移映射表

| 原始路径 | 目标子技能 | 说明 |
|---------|----------|------|
| `docs/collaboration/*` | `xy-inv-communication/docs/` | Git规范、任务派活、角色Review、需求记录 |
| `docs/owner/*` | `xy-inv-process/docs/` | OWNER_CHECKLIST、问题跟踪闭环、专项管理 |
| `docs/projects/*` | `xy-inv-process/data/shared/docs/projects/` | PROJ-xxx专项文档 |
| `docs/learning/*` | `xy-inv-learning/docs/` | 学习记录、研究报告 |
| `docs/data_source_research/*` | `xy-inv-market-data/docs/` | 数据源研究文档 |
| `docs/reports/*` | `xy-inv-report/docs/` | 报告模板、格式规范 |
| `docs/LEARNING_REPORT_INDEX.md` | `xy-inv-learning/data/` | 学习报告索引 |
| `docs/QUICK_REFERENCE_LOG_TASK.md` | `xy-inv-process/docs/` | 快速参考 |
| `docs/database_schema.sql` | `xy-inv-market-data/docs/` | 数据库schema |

---

## 三、精简执行计划

### 第一步：清理顶级目录（已完成）

当前顶级目录已清理，只保留必要文件：
- ✅ 删除了 `modules/`、`scripts/`、`data/`、`config/` 等目录
- ✅ 保留了核心入口文件

### 第二步：迁移备份中的文档（待执行）

| 任务 | 状态 |
|-----|------|
| 迁移 collaboration → xy-inv-communication | ⏳ |
| 迁移 owner → xy-inv-process | ⏳ |
| 迁移 projects → xy-inv-process | ⏳ |
| 迁移 learning → xy-inv-learning | ⏳ |
| 迁移 data_source_research → xy-inv-market-data | ⏳ |
| 迁移 reports → xy-inv-report | ⏳ |

### 第三步：迁移完成后的清理

- ✅ 删除 `MIGRATION_PLAN.md`（2026-07-04 已完成）
- 考虑将 `FILE_PLACEMENT_GUIDE.md` 合并到 `SKILL.md` 或放到 `xy-inv-process`

---

## 四、子技能文档结构规范

每个子技能应遵循以下文档结构：

```
skills/xy-inv-xxx/
├── SKILL.md           # 子技能规范（必需）
├── docs/              # 业务文档（可选）
│   ├── guides/        # 使用指南
│   ├── specs/         # 技术规格
│   └── templates/     # 模板文件
└── data/              # 数据文件
    └── shared/        # 共享数据
```

---

## 五、协作规范迁移说明

原 `docs/collaboration/` 中的文件迁移说明：

| 文件 | 目标位置 | 说明 |
|-----|---------|------|
| 规范_协作_Git提交规范.md | `xy-inv-communication/docs/` | Git提交规范 |
| 规范_协作_任务派活流程.md | `xy-inv-communication/docs/` | 任务分配流程 |
| 规范_协作_迭代前检查清单.md | `xy-inv-process/docs/` | 迭代检查 |
| 规范_协作_身份配置指南.md | `xy-inv-process/docs/` | 身份配置 |
| 规范_协作_角色Review.md | `xy-inv-communication/docs/` | 角色评审 |
| 规范_协作_闲聊录规范.md | `xy-inv-communication/docs/` | 沟通规范 |
| 规范_协作_开发规范.md | `xy-inv-process/docs/` | 开发规范 |
| 规范_协作_需求记录.md | `xy-inv-process/docs/` | 需求管理 |

---

> **原则总结**：顶级目录只保留入口级文件，具体业务文档下沉到对应子技能，保持结构清晰、职责明确。