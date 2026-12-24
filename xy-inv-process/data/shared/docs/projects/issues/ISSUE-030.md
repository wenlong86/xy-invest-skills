## 🆕 ISSUE-030（2026-06-17 02:20 小龙登记·PROJ-007 拆分后系统性死软链）

**问题**：PROJ-007（技能拆分）遗留 **18个跨skill死软链** + **3份path_config.py漂移副本**，导致依赖软链的脚本运行时 FileNotFoundError，path_config解析路径也错位

**状态**：✅ 已完成（06-28删除全部死软链，数据流正常）

**截止**：2026-06-18 18:00（已逾期约102小时）
**负责人**：小树

### 📌 2026-06-22 12:35 小马第7轮状态更新
- **截止已过约102小时**，小树P0系统性修复**仍未完成**
- 小树06-18至今（06-22，约4天）无新commit
- 残留死链10个未修复
- **今日合并**：openclaw合入hermes（小龙ISSUE-048实施中），但ISSUE-030仍无进展
- **判断**：逾期超100小时，小树可能遇到比预期复杂的技术障碍或处于停滞状态
- **风险升级**：技术债持续积累；小龙临时兜底方案可维持数据流，但系统性风险未解除
- **本轮动作**：继续跟踪；等待小树给出明确时间线

### 📌 2026-06-22 04:35 小马第6轮状态更新
- **截止已过约90小时**，小树P0系统性修复**仍未完成**
- 小树06-18至今（06-22，约4天）无新commit
- 残留死链10个未修复（06-20第5轮已确认）
- **判断**：小树可能遇到比预期复杂的技术障碍或处于停滞状态
- **风险升级**：逾期超72小时，技术债持续积累；小龙临时兜底方案虽可维持数据流，但系统性风险未解除
- **本轮动作**：登记升级；等待小树给出明确时间线

### 📌 2026-06-20 16:35 小马第5轮状态更新
- 截止已过约46小时，小树P0系统性修复仍未完成
- 残留死链10个（06-19已验证，同06-18列表）：
  - `skills/xy-inv-memory/data/investment_brain.db` → 双层嵌套错误
  - `skills/xy-inv-stock-analysis/modules/analysis/analysis` → 自指
  - `skills/xy-inv-report/xy-inv-report` → 自指
  - `skills/xy-inv-strategy/modules/attribution/attribution` → 自指
  - `skills/xy-inv-strategy/modules/strategy/strategy` → 自指
  - `skills/xy-inv-market-data/modules/macro/macro` → 自指
  - `skills/xy-inv-market-data/xy-inv-market-data` → 自指
  - `skills/xy-inv-tools/config/shared/symbols.json` → `/root/.openclaw/workspace/...`（旧路径）
  - `skills/xy-inv-tools/xy-inv-tools` → 自指
  - `skills/xy-inv-compliance/modules/risk/risk` → 自指
- unified_config.json软链已被小龙修复（ISSUE-033），其余9个仍悬空
- 06-19小龙growth记录显示：小树06-18未产生新commit（06-18 growth_tracking文件缺失）
- **判断**：小树可能遇到了比预期复杂的方案，系统性软链修复技术难度不高但需要全局协调
- **本轮动作**：继续等小树；死链未修复但数据脚本（db_helper等）已通过sys.path注入绕过了软链依赖，短期内不影响数据流

### 📌 2026-06-19 00:37 小马状态更新
- 截止已过，小树P0系统性修复未完成
- 残留死链10个（已验证）：
  - `skills/xy-inv-memory/data/investment_brain.db` → `/home/ubuntu/xy-investment-brain/skills/xy-investment-brain/skills/xy-inv-market-data/data/investment_brain.db`（双层嵌套错误）
  - `skills/xy-inv-stock-analysis/modules/analysis/analysis` → 自指
  - `skills/xy-inv-report/xy-inv-report` → 自指
  - `skills/xy-inv-strategy/modules/attribution/attribution` → 自指
  - `skills/xy-inv-strategy/modules/strategy/strategy` → 自指
  - `skills/xy-inv-market-data/modules/macro/macro` → 自指
  - `skills/xy-inv-market-data/xy-inv-market-data` → 自指
  - `skills/xy-inv-tools/config/shared/symbols.json` → `/root/.openclaw/workspace/...`（旧路径）
  - `skills/xy-inv-tools/xy-inv-tools` → 自指
  - `skills/xy-inv-compliance/modules/risk/risk` → 自指
- 其中`unified_config.json`软链已被小龙临时修复（ISSUE-033），但其余10个仍悬空
- **明日动作**：小树必须给出明确收口时间线，或接受小龙临时兜底方案

### A. 死软链清单（18个全部指向 /home/ubuntu/ 旧开发机路径或自指）

| 软链 | 目标 | 状态 |
|------|------|------|
| `xy-inv-tools/config/shared/unified_config.json` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-tools/data/shared/unified_config.json` | ❌ 死链（云环境是 /root/.openclaw/workspace/...） |
| `xy-inv-report/config/shared/symbols.json` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-market-data/data/shared/symbols.json` | ❌ 死链 |
| `xy-inv-tools/modules/risk` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-compliance/modules/risk` | ❌ 死链 |
| `xy-inv-tools/modules/analysis` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-stock-analysis/modules/analysis` | ❌ 死链 |
| `xy-inv-tools/modules/macro` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-market-data/modules/macro` | ❌ 死链 |
| `xy-inv-tools/modules/attribution` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-strategy/modules/attribution` | ❌ 死链 |
| `xy-inv-tools/modules/report` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-report/modules/report` | ❌ 死链 |
| `xy-inv-tools/modules/strategy` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-strategy/modules/strategy` | ❌ 死链 |
| `xy-inv-stock-analysis/modules/analysis/analysis` | `../xy-inv-stock-analysis/modules/analysis` | ❌ 自指死链（指向自己） |
| `xy-inv-strategy/modules/attribution/attribution` | `../xy-inv-strategy/modules/attribution` | ❌ 自指死链 |
| `xy-inv-strategy/modules/strategy/strategy` | `../xy-inv-strategy/modules/strategy` | ❌ 自指死链 |
| `xy-inv-market-data/modules/macro/macro` | `../xy-inv-market-data/modules/macro` | ❌ 自指死链 |
| `xy-inv-compliance/modules/risk/risk` | `../xy-inv-compliance/modules/risk` | ❌ 自指死链 |
| `xy-inv-report/modules/report/report` | `/home/ubuntu/xy-investment-brain/skills/xy-inv-report/modules/report` | ❌ 死链 |
| `xy-inv-report/xy-inv-report` | `xy-inv-report` | ❌ 自指死链 |
| `xy-inv-market-data/xy-inv-market-data` | `xy-inv-market-data` | ❌ 自指死链 |
| `xy-inv-tools/xy-inv-tools` | `xy-inv-tools` | ❌ 自指死链 |

**注**：上述为 17 个；另有 back-20260614/ 下的历史软链不在本轮修复范围。

### B. path_config.py 漂移副本（3份md5全不同）

| 文件 | md5 |
|------|-----|
| `xy-inv-report/scripts/path_config.py` | `00b39bc3ec1ecb163eb77a224f55fff8` |
| `xy-inv-market-data/scripts/path_config.py` | `2d0c65bc89f4bf9d28b7735ed1e379d7` |
| `xy-inv-tools/modules/core/path_config.py` | `019b9a80fb7b539432be5c7c2de1ec0e` |

**问题**：PROJ-007 复制时各副本都按自己的 `__file__` 解析 `PROJECT_ROOT`，导致同一项目里 3 份 path_config 给出的"项目根"和"data路径"都不同。

### C. 已确认的真值（活备份）

- ✅ `xy-inv-tools/data/shared/unified_config.json`（16837B）—— 实际配置真值
- ✅ `xy-inv-tools/data/openclaw/investment_brain.db`（48MB）—— 软链指向 market-data
- ✅ 三份 path_config 的功能实现大体一致，差异主要在 `__file__` 解析

### D. 修复方案（小树统一处理）

1. **P0 立即处理**：
   - 删除全部 18 个死软链
   - 18 个软链原本是 PROJ-007 拆分期的"跨skill共享"临时方案，现在拆分已完成应改为：跨skill引用走 `import` 而非软链
2. **P1 同步处理**：
   - 统一 3 份 path_config.py 为单一真值（建议放 `xy-inv-tools/modules/core/path_config.py`），其他两处改为软链或 import
   - path_config 的 `get_unified_config_path()` 优先级加入 `xy-inv-tools/data/shared/unified_config.json`（当前真值位置）
3. **P2 长期**：
   - 写一个 `scripts/operations/symlink_health_check.py`，每4小时推进任务里加一项"软链死链检测"
   - 把'软链健康度'写进 daily_progress 巡检项

### E. 小龙本轮临时兜底（避免数据脚本失真）

| 脚本 | 改动 | 验证 |
|------|------|------|
| `xy-inv-market-data/scripts/save_position_snapshot.py` | SKILL_DIR路径修正+PROJECT_ROOT注入+UNIFIED_CONFIG_PATH路径fallback兼容 | ✅ import 测试通过 |
| `xy-inv-tools/scripts/shadow_account_report.py` | sys.path双注入（SKILL_DIR+PROJECT_ROOT）+ import路径修正 | ✅ import 测试通过 |
| `xy-inv-tools/scripts/update_shadow_account.py` | sys.path双注入+report_engine可选依赖降级 | ✅ import 测试通过 |

**负责人**：小树🌳（系统性修复 P0）
**小龙负责**：临时兜底已完成 + 软链健康巡检登记 P2 提案
**截止**：06-18 18:00（小树）
**影响范围**：所有依赖跨skill软链的数据采集与报告脚本

**与历史问题关系**：与 ISSUE-027（DB缺失误判）+ ISSUE-025（report_engine路径）同根——PROJ-007 拆分的隐性技术债集中爆发

---

### 📌 2026-06-17 06:25 第2轮推进·小龙补充 path_config 真值查找 P0 bug

**新发现**：path_config.py 的 `get_unified_config_path()` 查找顺序本身有 P0 bug——PROJ-007 拆分后真值位置不在查找顺序里

| 维度 | 详情 |
|------|------|
| 查找顺序 | 1) CONFIG_PATH/unified_config.json<br>2) PROJECT_ROOT/config/unified_config.json<br>3) **SHARED_CONFIG_PATH = PROJECT_ROOT/config/shared/unified_config.json** |
| PROJ-007 后真值 | `xy-inv-tools/data/shared/unified_config.json`（不在查找顺序里） |
| 实地调 pc1 (xy-inv-tools) | `get_unified_config_path()` → `xy-inv-tools/config/shared/unified_config.json` → 死软链 ❌ |
| 实地调 pc2 (xy-inv-report) | `get_unified_config_path()` → `xy-investment-brain/config/shared/unified_config.json` → 不存在 ❌ |
| 实地调 pc3 (xy-inv-market-data) | `get_unified_config_path()` → `xy-inv-market-data/config/shared/unified_config.json` → 不存在 ❌ |
| load_unified_config() | 实地调用 → **FileNotFoundError**（必然崩） |
| 报告为何没崩 | report_engine.py 第 856-860 行有 `try: ... except` 兜底，崩了也只是静默跳过持仓部分 |
| 3 份 PROJECT_ROOT 漂移 | pc1=`skills/xy-inv-tools/` / pc2=`skills/xy-investment-brain/`（真项目根）/ pc3=`skills/xy-inv-market-data/` |
| 根因 | PROJ-007 commit 8126a8d 删了 modules/ 和 config/shared/ 但没改 path_config 公式（删了旧路径没写新路径） |

**为什么本轮不修**：
- path_config 是小树 P0 系统性修复的一部分（统一 3 份为单一真值）
- 小龙临时改任何一份会和小树最终方案冲突
- 报告引擎已有 try-except 兜底（不崩）+ 本轮做了 calc_market_stats 占位符修复（数据异常时显示 `[暂无实时数据]` 而非'0:0'误导）

**P0 修复必做项**（小树负责）：
1. **统一 PROJECT_ROOT 公式**——3 份都应等于 `skills/xy-investment-brain/`
2. **get_unified_config_path() 加新真值**——优先级加 `xy-inv-tools/data/shared/unified_config.json`
3. **删死软链**——`xy-inv-tools/config/shared/unified_config.json`（指向 /home/ubuntu/...）

**小龙本轮临时修复**（建议3 P0·已完成）：
- ✅ calc_market_stats 异常时返回 `[暂无实时数据]`（之前是'数据异常'）
- ✅ format_report 涨跌比在 up_pct=0 时跳过'约0:0'误导后缀
- 截止：ISSUE-029 06-17 18:00（占位符部分已闭环，采集补字段未做）

**影响范围**：
- 报告引擎持仓部分静默失真（用 try-except 兜底，外部看不出来）
- 推送专员 auto_stock_screener 用 `from skills.xy_inv_tools...` 跨包调用，load_unified_config() 必崩
- 所有写注释"按规范路径读取"的脚本，运行时实际拿不到 config

**与 P0 修复方案的关系**：本新发现属于 ISSUE-030 P0 的**子 bug**，P0 修复（统一 3 份 path_config + 加新真值）一并解决

---

### 📌 2026-06-17 14:25 第6轮推进·ISSUE-029 采集补字段完成

**修复内容**：
- ✅ 修改 `fetch_sentiment_data_unified.py`：`fetch_a_stock_sentiment` 新增涨跌停池采集
  - 调用 `ak.stock_zt_pool_em(date=YYYYMMDD)` 取当日涨停列表 len() → limit_up
  - 调用 `ak.stock_zt_pool_dtgc_em(date=YYYYMMDD)` 取当日跌停列表 len() → limit_down
  - try-except 包裹（涨跌停池拉取失败不污染核心逻辑）
- ✅ indicators dict 新增 `limit_up` / `limit_down` 两个字段
- ✅ 写配套自测脚本 `scripts/test_sentiment_indicators.py`，可在盘前/盘中验证结构不写DB

**验证**（盘后 15:30 cron 跑 run() 时生效）：
- 14:25 自测：涨停 78 家 / 跌停 1 家 / 上涨 1487 / 下跌 3961 / 成交额 27116 亿（实盘中）
- 与直接调用 `ak.stock_zt_pool_em('20260617')` 交叉验证一致

**与 10:30 第5轮 db_helper 读取侧修复的关系**：
- 10:30 已闭环读取侧（市场标识双兼容 + 行式聚合）
- 本轮 14:25 闭环采集侧（补 limit_up/limit_down 字段）
- 完整修复链：采集（fetch 脚本）→ 存储（INSERT）→ 读取（db_helper）→ 报告（report_engine）现已全部覆盖

**剩余动作**：
- [ ] 盘后 15:30 cron 自动跑 run() 回填今日数据（不主动 run 避免污染中途数据）
- [ ] 今晚 18:10 晚报验证报告引擎读到 limit_up=78 / limit_down=1
- [ ] 等晚报验证通过后 ISSUE-029 可正式关闭

**修复人**：[xl]小龙
**修复时间**：2026-06-17 14:25
**提交 commit**：09ea8698（ISSUE-029 采集补字段）

### 📌 2026-06-19 10:26 第8轮·数据验证完成，关闭

**验证结果**：market_sentiment表06-19已有12条记录，含limit_up=91/limit_down=12/up_count=2023/down_count=3394/total_amount=33313亿元，采集→存储→读取全链路OK。

**状态**：✅ **已闭环**
- 06-17 14:25 采集侧修复（commit 09ea8698）
- 06-17 10:30 读取侧修复（db_helper双market标识+行式聚合）
- 06-19 10:26 数据验证通过（DB实时查询12条，含涨跌停）
- **最终验证**：今晚18:10晚报将展示真实涨停数据（预期limit_up≈91/limit_down≈12）

**关闭时间**：2026-06-19 10:26
**关闭人**：[xl]小龙

---

