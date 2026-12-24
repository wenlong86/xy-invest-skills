# 日常学习记录

## 2026-06-23｜DB路径混乱教训

### 问题
本会话一开始找DB路径时反复兜圈子——一堆 `investment_brain.db` 散落在各处（`data/openclaw/`、`skills/xy-inv-tools/`、`skills/xy-inv-market-data/data/quotes/`），哪个是主库、哪个是冗余的，完全不清楚。

### 根因
1. **路径规范之前没固化**：只知道"hermes分支用hermes目录"，但hermes目录具体在哪、为什么有多个db，没明确记录
2. **历史堆积**：不同时间点创建的db路径各异（`quotes/`、`openclaw/`、`hermes/`、`tools/`），没统一
3. **两个目录名搞混**：`xy_inv_market_data`（下划线=Python import用）和`xy-inv-market-data`（连字符=符号链接），不清楚哪个是正文

### 清理结果
- **删**：`data/openclaw/investment_brain.db`（空）、`xy-inv-tools/data/hermes/investment_brain.db`（冗余，差4244条）、`quotes/investment_brain.db`（旧）、`quotes/investment_brain_20250615.db`（旧备份）、`back-20260614/`下同款空文件——共~53M
- **合并**：tools(296k) → market-data(291k)，合并60k条带时间戳的k线（`20260618 00:00:00`格式），合并后352,193条
- **统一路径**：`skills/xy_inv_market_data/data/hermes/investment_brain.db`（57MB）
- **更新脚本**：22个.py文件从旧`quotes/investment_brain.db`路径更新到新`hermes/`路径
- **写入清单**：`skills/xy-inv-market-data/references/DATA_INVENTORY.md`——下次不会忘

### 规范（已写入SKILL.md）
```
小马hermes分支主库：
skills/xy_inv_market_data/data/hermes/investment_brain.db
```
- `xy_inv_market_data`（下划线）= Python import用目录名，实际是符号链接→`xy-inv-market-data`
- `hermes/` = 小马hermes分支数据目录
- `openclaw/` = 小龙分支数据目录
- `quotes/` = **废弃**，不要再用

### 查询注意
`market_klines.date` 字段格式不统一：
- 部分纯日期：`20260622`
- 部分带时间戳：`20260618 00:00:00`
- 查询时统一用 `substr(date,1,8)`

### 待办
- [x] 检查 xy_inv_stock_analysis → stock_profile.py 已修复（`openclaw/investment_brain.db` → `hermes/investment_brain.db`）
- [x] 检查 xy_inv_strategy → 已修复（22个文件旧`quotes/`路径已全部更新）
- [ ] 检查 xy_inv_stock_analysis 是否有其他旧路径引用

---

### 2026-06-24 教训：ISSUE跟踪的"幽灵ISSUE"问题

**现象**：ISSUE-030从P0实质性死亡（逾期138h+），但团队没有人正式宣布结论
**过程**：
- 06-18截止，小树P0修复未完成
- 06-19-06-23：每次growth report记录"逾期"，但只是记录，没有人追问
- 小龙做了零星清理，但问题本质未解决
- 没有人正式提出"降级决策"

**后果**：
- 问题悬而不决，持续消耗团队注意力
- ISSUE状态永远显示"进行中"，但实际已死亡
- 团队对ISSUE跟踪的信任度下降

**教训**：
- 遇到ISSUE持续逾期且负责人无进展，应该主动提出："请给明确结论，不是'在做了'"
- 不是只记录"逾期X小时"，而是推动决策
- 行动：主动追问+推动降级或重启，不只是报告

---
