# 文档大小规范

> **原则**：长期可维护性优先，避免文件无限膨胀
> **策略**：目录+明细拆分，索引表精简，明细文件独立

---

## 📊 大小阈值

| 级别 | 阈值 | 状态 | 处理方式 |
|------|------|------|---------|
| ✅ 正常 | < 50KB | 健康 | 无需处理 |
| ⚠️ 监控 | 50-100KB | 注意 | 规划拆分时间 |
| ❌ 警告 | 100-200KB | 严重 | 必须拆分 |
| 🔴 紧急 | > 200KB | 阻塞 | 立即拆分 |

---

## 📝 规范原则

### 1. 目录+明细拆分

**索引表**（目录）：只记录核心概要
- 版本号、日期、标题、负责人、状态、核心能力
- 控制在 50KB 以内

**明细文件**（子目录）：存放详细内容
- 升级内容、适配配置、验证方法、配套文档、回退方案
- 单个明细文件控制在 100KB 以内

**示例结构**：
```
data/shared/
├── ITERATION_LOG.md      # 索引表（<50KB）
└── iterations/           # 明细子目录
    ├── v3.3.0.md         # 单个明细（<100KB）
    ├── v3.2.0.md
    └── v3.1.0.md
```

### 2. 历史归档

超过 6 个月的记录应归档到 `archive/` 目录：
```
data/shared/
├── ITERATION_LOG.md      # 近6个月
├── iterations/           # 近6个月明细
└── archive/              # 超过6个月归档
    ├── iterations/       # 归档明细
    └── ITERATION_LOG.md  # 归档索引
```

### 3. 检查机制

定期运行大文件检查器：
```bash
python skills/xy-inv-compliance/scripts/checker/large_file_checker.py
```

---

## 🔄 当前待处理大文件

| 文件 | 大小 | 行数 | 状态 | 建议处理时间 |
|------|------|------|------|-------------|
| `openclaw/ISSUES_TRACKER.md` | 191KB | 3385 | ⚠️ 警告 | 本周 |
| `hermes/ISSUES_TRACKER.md` | 157KB | 2756 | ⚠️ 警告 | 本周 |
| `xy-inv-process/ISSUES_TRACKER.md` | 120KB | 2119 | ⚠️ 警告 | 本周 |
| `daily_learning_2026-05-30_to_2026-06-06.md` | 107KB | 2411 | ⚠️ 警告 | 下周 |
| `STATUS_DASHBOARD.md` | 92KB | 1721 | ℹ️ 监控 | 下下周 |
| `PROJ-007-技能拆分专项.md` | 83KB | 1890 | ℹ️ 监控 | 下下周 |

---

## 📋 拆分计划

### 阶段1：ISSUES_TRACKER.md 拆分（本周）

**目标**：将三个 ISSUES_TRACKER.md 拆分为目录+明细结构

**步骤**：
1. 在 `data/openclaw/`、`data/hermes/`、`data/shared/` 下创建 `issues/` 子目录
2. 将每个 ISSUE 的详细记录拆分为独立文件：`issues/ISSUE-001.md`、`issues/ISSUE-002.md`、...
3. 主文件 `ISSUES_TRACKER.md` 只保留索引表
4. 更新所有引用路径

### 阶段2：其他大文件处理（下周）

**目标**：处理 daily_learning 和 STATUS_DASHBOARD

**步骤**：
1. daily_learning：按日期拆分为每日独立文件
2. STATUS_DASHBOARD：拆分为概览+各模块独立文件

### 阶段3：建立自动化检查（持续）

**目标**：每周自动检查大文件

**步骤**：
1. 添加 cron 任务：每周运行大文件检查器
2. 检查结果自动发送到团队
3. 超过阈值的文件自动创建 ISSUE

---

*本规范由小树于2026-07-04建立*
