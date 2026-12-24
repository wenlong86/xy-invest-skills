# PROJ-007-实施-文件迁移方案

**状态**: 执行中  
**负责人**: 🌳 小树  
**创建时间**: 2026-06-14  
**所属专项**: [PROJ-007-技能拆分专项.md](PROJ-007-技能拆分专项.md)

---

## 📋 迁移目标

1. **分析 deprecated_20260614 中的文件**，找出有用文件迁移到对应子技能
2. **清理空文件夹**
3. **迁移数据库文件**到对应子技能目录

---

## 🔍 deprecated_20260614 文件分析

### 一、配置文件（需要迁移）

| 文件 | 目标子技能 | 说明 |
|-----|-----------|------|
| `config/openclaw/cron_config_小树建议_20260613.md` | `xy-inv-process` | 定时任务配置建议 |
| `config/hermes/cron_config_小树建议_20260613.md` | `xy-inv-process` | 定时任务配置建议 |

### 二、参考文档（需要迁移）

| 文件 | 目标子技能 | 说明 |
|-----|-----------|------|
| `references/archive/daily_learning_2026-05-30_to_2026-06-06.md` | `xy-inv-learning` | 学习记录归档 |
| `references/khquant-skill-analysis.md` | `xy-inv-learning` | 技能分析参考 |

### 三、测试文件（需要迁移）

| 文件 | 目标子技能 | 说明 |
|-----|-----------|------|
| `tests/run_all_tests.py` | 主技能根目录 | 测试运行器 |
| `tests/integration_test.py` | 主技能根目录 | 集成测试 |
| `tests/__init__.py` | 主技能根目录 | 测试包初始化 |
| `tests/unit/__init__.py` | 主技能根目录 | 单元测试包 |

### 四、Common模块（需要迁移）

| 文件 | 目标位置 | 说明 |
|-----|---------|------|
| `common/__init__.py` | 主技能 `common/` | 公共模块 |
| `common/.gitignore` | 主技能 `common/` | Git忽略配置 |

### 五、GitHub任务模板（需要迁移）

| 文件 | 目标子技能 | 说明 |
|-----|-----------|------|
| `.github/STRATEGY_BACKTEST_TASK.md` | `xy-inv-strategy` | 策略回测任务模板 |
| `.github/BACKTEST_ITERATION_TASK.md` | `xy-inv-strategy` | 回测迭代任务模板 |
| `.github/FUTU_TASK.md` | `xy-inv-market-data` | 富途任务模板 |

### 六、推送记录（归档，无需迁移）

| 文件 | 说明 |
|-----|------|
| `pushed/*.pushed` | 历史推送记录，已归档，无需迁移 |

### 七、备份数据（归档，无需迁移）

| 文件 | 说明 |
|-----|------|
| `backup/daily/20260501_133506/` | 历史备份数据，已归档 |

### 八、废弃脚本（无需迁移）

| 文件 | 说明 |
|-----|------|
| `deprecated/scripts/data/*.py` | 已废弃的数据拉取脚本 |

---

## 📂 空文件夹清理

| 空文件夹 | 处理方式 |
|---------|---------|
| `./logs/hermes/daily_progress/hermes` | 删除 |
| `./scripts/futu` | 删除 |
| `./mem0_memories` | 删除 |
| `./deprecated/archived_docs` | 删除 |
| `.git/objects/info` | 保留（Git系统目录） |
| `.git/refs/tags` | 保留（Git系统目录） |

---

## 🗄️ 数据库文件迁移

| 文件 | 目标子技能 | 说明 |
|-----|-----------|------|
| `futu_local/cache/futu_cache_full.db` | `xy-inv-market-data/data/` | 富途缓存数据库 |
| `data/openclaw/investment_brain.db` | `xy-inv-market-data/data/` | 投资大脑主数据库 |

---

## 📝 迁移步骤

```bash
# 1. 创建子技能数据目录
mkdir -p skills/xy-inv-process/data/config/
mkdir -p skills/xy-inv-learning/data/references/
mkdir -p skills/xy-inv-strategy/data/templates/
mkdir -p skills/xy-inv-market-data/data/

# 2. 迁移配置文件
cp deprecated_20260614/config/openclaw/cron_config_小树建议_20260613.md skills/xy-inv-process/data/config/
cp deprecated_20260614/config/hermes/cron_config_小树建议_20260613.md skills/xy-inv-process/data/config/

# 3. 迁移参考文档
cp deprecated_20260614/references/archive/daily_learning_2026-05-30_to_2026-06-06.md skills/xy-inv-learning/data/references/
cp deprecated_20260614/references/khquant-skill-analysis.md skills/xy-inv-learning/data/references/

# 4. 迁移测试文件（保持在根目录）
# tests/ 已经在根目录，无需迁移

# 5. 迁移GitHub任务模板
cp deprecated_20260614/.github/STRATEGY_BACKTEST_TASK.md skills/xy-inv-strategy/data/templates/
cp deprecated_20260614/.github/BACKTEST_ITERATION_TASK.md skills/xy-inv-strategy/data/templates/
cp deprecated_20260614/.github/FUTU_TASK.md skills/xy-inv-market-data/data/

# 6. 迁移数据库文件
mv futu_local/cache/futu_cache_full.db skills/xy-inv-market-data/data/
mv data/openclaw/investment_brain.db skills/xy-inv-market-data/data/

# 7. 清理空文件夹
rmdir logs/hermes/daily_progress/hermes
rmdir scripts/futu
rmdir mem0_memories
rmdir deprecated/archived_docs
```

---

## ✅ 迁移检查清单

- [ ] 配置文件已迁移到 xy-inv-process
- [ ] 参考文档已迁移到 xy-inv-learning
- [ ] GitHub任务模板已迁移到对应子技能
- [ ] 数据库文件已迁移到 xy-inv-market-data
- [ ] 空文件夹已清理
- [ ] 测试文件保持在根目录

---

**执行时间**: 2026-06-14
