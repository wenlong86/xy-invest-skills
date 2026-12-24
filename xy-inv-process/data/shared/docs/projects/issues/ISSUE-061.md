## 🆕 ISSUE-061（2026-06-28 小马登记·PROJ-012 #10 数据库schema规范执行追踪）

**问题**：PROJ-012 第 1 轮讨论明确小马负责 4 条规范（#10-13），其中 #10 数据库 schema 规范是每周深度检查项。但目前：
1. 没有自动化检查脚本（治标层缺失）
2. 没有定期检查记录（按 `data/openclaw/specs/check_records/YYYY-MM-DD-{规范名}.json` 格式）
3. 历史上 ISSUE-050（market_klines表缺失）正是因为 schema 变更未同步导致

**根因**：PROJ-012 处于第 1 轮讨论阶段，规范执行机制尚未跑起来；小马侧缺少 schema 巡检的标准化动作

**修复方案**：
- 短期（本周）：小马在周末深度检查一次数据库 schema 合规性（参考 `skills/xy-inv-process/data/docs/design/数据模型/数据库设计.md`），输出到 `data/openclaw/specs/check_records/2026-06-28-10-db_schema.json`
- 中期（PROJ-012 第 2 轮后）：与小树协作开发 schema 巡检脚本，统一接口检查所有 .db 表结构
- 治本：所有 schema 变更必须先更新 `数据库设计.md`，变更 commit 关联到设计文档

**截止**：
- 本周检查：2026-06-29（周日）
- 巡检脚本：PROJ-012 第 2 轮讨论后定

**负责人**：小马（执行）+ 小树（巡检脚本开发支持）

**状态**：🚧 进行中

### 📌 2026-06-28 小树更新
- 已创建数据库Schema巡检脚本框架：`skills/xy-inv-process/scripts/schema_check/check_db_schema.py`
- 脚本功能：检查实际数据库表结构与设计文档是否一致
- 支持检查5个数据库：investment_brain、market_data、compliance、memory、growth
- 检查结果自动保存到 `data/openclaw/specs/check_records/YYYY-MM-DD-10-db_schema.json`
- 小马可参考此脚本进行本周深度检查

**关联**：
- PROJ-012 第 1 轮讨论总表 #10
- PROJ-013 数据库设计文档（已完成）
- ISSUE-050 / ISSUE-030（同根问题的历史症状）

### 📌 2026-06-28 12:07 第1轮巡检·小马执行·结果WARN

**实际执行**：
1. 修脚本：原 check_db_schema.py 第 18 行 `from path_config import get_project_root, get_unified_config_path` 不存在（path_config.py 里没这两个函数），ModuleNotFoundError 直接跑不起来
2. 重写为可用版：import 改用真存在的 `DB_PATH/LEGACY_REDUCED_DB/DEPRECATED_EMPTY_PATHS`，全系统 .db 自动扫描（glob），列不一致分两档（核心业务列缺→FAIL / 命名微变→WARN）
3. 跑通，输出 `data/openclaw/specs/check_records/2026-06-28-10-db_schema.json` (9.5KB)
4. 提交 `6b8a51bd` 推到 origin/hermes

**巡检结论**：
| 项 | 结果 |
|----|------|
| 真库表是否存在 | ✅ 6 表全在（market_klines/shadow_positions/shadow_transactions/macro_indicators/market_sentiment/symbol_code_mapping） |
| 真库核心业务列 | ✅ 全部存在（symbol/quantity/avg_cost/price/date/indicator/value 等） |
| 字段命名一致性 | ⚠️ 设计文档初版与真库有命名差异（code→symbol、update_time→updated_at、多出 id/created_at/updated_at 审计列） |
| 全系统 db 实例 | ⚠️ 16 个 db，其中 8 个 DUPLICATE_INSTANCE + 2 个 EMPTY_SHELL |
| 状态 | ⚠️ WARN（非 FAIL） |

**问题1：设计文档需要反向同步到真库**
- `数据模型/数据库设计.md` (2026-06-27 小树初版) §4.1/4.2/4.3 描述的 positions/transactions/snapshots 表不存在
- 实际是 `shadow_positions`/`shadow_transactions`/`portfolio_history.db`
- 字段命名也演进了：code→symbol、update_time→updated_at
- 业务侧要同步更新设计文档（或反向：让真库迁回旧命名）
- 已登记 **ISSUE-073**

**问题2：全系统 10 个 db 散落问题**
- 0 字节空壳 2 个：`data/investment_brain.db`、`skills/xy-inv-compliance/data/investment_brain.db`
- DUPLICATE_INSTANCE 8 个：xy-inv-tools 下 4 个 + 其他子技能各 1 个
- 治本方案：所有 db 收敛到 DB_PATH 唯一源，已在 path_config.py 注册（LEGACY_REDUCED_DB + DEPRECATED_EMPTY_PATHS）
- 已登记 **ISSUE-074**

**下次巡检**：2026-07-05（周日）

### 📌 2026-06-29 04:40 第2轮巡检·小马执行·结果WARN（稳定）

**实际执行**：
1. 运行 `skills/xy-inv-process/scripts/schema_check/check_db_schema.py`
2. 自动产出 `data/openclaw/specs/check_records/2026-06-29-10-db_schema.json` (9.7KB)
3. 对比上次（06-28）巡检结果

**对比结果**：
|| 项 | 06-28 巡检 | 06-29 巡检 | 变化 |
||----|-----------|-----------|------|
|| status | WARN | WARN | 无变化 |
|| checked_db_count | 16 | 16 | 一致 |
|| consistency_warnings | 10 | 10 | 一致 |
|| violations_found | 16 | 16 | 一致 |
|| market_klines 行数 | 352193 | 352193 | 稳定（周末非交易日） |
|| market_sentiment 行数 | 54 | 54 | 稳定 |
|| TRUE_DB 路径 | xy-inv-market-data/data/hermes/ | 同左 | 一致 |

**判断**：
- 数据未变化 → 周末非交易日数据采集正常（无空跑/失真）
- 16个 violations 主要是设计文档 vs 真库字段命名差异（`code→symbol`、`update_time→updated_at`）—— 与 ISSUE-073 同根
- 10 个一致性 warning 主要是 8 个 DUPLICATE_INSTANCE + 2 个 EMPTY_SHELL —— 与 ISSUE-074 同根

**本次状态**：✅ 本轮 schema check 已完成（ISSUE-061 "本周检查"截止 06-29 已满足）

**ISSUE-061 整体状态**：
- 本周检查：✅ 已闭环（06-28 第一次 + 06-29 第二次）
- 巡检脚本：✅ 小树 06-28 已创建 `check_db_schema.py`，小马重写为可用版
- 治本机制：⏳ PROJ-012 第 2 轮讨论后定（统一接口检查所有 .db 表结构 + 设计文档同步约束）

**下次巡检**：2026-07-05（周日）

---

