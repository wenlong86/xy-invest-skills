# 文件放置规范

## 一、核心原则

所有文件必须按照子技能架构进行组织，**禁止在顶级目录创建新文件夹**（除非经过向阳批准）。

## 二、文件分类与放置位置

### 📁 顶级目录允许的文件

| 文件 | 说明 | 是否允许 |
|-----|------|---------|
| `SKILL.md` | 主技能规范（必需） | ✓ |
| `README.md` | 快速入门（必需） | ✓ |
| `requirements.txt` | 依赖列表 | ✓ |
| `.gitignore` | Git忽略配置 | ✓ |
| `backup/` | 备份目录（只读） | ✓ |
| `skills/` | 子技能目录（必需） | ✓ |

### 📁 子技能目录结构

每个子技能必须遵循以下结构：

```
skills/xy-inv-xxx/
├── SKILL.md           # 子技能规范（必需）
├── scripts/           # 脚本文件
├── data/              # 数据文件
│   ├── shared/        # 公共数据（可选）
│   └── private/       # 私有数据（可选）
├── config/            # 配置文件
├── tests/             # 测试文件（可选）
└── docs/              # 文档（可选）
```

### 📦 文件分类映射表

| 文件类型 | 描述 | 应该放置的位置 | 负责人 |
|---------|------|--------------|--------|
| **数据获取** | 数据拉取、存储、探索 | `xy-inv-market-data/scripts/` | 🦞 小龙 |
| **报告生成** | 日报、周报、专项报告 | `xy-inv-report/scripts/` | 🦞 小龙 |
| **合规检查** | 风控、止损、验证 | `xy-inv-compliance/scripts/` | 🦞 小龙 |
| **策略研究** | 策略、回测、归因 | `xy-inv-strategy/scripts/` | 🐴 小马 |
| **标的分析** | 技术面、基本面、估值 | `xy-inv-stock-analysis/scripts/` | 🐴 小马 |
| **成长性分析** | 成长评估、运营分析 | `xy-inv-growth/scripts/` | 🐴 小马 |
| **学习成长** | 学习记录、知识积累 | `xy-inv-learning/scripts/` | 🐴 小马 |
| **流程规范** | SOP、架构设计 | `xy-inv-process/scripts/` | 🌳 小树 |
| **沟通协作** | 协作讨论、任务分配 | `xy-inv-communication/scripts/` | 🌳 小树 |
| **工具开发** | 辅助工具、配置管理 | `xy-inv-tools/scripts/` | 🌳 小树 |
| **记忆系统** | 工作记忆、迭代记录 | `xy-inv-memory/scripts/` | 🌳 小树 |
| **Trae记忆** | 对话记忆、长期记忆 | `xy-trae-mem0-memory/scripts/` | 🌳 小树 |

### 📊 数据文件分类

| 数据类型 | 描述 | 放置位置 |
|---------|------|---------|
| **自选股列表** | 标的池配置 | `xy-inv-market-data/data/shared/symbols.json` |
| **持仓历史** | 持仓记录 | `xy-inv-tools/data/shared/position_history/` |
| **模拟盘数据** | 影子账户 | `xy-inv-tools/data/shadow_account/` |
| **共享配置** | 统一配置 | `xy-inv-tools/data/shared/` |
| **策略参数** | 策略配置 | `xy-inv-strategy/config/` |
| **策略规则** | 规则定义 | `xy-inv-strategy/config/` |
| **报告存档** | 生成的报告 | `xy-inv-report/data/` |
| **学习记录** | 学习归档 | `xy-inv-learning/references/archive/` |

### 📋 专项工作规范

**什么是专项工作？**
- 针对特定问题的深入研究
- 需要跨角色协作的任务
- 有明确目标和时间限制的工作

**专项工作文件放置**：

| 专项类型 | 描述 | 放置位置 |
|---------|------|---------|
| 需求文档 | REQ-xxx.md | `xy-inv-process/data/shared/docs/projects/requirements/` |
| 问题追踪 | ISSUES_TRACKER.md | `xy-inv-compliance/data/shared/references/` |
| 项目状态 | PROJECT_STATUS.md | `xy-inv-process/data/shared/` |
| 路线图 | ROADMAP.md | `xy-inv-process/data/shared/` |
| 变更日志 | CHANGELOG.md | `xy-inv-process/data/shared/` |

### ❌ 禁止的操作

1. **禁止**在顶级目录创建 `modules/`、`scripts/`、`data/`、`config/` 等目录
2. **禁止**修改 `back-20260614/` 备份目录（只读）
3. **禁止**在子技能目录外存放业务代码
4. **禁止**在顶级目录创建无明确归属的文件

## 三、迁移指南

### 从备份目录迁移文件

```bash
# 示例：迁移策略规则到子技能
cp -r back-20260614/strategy_rules/* skills/xy-inv-strategy/config/

# 示例：迁移脚本到对应子技能
cp back-20260614/scripts/daily_report.py skills/xy-inv-report/scripts/
```

### 文件归属判断流程

```
用户创建/修改文件
       ↓
   判断文件类型
       ↓
   选择对应子技能
       ↓
   放置到正确目录
       ↓
   更新SKILL.md触发词（如需要）
```

## 四、常见问题

### Q: 不确定文件该放哪里怎么办？
**A:** 先放在 `xy-inv-process/data/shared/temp/` 临时目录，然后通知小树进行分类。

### Q: 需要跨子技能共享的数据怎么办？
**A:** 放在对应子技能的 `data/shared/` 目录下，并在 SKILL.md 中注明是共享数据。

### Q: 测试文件应该放哪里？
**A:** 放在对应子技能的 `tests/` 目录下。

---

> **执行原则**：当不确定时，先问再做！