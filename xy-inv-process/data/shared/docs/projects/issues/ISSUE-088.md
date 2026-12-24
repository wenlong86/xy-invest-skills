## 🆕 ISSUE-088（2026-06-30 00:35 小马登记·第20轮cron：moat_scorer真实数据链路阻塞·financial_indicators表+fetch_financial_data.py脚本双双缺失）

**背景**：本轮按 ISSUE-087 提议切换为"策略推进模式"，跑 dcf_valuator / moat_scorer 真实数据测试时，发现 moat_scorer 的真实数据链路存在双重阻塞。

**事实链**（实地验证）：
1. DCF demo 模式 ✅ 跑通（5 只标的跨行业对比，A股适配参数生效）
2. moat_scorer demo 模式 ❌ 失败：`sqlite3.OperationalError: no such table: financial_indicators`
3. 检查所有 DB：`./data/investment_brain.db`、`./skills/xy-inv-market-data/data/hermes/investment_brain.db`、`./skills/xy-inv-tools/data/hermes/investment_brain.db` 均无 `financial_indicators` 表
4. moat_scorer 第 679 行提示用户先跑 `python3 scripts/data/fetch_financial_data.py --stock <code>`——**该脚本根本不存在**
5. individual_fetcher.py 已有 `fetch_financial()` 函数（调 `ak.stock_financial_abstract_new_ths`），但未暴露为可执行脚本 + 未写库表

**根因**：
- PROJ-007 技能拆分过程中，财务数据采集模块（SPECIAL_TASK_2_RESEARCH 列为 P0）未同步落地
- moat_scorer.py 是 v0.1 demo 阶段，依赖 DB 表结构假设，但 schema 从未实际建表
- "数据采集 → 入库 → 策略评分"链路断开——只剩"API fallback"路径，但 fallback 在 demo 模式未触发

**本轮主动修复**：
- ✅ 跑通 DCF demo（5 标的跨行业对比，A股适配参数 WACC 5.0%-9.3%）
- ✅ 实地验证 moat_scorer 数据链路阻塞（双重缺失：脚本 + 表）
- ✅ 登记本 ISSUE（自我闭环）

**修复建议**（写给小树/小龙，非本轮 cron 范围）：
1. **小树**：创建 `skills/xy-inv-stock-analysis/scripts/data/fetch_financial_data.py`，调用 individual_fetcher.fetch_financial() 批量入库
2. **小树**：在 db_schema.json 加入 `financial_indicators` 表定义（symbol/report_date/metric_name/value/yoy/mom/fetch_date）
3. **小马下轮 cron**：验收脚本跑通 + 真实数据入 moat_scorer demo

**截止**：本周内（07-05 前）

**状态**：🟡 已登记 + 已诊断，下轮 cron 验收

### 📌 2026-06-30 12:40 第22轮小马 cron·本ISSUE实质推进

**实地验证·根因重新诊断**（推翻第20轮"表不存在"判断）：

| 旧判断 | 新实地发现 |
|--------|-----------|
| ❌ financial_indicators 表不存在 | ✅ 表**已存在**于 `skills/xy-inv-market-data/data/individual_indicators.db`（EAV模式：symbol+report_date+metric_name+value），由 `individual_fetcher.get_individual_db()` 自动 CREATE |
| ❌ fetch_financial_data.py 缺失 | ✅ 个别 fetcher 函数 `fetch_financial()` + `save_financial()` 已实现（第268、372行），仅**未暴露为 CLI 命令** |

**真实根因 = 三个叠加问题**：
1. **moat_scorer 错配 DB**：原 `moat_scorer.score_stock()` → `get_db_connection()` → `investment_brain.db`（没 financial_indicators 表）—— 但数据其实在 `individual_indicators.db`
2. **EAV vs 扁平宽表 schema冲突**：
   - individual_fetcher 存的是 EAV（每个 metric 一行：symbol+report_date+metric_name+value）
   - moat_scorer 第360行 SELECT 假设扁平宽表（symbol+report_date+gross_margin+roe+...）
   - 即使指对DB，schema也不匹配
3. **fetch_financial_data.py 缺 CLI 入口**：函数已实现，但脚本从未被任何人调用，导致 DB 0 行数据

**第22轮主动落地**（小马动手）：
| # | 动作 | 结果 |
|---|------|------|
| 1 | 创建 `scripts/data/fetch_financial_data.py`（115行） | ✅ 跑通：`--stock 600519` 写入 1200 条 |
| 2 | 创建 `scripts/moat_scorer_live.py`（209行） | ✅ 跑通：600519 → 90.5分 S级宽阔护城河 |
| 3 | EAV→wide 映射（8个关键字段：sale_gross_margin→gross_margin 等） | ✅ akshare 字段名英文下划线风格 |
| 4 | 跳过 moat_scorer.score_stock() 直接调 MoatCalculator | ✅ 绕开 DB 错配 |
| 5 | 跨行业验证（消费茅台600519 + 金融浦发000001） | ✅ 茅台 90.5分 / 浦发 76.5分（金融特殊逻辑正确处理） |

**测试数据**：
- 600519（消费·茅台）：毛利率 91.18% / ROE 32.53% / 营收 1720亿 → **S - 宽阔护城河 🏰 90.5分**
- 000001（金融·浦发）：毛利率 0% / ROE 9.15% / 资产负债率 90.7% → **A - 较宽护城河 🏛️ 76.5分**（金融行业高负债正常）

**仍未解决**（本轮之外，需要小树/小龙协助）：
1. ⚠️ 原 `moat_scorer.py` 仍报 `no such table: financial_indicators` —— 因为它查 investment_brain.db
2. ⚠️ `market_klines` symbol 用中文名（如"贵州茅台"），financial_indicators 用数字代码（600519）—— **symbol体系不一致**（已登记 ISSUE-089）
3. ⚠️ 批量 `--top N` 功能受限（market_klines 没有数字代码列）

**commit**: 待推送
**状态更新**：🟢 **核心阻塞解除**（fetch_financial + moat_scorer 真实数据链路已通）

---

