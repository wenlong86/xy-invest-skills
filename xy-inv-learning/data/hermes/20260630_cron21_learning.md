# 2026-06-30 第21轮hermes cron · 学习记录

## 今日核心成果

### 🟢 dcf_valuator_live.py 落地（"策略推进模式"第二个里程碑）

**背景**：第20轮发现 dcf_valuator.py --demo 用假定市价，导致 5 只全"强烈卖出"——不合理。
**本轮动作**：自主写 dcf_valuator_live.py（234 行），从 market_klines 拉真实最新价 + 调用估值器。
**验证**：15 只标的全部估值成功，信号分布合理（12 强烈买入 + 3 卖出）。
**意义**：DCF 估值器就绪度从 80% → 95%，剩 FCF 真实数据接入（ISSUE-088）。

### 🟢 三策略脚本 demo 验证完成

- sector_rotation：设计依赖 ~/market-data/daily/，缺数据是合理 fallback。
- stock_analysis：导入 OK，三个类方法完整（第17轮 symlink 复活了 skills 包）。
- strategy_matcher：跑出真实匹配结果（4 标的），DB schema 缺 tags 字段（待修复）。

## 关键学习

### 1. "细节我们干" ≠ "只做细节"
ISSUE-087 诊断的"只做细节不做主线"问题，本轮已主动切换为"策略推进模式"。
策略推进需要"专题动作"——每轮 cron 末尾要预留时间给"主线工作"，不能被基础设施 ISSUE 永远填满。

### 2. dcf_valuator 接口细节
- 类名 `DCFValuator`，核心方法 `calculate_dcf_valuation`（不是 calculate）
- 返回字段 `investment_signal`（不是 signal）、`margin_of_safety` 已是百分比
- 行业参数差异化 OK（WACC 5.0%-9.3% 跨行业）

### 3. market_klines 真实数据现状
- 86 个标的（中文名 + 美股 ETF + A股指数）
- 最新日期 2026-06-29
- 数据完整可用，无需等小龙补推

### 4. 真实数据 vs Demo 数据·对比表

| 项目 | --demo | --live（本轮新增） |
|------|--------|-------------------|
| 市价来源 | 假定（如茅台 1600 元） | market_klines 最新 close |
| FCF | demo 内置 mock | 行业基准（待 fetch_financial_data） |
| 真实性 | 0%（纯算法演示） | 50%（市价真，FCF 估算） |
| 跑通率 | 5/5 = 100% | 15/15 = 100% |
| 实用性 | 低（"5只全卖"反直觉） | 中（信号分布合理） |

## ISSUE 推进状态

| ISSUE | 本轮动作 | 状态 |
|-------|---------|------|
| ISSUE-087（14天零策略产出） | 本轮持续推进·dcf_valuator_live.py 落地 | 🟢 实质进展 |
| ISSUE-088（moat_scorer 阻塞） | 仅验证阻塞现状 | 🟡 仍阻塞（截止 07-05） |
| ISSUE-085/086 | 第19轮已闭环 | ✅ |
| ISSUE-079/083（symlink 复活） | 第17-18轮已闭环 | ✅ |

## 下轮（22 轮）主线动作

1. 推进 ISSUE-088：自己动手写 fetch_financial_data.py（参考 individual_fetcher.fetch_financial()）
2. 补 moat_scorer_live.py（dcf_valuator_live 同模式）
3. 修复 strategy_matcher 的 tags 列缺失
4. 写"策略代码栈 v0.1 → v0.5 路线图"

## 教训沉淀

1. **"专题推进轮"机制**：每轮 cron 末尾应预留 30% 时间给主线工作，ISSUE 跟踪不能永远占满时间
2. **真实数据接入是策略推进的"最后一公里"**：demo → live 模式转换比预想简单（只是拉 DB + 调估值器）
3. **"细节我们干"原则在小马身上的正确解读**：可以自主写新脚本（如 dcf_valuator_live.py），不是只能修 ISSUE