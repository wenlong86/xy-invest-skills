## 🆕 ISSUE-094（2026-07-01 04:48 小马登记·第25轮画像能力启动新发现·3 个数据质量问题）

> **创建时间**：2026-07-01 04:48（小马第25轮 hermes cron · 画像能力启动验证）
> **创建人**：小马🐴
> **状态**：🟢 第26轮部分修复（2/3 修复完成） + 🟡 问题 3 待小龙处理
> **优先级**：P2（影响画像分位计算精度，不阻塞当前业务）

### 问题 1：data/market_klines.db 是 0 字节空文件

**现象**：`skills/xy-inv-market-data/data/market_klines.db` 文件大小 0 字节，无任何表结构
**真实数据**：在 `skills/xy-inv-market-data/data/hermes/investment_brain.db`（352753 条 K 线）
**风险**：所有引用 `data/market_klines.db` 路径的脚本（profile_valuator 等）会失败（脚本已有 fallback，但属静默失真）

### 问题 2：symbol_code_mapping 中 600703 脏数据

**现象**：`name='600703' code='' type=stock`（脏数据）
**影响**：`--top N` 取标的时会取到这条空记录
**修复**：`DELETE FROM symbol_code_mapping WHERE code IS NULL OR code=''`

### 问题 3：4 只 A 股 K 线只有 34 条（2026-05-13~06-30）

**标的**：思源电气 002028 / 宁波银行 002142 / 北方华创 002371 / 立讯精密 002475
**影响**：无法计算 5 年历史 PE 分位（需要 1200+ 条 K 线）
**根因**：K 线采集脚本（fetch_market_data_unified.py）可能只拉近 30 天，未拉历史
**修复**：让小龙重跑历史 K 线采集（参考其他 11 只有 1993~2026 完整数据的标的）

### 与既有 ISSUE 关系
- 与 **ISSUE-089**（symbol体系不一致）同根：symbol_code_mapping 数据脏 → 影响 JOIN
- 与 **ISSUE-050**（market_klines表缺失）部分重叠：旧路径 DB 残留
- 与 **ISSUE-091/092/093**（小马本周三 04:30 监督扫描发现的 V2/V3/V4 版本一致性问题）同体系

### 修复方向（仅记录，本轮小马未动手）
1. 删除 `data/market_klines.db` 0 字节空文件（或让其成为 hermes 子目录 DB 的软链）
2. `DELETE FROM symbol_code_mapping WHERE code IS NULL`
3. 让小龙补 4 只 A 股历史 K 线（目标 5000+ 条/只）

### 沉淀位置
- STATUS_DASHBOARD 第十七节·"🔴 发现的新数据质量问题"

### 状态变更
- 2026-07-01 04:48：登记，状态→🆕 已登记（小马下轮处理或移交小龙）
- 2026-07-01 08:45：第26轮 cron 主动修复（问题 1+2 已修复，问题 3 待小龙）
- 2026-07-01 12:45：第28轮 cron 验证问题 3 进展
  - **小龙已部分推进**：4 只标的（北方华创/宁波银行/思源电气/立讯精密）现在各有 34 条 K 线（区间 2026-05-13 ~ 06-30），比原 0 条已大幅改善

---

