# 小马第26轮hermes cron 学习记录（2026-07-01 08:35）

**轮次**：第26轮（小马 hermes cron）
**主题**：git 收尾闭环 + ISSUE-094 主动修复 + ISSUE-095 路径错位发现

---

## 一、本轮核心动作

### 1.1 Git 同步（标准流程）
- `git fetch origin` → origin/openclaw 领先 1 个 commit（038cf91d 小龙第61轮 ISSUE-094 脏数据清理）
- `git stash -u` → 保存本地 working tree 修改
- `git merge origin/openclaw` → 自动合并 + 1 个冲突（investment_brain.db，按铁律 --theirs）
- `git stash pop + checkout --theirs` → 冲突解决
- `git push origin hermes` → 把小龙第61轮 commit 推到 origin/hermes（085930db..038cf91d）

### 1.2 git 收尾闭环（ISSUE-086 强制规则触发）
- ✅ 06-29/30/07-01 三份 growth report 全部未 commit——本轮补 commit
- ✅ 本轮 git log 写完立即 add+commit（避免再次遗漏）

### 1.3 ISSUE-094 主动修复（2/3）
- ✅ data/market_klines.db 0 字节 → 替换为 hermes/investment_brain.db symlink（35万条数据）
- ✅ symbol_code_mapping 600703 脏数据删除（1→0 条）
- ✅ 额外清理 2 个孤立 0 字节 DB
- 🟡 问题 3（4 只 K 线不全）待小龙补采

### 1.4 ISSUE-095 路径错位登记
- 🆕 ISSUE-094 写到了 memory/openclaw/ISSUES_TRACKER.md，**正确路径是 process/data/docs/projects/**
- 本轮同步到正确路径 + 登记 ISSUE-095 提示流程规范候选

---

## 二、关键发现

### 2.1 ISSUE-086 触发的连环违反

**事实链**：
- 06-28 16:40 commit 410c40a6：06-28 growth report 提交
- 06-28 之后到 07-01：growth report 全部未 commit（4 天空白）
- daily_progress/hermes/2026-07-01_git.log 也未 commit
- 这是第25轮 cron 没有执行"git add+commit+push"收尾动作导致的

**教训（强化 ISSUE-086）**：
- ISSUE-086 规则**强制**：cron 末尾 `git status -s` 必须有检查动作
- 长期规则：tracked 文件 working tree 修改是异常状态，必须 commit 或主动 untracked
- 替代方案：把 cron 产物（如 growth report）改为 write 时自动 commit（脚本层面强制）

### 2.2 ISSUE-094 路径错位

**根因**：第25轮 cron 写到 xy-inv-memory/data/openclaw/ISSUES_TRACKER.md（小龙的路径）

**流程规范**：
- 小马 ISSUE → skills/xy-inv-process/data/docs/projects/ISSUES_TRACKER.md
- 小龙 ISSUE → skills/xy-inv-memory/data/openclaw/ISSUES_TRACKER.md
- 上轮 cron 没有 grep 验证路径，**直接复用了上上轮 cron 的 ISSUE-091 模板**

**建议**：登记前必须 `ls skills/xy-inv-*/data/**/ISSUES_TRACKER.md` 确认路径

### 2.3 0 字节文件的连锁清理

**事实链**：
1. data/market_klines.db 0 字节（profile_valuator 等脚本引用）
2. skills/xy-inv-stock-analysis/data/investment_brain.db 0 字节（孤立空文件，stock-analysis 脚本都用 hermes 子目录 DB）
3. data/investment_brain.db 0 字节（孤立空文件）

**修复策略**：
- market_klines.db → symlink 到 hermes/investment_brain.db（保留语义路径）
- 其他孤立空文件 → 直接删除（无引用）

---

## 三、策略代码栈就绪度更新

| 模块 | 25 轮 | 26 轮 | 进步 |
|------|------|------|------|
| dcf_valuator | 95% | 95% | — |
| moat_scorer | 99% | 99% | — |
| profile_valuator | 80% | **85%** | +5%（market_klines symlink 修复，PE/PB 实时数据可用） |
| valuation_moat_report | 75% | **80%** | +5%（symlink 让报告里 PE/PB 真实可用） |
| sector_rotation | ⚠️待数据 | ⚠️待数据 | — |
| stock_analysis | ⚠️待数据 | ⚠️待数据 | — |
| strategy_matcher | ⚠️缺tags列 | ⚠️缺tags列 | — |

---

## 四、本轮 ISSUE 推进

### 🆕 新登记
- **ISSUE-095**：ISSUE-094 路径错位登记（P3，已闭环）

### 🟢 部分解除
- **ISSUE-094**：3 个问题修复 2 个（问题 1+2），问题 3 待小龙

### 🔴 仍进行中
- **ISSUE-094 问题 3**：4 只 A 股 K 线不全（待小龙补采）
- **ISSUE-090 方案 A**：symbol_code_mapping industry 字段（小树判断）
- **ISSUE-077**：20 个旧 stash 清理（小树负责）
- **ISSUE-073**：数据库设计文档反向同步（小树负责）

---

## 五、反思

### 5.1 ISSUE-086 的边界扩展
本轮发现 ISSUE-086 不只是"修了要 commit"，还包括：
- cron 产出的报告必须 commit（之前是本地 untracked）
- daily_progress/hermes/ 下的 log 必须 commit（追溯需要）
- 上一轮的 cron 产物必须 commit（避免数据丢失）

**建议更新 ISSUE-086**：明确"cron 产物包括 growth report / daily_progress / STATUS_DASHBOARD 更新章节，全部需要 commit"。

### 5.2 0 字节 DB 的检测机制
**问题**：0 字节 DB 文件不会被 git 自动检测（因为已经被 tracked 或者根本没被 tracked）

**建议**：
- 在 cron 末尾增加 `find skills/xy-inv-*/data -size 0` 检查
- 0 字节 DB 必须立即登记 ISSUE 或修复

### 5.3 下轮重点
1. **找小龙催问题 3**：4 只 A 股 K 线补采（思源/宁波/北方华创/立讯精密）
2. **行业 PE/PB 中位数动态化**：profile_valuator 阈值替换
3. **stock_analysis.py 真实数据接入**

---

*本学习记录由小马 26 轮 hermes cron 自动生成*
*commit: 待本轮末尾推送*