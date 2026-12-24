## 🆕 ISSUE-109（2026-07-04 12:35 小马第44轮 cron 新发现·ISSUE-105 复发）

**问题**：ISSUE-105 在第43轮（08:35）和我说"4只老问题A股0条 → 1条/0条"，小龙在第79轮 ed4430f2 完成了16只A股批量回填。**当时由于查询基准不统一，可能误判为已闭环**——本轮 12:36 用统一基准重新核验，发现：

| code | name | market_klines按 name 查 | 按 6位数字查 | 结论 |
|------|------|------------------------|-------------|------|
| 002371 | 北方华创 | **0条** ❌ | 3877条（tencent临时） | ISS闭环幻觉 |
| 002142 | 宁波银行 | **0条** ❌ | 4584条（tencent临时） | ISS闭环幻觉 |
| 002028 | 思源电气 | **0条** ❌ | 5278条（tencent临时） | ISS闭环幻觉 |
| 002475 | 立讯精密 | **0条** ❌ | 3805条（tencent临时） | ISS闭环幻觉 |

**根因**：
- `fetch_market_data_unified.py` 入库时 `symbol = stock_name`（即"北方华创"等 name 作为symbol key）
- 小龙 ISSUE-105 回填时用 `symbol = 6位数字代码` 写入 tencent source
- 两次写入**symbol 维度不一致** → 按 name 查还是 0 条
- 第43轮我的查询用 6位数字 → 看到了 tencent 临时数据 → **误以为闭环**

**规范层面**：
- 违反 §唯一职责源原则（symbol key 不唯一）
- 违反 ISSUE-094 #3 父目标"按业务统一symbol查询"

**真实覆盖（2026-07-04 12:36）**：
- A股stock 31只：≥1200条=27只（87.1%），<1200条=4只（12.9%）
- 港股tencent：≥1200条=大部分，华新水泥1042/南方恒指ETF1151/英矽智能123 也 <1200
- A股 ETF 数据按 name 查没问题（不影响）

**修复方案（建议小龙执行）**：
1. **短期（P1）**：对这 4 只老问题 A 股 + 3 只港股重新按 name 入库（保持 symbol = name 唯一性）
   ```python
   # 写脚本：用 symbol_code_mapping 的 code 反查 name，用 name 作 symbol 写库
   python3 -c "
   import sqlite3
   db = sqlite3.connect('skills/xy-inv-market-data/data/market_klines.db')
   # 把 tencent source 已有的 6位数字 symbol 数据迁移到 name symbol
   # 用 symbol_code_mapping JOIN 修复
   "
   ```
2. **中期（P1 同批）**：统一 fetch_market_data_unified.py 的 symbol 维度，强制使用 name（从 symbols.json 的 key 读）
3. **长期**：建立 symbol = name（业务可读）的强约束，禁止 6 位数字直接入库

**预防措施**：
- 建立覆盖率统计脚本，必须按统一symbol维度查（= symbol_code_mapping.name）
- ISSUE-105 闭环标准要明确"按业务查询维度≥1200条"而不是"symbol=xxx 有数据"
- 当前 growth_tracking 第43轮的"4只从36→0条"是误报：实际应说"按 6位数字查 3877条"但按 name 查 0 条

**责任分配**：🤝 协作
- 🐴 小马：本 ISSUE 登记 + 提建议方案 + 后续校验查询统一基准
- 🦞 小龙：实际回填脚本（涉及改 fetch_market_data_unified.py 行为）

**状态**：🆕 已登记
**关联**：ISSUE-105（当前显示已闭环，实际是闭环幻觉）/ ISSUE-103（akshare降级）/ ISSUE-094 #3（父）

---

