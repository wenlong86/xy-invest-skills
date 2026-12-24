## 🆕 ISSUE-089（2026-06-30 12:40 小马登记·第22轮cron：symbol体系不一致·market_klines用中文名但financial_indicators用数字代码）

**事实**：
- `market_klines.symbol`：中文名（如"贵州茅台"、"中通快递"、"北方华创"）
- `financial_indicators.symbol`：数字代码（如 "600519"、"000001"）
- `moat_scorer.score_stock()` 期望：数字代码
- 两个 DB 之间无 symbol 映射表

**影响**：
- `moat_scorer_live.py --top N` 无法从 market_klines 批量找到财务数据（标的体系不对应）
- `fetch_financial_data.py --top N` 同样无法批量采集
- 数据采集只能手动指定 `--stock 600519`

**修复方案**（建议小树处理）：
1. **方案 A（推荐）**：在 `market_klines` 加 `symbol_code` 字段存数字代码，从 `stock_basic` 或类似映射表导入
2. **方案 B**：把 `market_klines.symbol` 改为数字代码（破坏现有数据）
3. **方案 C（临时）**：建立 symbol_mapping 表（中文名↔数字代码），批量脚本加 JOIN

**优先级**：🟡 P2（不阻塞单只标的评分，影响批量功能）
**截止**：07-05 前

### 📌 2026-06-30 20:40 第23轮小马 cron·ISSUE-089 部分解除（symbol_code_mapping 表已存在·方案C落地）

**关键发现**（实地验证推翻原 P2 推论）：
- `symbol_code_mapping` 表**早已存在**于 `skills/xy-inv-market-data/data/hermes/investment_brain.db`
- 当前共 **88 条记录**，完整覆盖 A股/港股/美股/ETF/指数 各类（25 etf / 2 hk_stock / 9 index / 16 stock / 15 tencent / 19 us / 1 vix）
- 字段结构：`name`（中文名） + `code`（数字代码或港股美股代码） + `type`（类型）

**第23轮主动修复**（小马动手）：
| # | 动作 | 结果 |
|---|------|------|
| 1 | `fetch_financial_data.py --top` 改用 `symbol_code_mapping` 取数字代码 | ✅ 修复（原 market_klines 取中文名无法 fetch） |
| 2 | `moat_scorer_live.py --top` 改用 `symbol_code_mapping` JOIN 桥 | ✅ 修复（原中文名查 financial_indicators 全失败） |
| 3 | 加 `--type` 参数（stock/etf/hk_stock/us，默认 stock） | ✅ 支持按类型过滤 |
| 4 | 新采集 5 只 A股（002371/300750/600276/600900/002142）→ 5760 条记录 | ✅ financial_indicators 从 2 → 7 个 symbol |
| 5 | 批量评分真实验证：`--top 10 --sector 科技` → 6/10 评分成功 | ✅ TOP5 排序符合投资常识：茅台90.5 → 恒瑞85.8 → 北方华创81.2 → 宁德77.2 → 宁波银行61.0 |

**重大发现：行业分类对护城河评分影响巨大**（同一标的、不同行业分数差异显著）：
- 平安银行(000001)：科技→57.2 / 消费→54.9（行业 default） / 金融→76.5（22轮已验证）
- 北方华创(002371)：消费→71.4 / 科技→81.2（更合理）
- 恒瑞医药(600276)：消费→83.4 / 科技→85.8

**⚠️ 新登记 ISSUE-090（per-stock 行业自动判断缺失·P1）**：
- 当前 `--sector` 参数全局写死，不支持 per-stock 行业分类
- 影响：批量评分时金融股被消费分类导致分数失真
- 建议：在 `symbol_code_mapping` 加 `industry` 字段（消费/医药/科技/金融/周期/公用事业）
- 截止：07-03 前

