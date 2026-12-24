## 🆕 ISSUE-074（2026-06-28 12:07 小马登记·全系统 10 个 db 散落需收敛）

**问题**：巡检发现全系统 16 个 .db 文件，其中 10 个是历史散落的重复实例或 0 字节空壳

**清单**（详见 `data/openclaw/specs/check_records/2026-06-28-10-db_schema.json`）：

| 类型 | 数量 | 文件 |
|------|------|------|
| TRUE_DB | 1 | skills/xy-inv-market-data/data/hermes/investment_brain.db |
| LEGACY_REDUCED | 1 | data/hermes/investment_brain.db (43MB) |
| EMPTY_SHELL | 2 | data/investment_brain.db (0B), skills/xy-inv-compliance/data/investment_brain.db (0B) |
| DUPLICATE_INSTANCE | 8 | xy-inv-tools 下 4 个 + 其他子技能各 1 个（xy-inv-market-data/{trading.db, portfolio_history.db}、xy-inv-stock-analysis/analysis.db、xy-inv-trae-mem0-memory/mem0_memory.db） |
| BACKUP | 4 | xy-inv-market-data/data/backups/ 下备份 |

**根因**：
- 历史迁移未做 db 引用收敛，每个子技能各自有副本
- 软链断了之后无人重建，导致 0 字节空壳
- 业务侧在"哪个 db 是真的"上长期混乱

**风险**：
- 写入路径不一致：脚本可能写到 DUPLICATE_INSTANCE，业务查询从 TRUE_DB → 数据缺失
- 真库 58MB 不在 .gitignore 范围，理论上每次提交都该被跟踪（实际没跟踪，逻辑上违反设计原则）

**修复方案**：
- 短期：path_config.py 已注册 LEGACY_REDUCED_DB 和 DEPRECATED_EMPTY_PATHS，所有业务脚本应 import 此配置
- 中期：小树评估每个 DUPLICATE_INSTANCE 是否仍被业务使用，未使用则删除/迁移，使用则归一
- 治本：所有 db 写入只能走 DB_PATH，禁止硬编码
- 截止：PROJ-012 第 2 轮后定

**负责人**：小马（巡检 + 收敛登记）+ 小树（DUPLICATE_INSTANCE 评估 + 删除/迁移）

**状态**：🚧 进行中

---

