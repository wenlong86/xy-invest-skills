## 🆕 ISSUE-073（2026-06-28 12:07 小马登记·数据库设计文档需反向同步）

**问题**：PROJ-013 设计文档 `数据模型/数据库设计.md` (2026-06-27 小树初版) §4.1/4.2/4.3 描述的表结构与真库（`xy-inv-market-data/data/hermes/investment_brain.db`，58MB/6表）严重不一致

**巡检依据**：`data/openclaw/specs/check_records/2026-06-28-10-db_schema.json`

| 设计文档描述 | 真库实际 | 差异 |
|-------------|---------|------|
| §4.1 `positions` 表（stock_code, stock_name, shares, cost, update_time） | `shadow_positions` 表（symbol, quantity, avg_cost, current_price, market_value, profit, profit_rate, updated_at, id） | 表名错；字段名 code→symbol、shares→quantity、cost→avg_cost；多 5 个字段 |
| §4.2 `transactions` 表（stock_code, action, shares, price, datetime, reason） | `shadow_transactions` 表（symbol, action, quantity, price, date, reason, created_at, id, signal_strength） | 表名错；字段名 code→symbol、shares→quantity、datetime→date |
| §4.3 `snapshots` 表（snapshot_date, stock_code, market_value, profit_loss） | `portfolio_history.db`（独立 db） | 表名错；位置错（在 xy-inv-market-data/data/portfolio_history.db，不是 investment_brain.db） |

**根因**：PROJ-013 设计文档完成于 06-27，是"初始设计"，但真库（业务演化中）已添加审计字段、改字段命名、表拆出去。设计文档没有跟上业务演进。

**修复方案**：
- 短期：小树更新 `数据模型/数据库设计.md`，反映真库当前结构（shadow_* 表 + 字段命名 + portfolio_history.db 独立 db）
- 中期：建立"设计文档 = 真库结构"的同步机制（schema 变更必更新设计文档，pre-commit 拦截）
- 截止：本周内（07-05 前）

**负责人**：小树（设计文档更新） + 小马（下次巡检验证）

**状态**：🚧 进行中

---

