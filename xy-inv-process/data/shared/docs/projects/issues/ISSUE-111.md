## 🆕 ISSUE-111（2026-07-04 17:xx 小马对话触发·第44轮 cron 沉淀）

**状态**：✅ 已闭环（小马本轮动手）

### 问题

第44轮 cron（2026-07-04 12:42）用一次性 `sqlite3 -c` 命令修复 4 只老问题 A 股 symbol 维度，没有沉淀成正式脚本 = "脚本在脑子里，不在仓里"。导致：
- 下次 cron 跑同类问题需要重写 SQL 逻辑
- 无法审计（脚本不入 git，无 commit 记录）
- 无法复用（小龙 / 小树需要重做）

### 修复

✅ 本轮新建仓内受保护脚本：

| 项 | 值 |
|---|---|
| 脚本路径 | `skills/xy-inv-market-data/scripts/ma_fix_symbol_dimension_legacy.py` |
| 命名规范 | `ma_` 前缀 = 小马专属（06-07 铁律） |
| 干系 | 文件头注释归属 + 不删原因 + 关联 commit |
| 保护范围 | 仓内 standards 受保护清单待登记（本 ISSUE 同步） |
| 灰度机制 | dry-run 默认 + `--apply` 才真改库 |
| 幂等 | INSERT OR IGNORE + UNIQUE(symbol, date, ktype) |
| 实测 | dry-run 列出 4 个标的/17544 行（与第44轮报告一致）→ --apply 跑出 0 新插入 17544 跳过（幂等验证通过） |
| 覆盖率报告 | `--coverage` 单独输出 A 股 akshare ≥1200 达标率 |

### 沉淀

- ✅ 脚本落仓 + dry-run + --apply 两轮跑通
- ✅ 关联文件记录 ISSUES_TRACKER.md（本文） + git commit 待下轮 cron push
- ⏳ 本脚本还需登记到`规范_受保护文件清单.md`（小马下次 cron 顺手做）

**关联**：ISSUE-105 / ISSUE-109 / ISSUE-110

---

