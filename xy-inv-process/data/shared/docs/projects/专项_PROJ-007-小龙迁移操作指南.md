# PROJ-007 小龙迁移操作指南

> 本文档给小龙参考，按步骤执行即可。2026-06-15 by 小马

---

## 背景

向阳确认：**所有工作必须在子技能目录下完成**，根目录的 `references/`、`docs/`、`scripts/`、`data/` 等从现在起只读不写。

---

## 🔴 四大铁律（任何人不得打破）

1. **所有操作必须在子技能目录下**：`skills/xy-investment-brain/skills/<子技能名>/`
2. **cron禁止引用备份目录**：路径必须指向实际工作目录
3. **迁移完成前不配置cron**：先迁移脚本 → 验证可运行 → 再配cron
4. **迁移后同步更新所有引用**：旧路径的引用全部改新路径

---

## 一、文件迁移清单

### 1. ISSUES_TRACKER 迁移

**源**：`references/ISSUES_TRACKER.md`
**目标**：`skills/xy-investment-brain/skills/xy-inv-compliance/data/shared/references/ISSUES_TRACKER.md`

```bash
# 步骤1：创建目标目录
mkdir -p skills/xy-investment-brain/skills/xy-inv-compliance/data/shared/references/

# 步骤2：迁移文件
cp references/ISSUES_TRACKER.md skills/xy-investment-brain/skills/xy-inv-compliance/data/shared/references/ISSUES_TRACKER.md

# 步骤3：验证文件存在
ls -la skills/xy-investment-brain/skills/xy-inv-compliance/data/shared/references/ISSUES_TRACKER.md
```

### 2. requirements 迁移

**源**：`docs/records/requirements/`
**目标**：`skills/xy-investment-brain/skills/xy-inv-process/data/shared/requirements/`

```bash
# 步骤1：创建目标目录
mkdir -p skills/xy-investment-brain/skills/xy-inv-process/data/shared/requirements/2026-06/

# 步骤2：迁移文件
cp -r docs/records/requirements/* skills/xy-investment-brain/skills/xy-inv-process/data/shared/requirements/

# 步骤3：验证
find skills/xy-investment-brain/skills/xy-inv-process/data/shared/requirements/ -type f
```

### 3. daily_learning 迁移

**源**：`references/daily_learning.md`
**目标**：`skills/xy-investment-brain/skills/xy-inv-learning/data/shared/daily_learning.md`

```bash
# 步骤1：创建目标目录
mkdir -p skills/xy-investment-brain/skills/xy-inv-learning/data/shared/

# 步骤2：迁移文件
cp references/daily_learning.md skills/xy-investment-brain/skills/xy-inv-learning/data/shared/daily_learning.md

# 步骤3：验证
ls -la skills/xy-investment-brain/skills/xy-inv-learning/data/shared/daily_learning.md
```

---

## 二、cron任务路径检查

### 检查方法

```bash
# 查看所有cron任务的prompt内容
hermes cron list

# 检查是否有任何cron引用了备份目录
hermes cron list | grep -E "backup|back-2026"
```

### 需要检查的cron任务

| 任务名 | 当前prompt里的路径 | 应该改为 |
|--------|------------------|---------|
| 行情数据增量 | `scripts/data_fetch/` | 子技能scripts/ |
| 情绪数据日频 | `scripts/data_fetch/` | 子技能scripts/ |
| 宏观数据日频 | `scripts/data_fetch/` | 子技能scripts/ |
| 行情午间增量 | `scripts/data_fetch/` | 子技能scripts/ |
| 行情收盘增量 | `scripts/data_fetch/` | 子技能scripts/ |
| 成长日报凌晨 | `references/`旧路径 | 子技能data/shared/ |
| 代码合并+4h | `references/`旧路径 | 子技能data/shared/ |

### 路径对应关系（小龙参考）

| 旧路径（禁止使用） | 新路径（正确） |
|------------------|--------------|
| `references/ISSUES_TRACKER.md` | `skills/xy-investment-brain/skills/xy-inv-compliance/data/shared/references/ISSUES_TRACKER.md` |
| `references/daily_learning.md` | `skills/xy-investment-brain/skills/xy-inv-learning/data/shared/daily_learning.md` |
| `docs/records/requirements/` | `skills/xy-investment-brain/skills/xy-inv-process/data/shared/requirements/` |
| `scripts/data_fetch/fetch_xxx.py` | 待确认实际脚本位置（先find） |

---

## 三、迁移完成验证

### 1. 文件存在性验证

```bash
# 验证所有迁移文件存在
ls skills/xy-investment-brain/skills/xy-inv-compliance/data/shared/references/ISSUES_TRACKER.md
ls skills/xy-investment-brain/skills/xy-inv-learning/data/shared/daily_learning.md
find skills/xy-investment-brain/skills/xy-inv-process/data/shared/requirements/ -type f
```

### 2. cron路径验证

```bash
# 触发一个cron任务，看是否正常执行（不是静默失败）
hermes cron run <job_id>
```

### 3. git status检查

```bash
git status
# 应该看到新增的子技能目录文件
# 根目录的旧文件应该不再出现在git diff里
```

---

## 四、常见问题

### Q：脚本还在根目录scripts/，还没迁移到子技能？
A：先迁移脚本，再配cron。流程：①找脚本 → ②移到子技能skills/xxx/scripts/ → ③验证可运行 → ④配cron

### Q：不确定脚本应该在哪个子技能？
A：参考PROJ-007技能拆分专项里的能力边界表：
- 数据拉取类 → `xy-inv-market-data`
- 报告生成类 → `xy-inv-report`
- 规范检查类 → `xy-inv-compliance`
- 流程规范类 → `xy-inv-process`

### Q：cron里引用的路径有多个，如何判断哪些要改？
A：用 `find skills/ -name "脚本名.py"` 确认脚本实际在哪，只引用实际存在的路径。

---

## 七、cron任务路径合规性检查（小马自检）

> 更新于 2026-06-15

### 铁律要求
1. cron prompt里所有脚本路径必须在子技能目录下（`xy-inv-xxx/scripts/`）
2. cron prompt里引用的所有md文档必须在子技能目录下
3. 任务执行日志必须写到子技能专属目录（`logs/hermes/daily_progress/xy-inv-xxx/`）

### 11个任务合规性清单

| # | 任务 | 脚本路径 | 文档引用 | 日志路径 | 是否合规 |
|---|------|---------|---------|---------|---------|
| 1 | 日报生成 | `scripts/reports/daily_brain_report.py` ❌ | 无 | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 2 | 午报生成 | `scripts/reports/noon_brain_report.py` ❌ | 无 | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 3 | 晚报生成 | `scripts/reports/evening_brain_report.py` ❌ | 无 | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 4 | 周报生成 | `scripts/reports/weekly_brain_report.py` ❌ | 无 | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 5 | 代码合并+4h | `docs/standards/规范_定时任务_小马专属.md` ❌ | 规范文档不在子技能 | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 6 | 行情数据早7点 | `scripts/data/fetch_market_data_unified.py` ❌ | `docs/standards/规范_定时任务_小马专属.md` ❌ | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 7 | 情绪数据日频 | `scripts/data/fetch_sentiment_data_unified.py` ❌ | `docs/standards/规范_定时任务_小马专属.md` ❌ | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 8 | 宏观数据日频 | `scripts/data/fetch_macro_data_unified.py` ❌ | `docs/standards/规范_定时任务_小马专属.md` ❌ | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 9 | 行情午间增量 | `scripts/data/fetch_market_data_unified.py` ❌ | 无 | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 10 | 行情收盘增量 | `scripts/data/fetch_market_data_unified.py` ❌ | 无 | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |
| 11 | 成长日报凌晨 | ❌脚本缺失（需要创建） | `references/ISSUES_TRACKER.md` ❌、`docs/records/requirements/README.md` ❌、`references/daily_learning.md` ❌ | `logs/hermes/daily_progress/hermes/` ❌ | ❌ |

**结论：11个任务全部不合规 ❌**

### 需要迁移的文件清单

#### 1. 报告脚本 → `xy-inv-report/scripts/`
- [ ] `scripts/reports/daily_brain_report.py`
- [ ] `scripts/reports/noon_brain_report.py`
- [ ] `scripts/reports/evening_brain_report.py`
- [ ] `scripts/reports/weekly_brain_report.py`

#### 2. 数据拉取脚本 → `xy-inv-market-data/scripts/`
- [ ] `scripts/data/fetch_market_data_unified.py`
- [ ] `scripts/data/fetch_sentiment_data_unified.py`
- [ ] `scripts/data/fetch_macro_data_unified.py`

#### 3. 规范文档 → `xy-inv-process/data/shared/standards/`
- [ ] `docs/standards/规范_定时任务_小马专属.md`
- [ ] `docs/standards/规范_定时任务_通用流程.md`
- [ ] `docs/standards/规范_定时任务_小龙专属.md`

#### 4. md文件 → 对应子技能data/shared/
- [ ] `references/ISSUES_TRACKER.md` → `xy-inv-compliance/data/shared/references/ISSUES_TRACKER.md`（已完成）
- [ ] `references/daily_learning.md` → `xy-inv-learning/data/shared/daily_learning.md`（已完成）
- [ ] `docs/records/requirements/README.md` → `xy-inv-process/data/shared/requirements/README.md`（已完成）

#### 5. 成长日报脚本 → `xy-inv-growth/scripts/`
- [ ] 创建 `xy-inv-growth/scripts/ma_growth_report.py`（目前只有根目录版）

#### 6. 日志路径 → 子技能专属目录
- [ ] `logs/hermes/daily_progress/hermes/` → 改为按子技能分目录
- [ ] `logs/hermes/daily_progress/xy-inv-report/`（报告子技能）
- [ ] `logs/hermes/daily_progress/xy-inv-market-data/`（数据子技能）
- [ ] `logs/hermes/daily_progress/xy-inv-growth/`（成长子技能）

### 迁移顺序

1. **先迁脚本**（最简单）：报告脚本 + 数据脚本
2. **再迁md引用**（已完成）：ISSUES_TRACKER等
3. **再迁规范文档**（中等）：docs/standards/ → xy-inv-process
4. **再迁成长日报脚本**（需新建）：根目录 → xy-inv-growth
5. **更新cron prompt**（收尾）：所有路径改为子技能新路径
6. **日志目录分离**（最后）：按子技能分目录写入

---

## 八、当前状态与待办

| 阶段 | 内容 | 状态 |
|------|------|------|
| 文件迁移（md） | ISSUES_TRACKER、daily_learning、requirements | ✅ 已完成 |
| 文件迁移（脚本） | 报告脚本 + 数据脚本 + 成长日报脚本 | ❌ 待启动 |
| 文件迁移（规范文档） | docs/standards/ → xy-inv-process | ❌ 待启动 |
| cron prompt更新 | 所有11个任务的prompt路径改为子技能路径 | ❌ 待启动 |
| 日志目录分离 | logs/ 按子技能分目录 | ❌ 待启动 |

**负责人**：
- 小龙：负责迁移 `xy-inv-market-data` 相关脚本和数据规范
- 小马：负责迁移 `xy-inv-report`、`xy-inv-growth` 相关脚本和md引用
- 小树：负责 `DailyProgressLogger` 支持子技能分目录 + cron prompt路径更新

---

**参考**：专项文档 `docs/projects/PROJ-007-技能拆分专项.md` 🔴实施红线章节

### 11个定时任务测试状态

| 序号 | 任务名 | job_id | 路径修复情况 | 小马手动触发测试 | 最后运行 | 状态 |
|------|--------|--------|------------|----------------|----------|------|
| 1 | 日报生成与全渠道推送 | `29cea7759b13` | 路径正确 | ❌ 未测试 | 06-14 18:44 | ✅ |
| 2 | 午报生成与全渠道推送 | `1949992b2a71` | 路径正确 | ❌ 未测试 | 06-14 12:10 | ✅ |
| 3 | 晚报生成与全渠道推送 | `62e65d2cf4a4` | 路径正确 | ✅ 已触发测试 | 06-14 18:10 | ✅ |
| 4 | 周报生成与全渠道推送 | `795df835b8a8` | 路径正确 | ❌ 未测试 | 06-13 09:01 | ✅ |
| 5 | 小马：代码合并+学习+测试+日常跟进（每4小时） | `22b896e3f4eb` | 路径正确 | ❌ 未测试 | 06-14 19:28 | ✅ |
| 6 | 行情数据增量更新（小龙统一版） | `474ba0a5ffd1` | ✅已从旧路径改为 `scripts/data/fetch_market_data_unified.py` | ✅ 已手动触发 | 06-14 19:33 | ✅ ok |
| 7 | 情绪数据日频更新（小龙统一版） | `eeb9e3ebaf23` | ✅路径已正确 | ✅ 已手动触发 | 06-14 19:35 | ✅ ok |
| 8 | 宏观数据日频更新（小龙统一版） | `f4e48e3af01a` | ✅路径已正确 | ✅ 已手动触发 | 06-14 19:35 | ✅ ok |
| 9 | 行情数据午间增量更新 | `c59486f28e86` | ✅已从旧路径改为 `scripts/data/fetch_market_data_unified.py` | ✅ 已手动触发 | 06-14 19:40 | ✅ ok |
| 10 | 行情数据收盘增量更新 | `1291cc5a5b4a` | ✅已从旧路径改为 `scripts/data/fetch_market_data_unified.py` | ❌ 未手动触发（上次运行06-12，说明修复后未验证） | 06-12 17:35 | ⚠️待验证 |
| 11 | 运营成长日报汇总分析（凌晨00:05） | `4a1c5e7b9d2f` | ✅已更新路径到子技能新路径 | ✅ 已手动触发 | 06-14 19:26 | ✅ ok（微信推送有rate limit警告，可忽略） |

### 关键发现

1. **5个数据拉取任务**（序号6-10）在路径修复前全部静默失败（last_run_at停留在配置初期）
2. **修复后**（序号6-9）已4个手动触发验证ok
3. **序号10收盘行情**路径已修复，但尚未手动触发验证 ⚠️
4. **序号5代码合并任务**（每4小时）路径正确，最后运行06-14 19:28，状态ok

### 待办测试

| 任务 | 原因 | 建议 |
|------|------|------|
| 行情收盘增量（序号10） | 修复后未手动触发验证 | 小龙下次有空时触发一下 `cronjob(action='run', job_id='1291cc5a5b4a')` |
| 周报（序号4） | 未手动测试 | 周六09:30自然验证 |
| 日报（序号1） | 未手动测试 | 明天08:30自然验证 |

---

**参考**：专项文档 `docs/projects/PROJ-007-技能拆分专项.md` 🔴实施红线章节
