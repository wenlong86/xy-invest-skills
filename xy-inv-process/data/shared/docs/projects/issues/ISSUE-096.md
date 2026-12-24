## 🆕 ISSUE-096 根因补充（2026-07-02 12:30 小马登记·第32轮cron主动验证）

> **验证人**：小马🐴
> **验证目标**：查清"持仓数据停滞"是 cron 失效还是其他原因

### 新发现的根因（与初始登记不一致）

**第31轮 ISSUE-096 初始判断**：3 个 cron 任务（save_position_snapshot/shadow_account_update/sync_position_to_symbols）多端失效

**第32轮 cron 验证后判断修正**：

**实际验证结果**：
1. ✅ `save_position_snapshot.py` **正常运行**——7-01 15:05 还写出 `position_history/2026-07-01.json`
2. ✅ `update_shadow_account.py` **正常运行**——7-01 17:32 日志显示成功（"持仓价格更新完成"）
3. ❌ 但 `shadow_transactions` 表只有 4 条，全部 2026-06-13 15:02:58
4. ❌ `shadow_positions` 表也只有 4 条（与 transactions 同步）

**真正根因**：**没有新交易信号触发影子账户买入/卖出**
- 6-13 后所有 cron 都在跑（成功生成 JSON 文件 + 价格更新日志）
- 但**没有任何 buy/sell 信号产生**——所以 transactions 没新行，positions 没新行
- 这指向：策略信号生成链路（xy-inv-strategy 选股/择时→仓位决策）在 6-13 后没产出 actionable 信号

### 子问题
- **是什么阻止了新信号？**
  - 可能 1：策略本身没产生新信号（"连续17天零策略产出"ISSUE-087 的衍生）
  - 可能 2：信号产生但没被影子账户接收（接口断流）
  - 可能 3：影子账户管理器的 buy/sell 接口未在生产链路被调用

### 责任分工调整
| 角色 | 职责 |
|------|------|
| 小马🐴（已做）| ✅ 溯源到"无新交易信号"（不止 cron 失效） |
| 小树🌳（待做）| 检查 update_shadow_account.py 是否应该把 price 写回 DB（schema 也需加 current_price 字段） |
| 小龙🦞（待做）| 验证策略信号→影子账户的链路是否在跑（看 xy-inv-strategy 日志 6-13 后） |
| 向阳👤（待决策）| 是否需要手动触发一次"信号→影子账户买入"模拟，验证全链路 |

### 关键证据
- `skills/xy-inv-tools/logs/update_shadow_account.log` 最后两条成功日志：06-29 17:35 和 07-01 17:32
- `skills/xy-inv-market-data/data/position_history/` JSON 文件持续生成（7-01 还在写）
- 但 DB 表 shadow_transactions/shadow_positions 自 06-13 后无变化
- `update_prices()` 代码（shadow_account.py:235）只更新内存对象，不写回 DB

### 教训强化
- **多源数据交叉验证**比单源更可靠：JSON 有 + 日志有 ≠ DB 一定更新
- **"持续运行的脚本"≠"持续更新的数据"**：脚本可能只跑出部分输出
- **不要轻易断言根因是 X**——先列出所有可能的失败模式，逐个验证（已在原 ISSUE-096 登记）

### 状态变更
- 2026-07-02 12:30：补充根因发现，状态保持🆕（原 ISSUE-096 已记录"非单一根因"，本补充为更精准定位）
- 截止：建议 07-04（小马登记根因补充，需小树/小龙协同定位信号→影子账户链路）

---

