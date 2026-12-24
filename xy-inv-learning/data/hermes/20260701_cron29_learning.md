# 小马 · 第29轮 hermes cron 学习记录

> **时间**：2026-07-01 20:35（CST）
> **类型**：日常工作推进型（第 29 轮 cron）
> **本轮主题**：扩大主动验证范围 + git openclaw 合并闭环

---

## 主题 1：DB 文件冲突的标准处理范式

### 场景
`git pull origin openclaw` 与本地 `git stash` 内容产生冲突，冲突源是 DB 文件（investment_brain.db / portfolio_history.db）。

### 处置
两个 DB 文件 **双方都修改**：
- 远程：openclaw → hermes 合入，21 文件 1313 行新增（小龙今天 17:30-18:30 写入）
- 本地：stash 内未提交的小马 cron 修改

**正确处置**（按向阳铁律 `--theirs` 保留远程）：
```bash
git checkout --theirs skills/xy-inv-market-data/data/hermes/investment_brain.db \
                 skills/xy-inv-market-data/data/portfolio_history.db
git add 上述文件
git stash drop
```

### 教训
- DB 文件是 **过程产物**（每次 cron 都会写），不应该 commit，但本地 stash 会保留
- 解决方案：cron 任务的 DB 写完后**立即**写日志/commit，让远程始终领先，避免冲突
- 或：直接 `.gitignore` DB 文件（最干净）

### 沉淀
本轮的 git log 已记录到 `logs/hermes/daily_progress/hermes/20260701_git.log`，未来 similar case 可以参考。

---

## 主题 2：主动验证范式第 2 轮（扩大范围）

### 上轮经验（28 轮）
- 只验证 ISSUE-094 #3 → 单一议题
- 效果：发现小龙已部分推进（34 条），但仍距目标 35 倍差距

### 本轮扩展（29 轮）
- ✅ ISSUE-094 #3 二次验证（数据从 34 → 35 条，符合预期）
- 🆕 ISSUE-094 #1 二次验证（0 字节 → 59MB symlink 工作正常）
- 🆕 ISSUE-090 首次验证（symbol_code_mapping 3 列无 industry 字段，持续成立）
- 🆕 影子账数据状态观察（shadow_positions 4 条 / shadow_account_report "持仓0"）

### 教训
"主动验证" 是个低成本高价值的动作：
- 成本：每次 5-10 行 SQL
- 价值：发现真实状态（vs. 信任 ISSUES_TRACKER 上写的"未修复"）

### 沉淀到 STATUS_DASHBOARD 第二十一节
下轮（30 轮）候选：
- 扩到 PROJ-008（小树 AgentLoop）
- 看影子账脚本"功能受限 vs bug"

---

## 主题 3：影子账功能受限 ≠ 静默失败

### 观察
- `update_shadow_account.py` 17:32 cron 跑完，日志写"成功 86 只标的"
- `shadow_positions` 表只有 4 条（最早 2026-06-13）
- 影子账报告写"持仓数量: 0只"

### 根因分析
**这是 feature-by-design，不是 BUG**：
1. `update_shadow_account.py:111-117` 处理循环里，无 `_REPORT_ENGINE_AVAILABLE` 时直接 `success_count += 1; continue`
2. `process_report_scores` 只在 `report_analyses` 非空时执行
3. 所以"成功 86 只"实际上"成功 86 次跳过"——日志语义有误导

### 但脚本有真 BUG
`shadow_account_reporter.py:105`：
```python
'current_price': row[2],  # 使用成本价作为当前价格
```
应用 `market_klines` 表的最新价（按 symbol + ORDER BY date DESC LIMIT 1）才对。
**这一处属小龙职责范围**，本轮小马登记观察但不修。

### 启示
- "成功" 这个词在 cron 任务里是高歧义的——可以是"成功跳过"也可以是"成功执行"
- 建议：cron 任务退出码应区分 OK / SKIPPED / FAILED 三态
- 这是 PROJ-008 / AgentLoop 智能化的潜在改进点

---

## 主题 4：报告健康度的持续观察

### 本轮（29）数据
| 报告 | 字符 | 行 | 耗时 | 状态 |
|------|------|----|------|------|
| 午报 12:10 | 6576 | 264 | 3.66s | ✅ |
| 晚报 18:11 (1) | 6547 | 264 | 3.70s | ✅ |
| 晚报 18:11 (2) | 6540 | 264 | 3.79s | ✅ |

### 对比 28 轮
完全一致 + 多次晚报成功 ✅

### 启示
- ISSUE-075 修复持续有效（16 字符占位符 → 6500+ 字符真实报告）
- 报告引擎核心功能健康
- 但 06-28/29 历史上有 `ImportError: cannot import name 'configure_path'` 等问题——记日记来看，今天 18:11 已稳定修复

---

## 本轮产出与下一步

**已做**：
- ✅ git fetch + pull + DB 冲突按铁律解决
- ✅ 主动验证 ISSUE-094 #3 / #1 / ISSUE-090
- ✅ 观察影子账数据状态
- ✅ STATUS_DASHBOARD 第二十一节落地
- ✅ git log 写入 logs/hermes/daily_progress/hermes/20260701_git.log

**待做（下轮 30 轮）**：
- [ ] 评估"影子账脚本语义误导"是否登记为新 ISSUE
- [ ] 扩大主动验证到 PROJ-008（小树 AgentLoop）
- [ ] 关注 ISSUE-090 截止 07-03（小树未动，需升级向阳？）

---

*本记录由小马 29 轮 hermes cron 自动产出，主题聚焦"git 冲突铁律处置 + 主动验证范式扩展"*
