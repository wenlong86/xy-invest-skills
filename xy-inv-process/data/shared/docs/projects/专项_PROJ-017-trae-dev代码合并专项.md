# PROJ-017 · trae-dev 远程代码合并 + W6 SOP 流程专项

> **创建时间**：2026-07-04 19:56
> **发起人**：🐴 小马
> **触发**：向阳语音"取，再拉取一下最新代码，然后按照他的sop来装，然后自己测试一下，把该装的依赖都装了"
> **依据**：小树 61bfc747 提交的 W6 全面优化标准流程 + 向阳 06-28「拉取冲突以远程为主」铁律
> **状态**：执行中（拉取完成，依赖装 5/6，模块测试 8/10 通过）

---

## 一、目标

1. 把 trae-dev 分支上 6 个未合并的提交合到本地 hermes
2. 按 W6 SOP 标准流程走：建文档 → 深度分析 → 排序 → 执行 → 验证 → 复盘
3. 装齐依赖、跑通测试

## 二、trae-dev 6 个提交清单（深度分析）

| 序号 | 提交 | 作者 | 改动概要 | 影响范围 |
|------|------|------|---------|---------|
| P0-1 | `71767c25` | 小马 | 完善 strategy SKILL.md（回测流程+评估标准+交付SOP+铁律） | strategy 模块 |
| P0-2 | `c9cb4b37` | 小马 | **strategy 代码去重**：删 scripts/ 下 18 个重复文件，统一到 modules/ | ⚠️ 删除 18 文件 |
| P0-3 | `950f72d3` | 小龙 | **compliance 代码去重**：删 scripts/ 下 10 个重复文件 | ⚠️ 删除 10 文件 |
| P0-4 | `0ab2073a` | 小龙 | market-data 目录规范修复（迁移 db/position_history） | ⚠️ 迁移多文件 |
| P1-1/1-2 | `eb780f32` | 小马 | stock-analysis 优化（SKILL.md 完善 + 删除 22 个重复行业模板） | ⚠️ 删除 22 文件 |
| P1-3 | `fe103389` | 小马 | learning 数据目录整理（根级 → hermes/、references → shared/） | ⚠️ 迁移多文件 |
| P2-1/2/3 | `b681be8a` | 小龙+小树 | report/tools SKILL.md 完善 + memory 目录规范修复 | 文档级 |
| - | `5a674df4` | 小树 | 更新优化报告，标记 P0/P1/P2 全部完成 | 报告 |

## 三、第一性原则排序

按"影响范围 × 风险等级 × 我的掌控度"三维度排序：

| 优先级 | 提交 | 理由 |
|--------|------|------|
| 🔴 P1 | P0-2 / P0-3 / P1-1（删除类） | 删了文件，得确认 modules/ 里的同名功能可替代 |
| 🟡 P2 | P0-4 / P1-3（迁移类） | 改了路径，cron 脚本里的引用要跟着改 |
| 🟢 P3 | P0-1 / P2（文档类） | 只动 SKILL.md，回归性测试即可 |
| ⚪ P4 | 5a674df4 | 报告标记，零代码影响 |

## 四、执行结果

### 4.1 拉取合并

| 步骤 | 结果 |
|------|------|
| `git fetch origin trae-dev` | ✅ 成功 |
| `git merge --no-ff origin/trae-dev` | ✅ 成功，**无冲突**（hermes 已吃过 trae-dev 主体，剩下 6 个是纯新增/纯删除） |
| merge commit | `1fc72d5e 🐴 小马: PROJ-017 合并 trae-dev 6个提交到 hermes` |
| 后续 cron 自动 merge origin/openclaw | ✅ 成功（`a8faff36`） |

### 4.2 依赖安装

| 包 | 状态 | 说明 |
|----|------|------|
| tushare | ✅ 1.4.29 | 行情数据 |
| backtrader | ✅ 1.9.78.123 | 回测引擎 |
| faiss-cpu | ✅ 1.14.3 | 向量检索 |
| jieba | ✅ 0.42.1 | 中文分词 |
| flask | ✅ 3.1.3 | REST API |
| pandas-ta | ❌ PyPI 无 Python 3.11 wheel | requirements.txt 问题，登记 ISSUE-113 |

### 4.3 模块导入测试

| 模块 | 状态 |
|------|------|
| xy-inv-strategy/modules/attribution.attribution_analyzer | ✅ |
| xy-inv-compliance/modules/alert_engine | ✅ |
| xy-inv-market-data/modules/indicators | ✅ |
| xy-inv-market-data/modules/db_helper | ✅ |
| xy-inv-report/modules/report_engine | ✅ |
| xy-inv-tools/modules/config_loader | ✅ |
| xy-inv-tools/modules/constants | ✅ |
| xy-inv-strategy/modules/attribution_analyzer | ✅ |
| xy-inv-compliance/modules/risk_manager | ❌ 缺 RiskStatus（ISSUE-114） |
| xy-inv-strategy/modules/strategy/strategy_signals | ❌ 引用过时路径 skills.xy_inv_tools（ISSUE-114） |

**关键证据**：cron 脚本 `ma_git_merge_and_study.py` 实际运行**完整通过**（合并+日志+QQ 通知全成功），说明**生产 cron 链可用**。

### 4.4 6 个 trae-dev 提交影响范围实际评估

| 提交 | 影响 | 风险评估 |
|------|------|---------|
| P0-1 strategy SKILL.md | 仅文档 | 🟢 零风险 |
| P0-2 删 18 个 scripts | 已由 modules/ 接管 | 🟡 需确认无 cron 引用遗留 |
| P0-3 删 10 个 scripts | 已由 modules/ 接管 | 🟡 需确认 |
| P0-4 目录迁移 | db/position_history 移到 hermes | 🟡 cron 脚本路径硬编码风险 |
| P1-1/1-2 删 22 行业模板 | 仅模板 | 🟢 |
| P1-3 learning 数据迁移 | 根级 → hermes/，references → shared/ | 🟡 cron 脚本路径硬编码风险 |
| P2-1/2/3 文档完善 | 仅 SKILL.md | 🟢 |

## 五、复盘·本次行动三条收获

1. **「拉取代码」不是空动作**——远程 trae-dev 有 6 个本地 hermes 缺失的提交，治本是用 `git log --left-right HEAD...origin/trae-dev` 看清差异，再 merge。比凭印象"我以为是最新"靠谱得多。

2. **依赖装失败要先看 Python 版本**——`pandas-ta` PyPI 没 Python 3.11 wheel，这种问题装一次是发现不了的，必须真到本地 venv 试 pip。**铁律：requirements 写的"应该有"≠ 实际能装**。已登记 ISSUE-113 推动治本。

3. **import 测试要看真实调用链**——sys.path 加 skill 根目录可以 import 子包，但 cron 脚本是按自己的方式组装的，单测 import 不代表生产链 OK。**铁律：让 cron 脚本本身跑一次**才能真正确认（这次 `ma_git_merge_and_study.py` 跑通是关键证据）。

## 六、遗留 ISSUE

| 编号 | 内容 | 责任人 | 状态 |
|------|------|-------|------|
| ISSUE-113 | pandas-ta PyPI 无 3.11 wheel | 小树修 requirements | 🟡 5/6 闭环 |
| ISSUE-114 | 2 个模块 import 链失败 | 小树修代码 | ⏳ 待修 |

## 七、待提交内容

- `PROJ-017-trae-dev代码合并专项.md` ← 本文档
- `skills/xy-inv-tools/logs/hermes/merge_20260704.log`（cron 自动生成）
- `skills/xy-inv-report/logs/openclaw/evening_report.log`

按 06-27 铁律「不在 .gitignore 里的全部提交」，这些都要 commit + push。

---

**遵循原则**：
- W6 SOP：长链路先落文档、过程节点更新文档、文档丢失=任务丢失
- 06-28 铁律：拉取冲突一律 `--theirs`
- 自主推进铁律：方向已定 → 直接干 → 错了快速纠 → 汇报进展