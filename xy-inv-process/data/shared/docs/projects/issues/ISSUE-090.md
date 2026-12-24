## 🆕 ISSUE-090（2026-06-30 20:40 小马登记·第23轮cron：symbol_code_mapping 缺 industry 字段·批量评分行业分类硬编码）

**背景**：本轮 cron 验证 `moat_scorer_live.py --top 10` 批量评分时，发现**行业分类参数全局写死**对评分结果影响巨大。

**事实链**：
- `--sector` 参数当前是全局 CLI 参数，对所有标的套同一个行业
- 同一只标的在不同行业下分数差异显著（10分上下）
- 例：平安银行(000001)：消费→54.9 / 科技→57.2 / 金融→76.5（22轮验证）
- 例：恒瑞医药(600276)：消费→83.4 / 科技→85.8

**根因**：
- `symbol_code_mapping` 表只有 `name` + `code` + `type`，**缺 industry 字段**
- `moat_scorer_live.py --top` 模式下无法 per-stock 自动取行业
- 必须人工 `--sector` 输入，批量场景无法批量分类

**修复方案A**（建议小树处理·原始方案）：
1. 给 `symbol_code_mapping` 加 `industry` 字段（枚举：消费/医药/科技/金融/周期/公用事业）
2. 从 `stock_basic` 或类似映射表导入（akshare 有 stock_individual_info_em）
3. `moat_scorer_live.py` 加 `--industry-auto` 开关：开启后 per-stock 自动取行业

**修复方案B**（2026-07-01 24轮小马实施·替代方案）✅ **当前生效**：
- 不动 schema，用 JSON 文件做 code→sector 映射
- 新建 `skills/xy-inv-stock-analysis/data/industry_mapping.json`（覆盖 15 只已采集 A 股）
- `moat_scorer_live.py` 加 3 个参数：
  - `--industry-map <path>` 默认指向 `data/industry_mapping.json`
  - `--no-industry-map` 强制使用全局 `--sector`
  - `get_sector_for(code)` per-stock 取行业（mapping/fallback 双源）
- 验证：15/15 批量评分全部用 per-stock 行业映射
- 跨行业分数失真问题已消除（最大差异从 21.6 分 → 仅同行业内微小波动）

**对比验证**（24轮实证）：

| 标的 | 消费 | 医药 | 科技 | **金融** | **制造** | 周期 | 公用事业 |
|------|------|------|------|---------|---------|------|---------|
| 600519 茅台 | **90.5** | 92.8 | 90.5 | 95.0 | 90.5 | 90.5 | 95.0 |
| 000001 平安银行 | 54.9 | 61.0 | 57.2 | **76.5** | 57.2 | 61.4 | 64.0 |
| 600276 恒瑞医药 | 83.4 | **91.8** | 85.8 | 85.5 | 85.8 | 89.9 | 91.6 |
| 002371 北方华创 | 71.4 | 78.9 | 81.2 | 78.8 | **88.6** | 89.0 | 88.9 |

**优先级**：🟢 已通过方案 B 核心阻塞解除（per-stock 行业映射落地）
**截止**：方案 B 已完成（24 轮）；方案 A（schema 迁移）仍可由小树后续推进，与方案 B 并行不冲突
**状态**：🟢 24轮方案 B 实施完成，核心阻塞解除。方案 A 等小树确认是否仍推进 schema 迁移

---

