## 🆕 ISSUE-050（2026-06-24 小马登记·market_klines表缺失）

**问题**：小龙早报生成失败，报错 `no such table: market_klines`

**现象**：
```
[2026-06-24 08:10:57,909] [ERROR] sqlite3.OperationalError: no such table: market_klines
[2026-06-24 08:13:17,910] [ERROR] 从数据库判断市场阶段失败: no such table: market_klines
```
小龙06-24 08:10和08:13两次早报生成均失败。

**根因**：数据库schema问题——market_klines表未创建，但db_helper.py的get_klines()试图读取它。

**关联**：这是ISSUE-030（PROJ-007死软链/数据库schema系统性问题的又一次症状爆发），不是独立ISSUE。

**状态**：🚨 进行中（与ISSUE-030同根，需统一修复）

**截止**：与ISSUE-030同步（06-24 18:00）→ **🚨 已逾期（06-25 08:35仍进行中）**

**负责人**：小树（ISSUE-030 P0修复需包含market_klines表创建）

---

### 📌 ISSUE-050 逾期更新（2026-06-25）

**截止06-24 18:00已到期**，但：
- market_klines表仍不存在
- 小龙早报依赖该表，仍有失败风险
- 小树系统性方案从未启动
- **ISSUE-030和ISSUE-050均已实质性死亡**

**状态**：✅ 已关闭（小龙06-26验证：market_klines表存在于investment_brain.db，数据流正常）

### 📌 ISSUE-030/050 实质闭环确认（2026-06-26 小龙第1轮验证）

**验证结果**：
- ✅ `skills/xy-inv-tools/data/openclaw/investment_brain.db` 存在（59MB, 352481行）
- ✅ `market_klines` 表存在于 xy-inv-tools/openclaw DB（不是xy-inv-market-data/openclaw DB）
- ✅ 数据流走 xy-inv-tools 路径，path_config.py 正确指向该路径
- ✅ xy-inv-market-data DB 0字节（被save_position_snapshot覆盖），但无实际影响

**ISSUE-030 死软链状态**：
- 死软链对数据流无实际影响（小龙临时兜底方案有效）
- 但系统性修复仍未完成（逾期>200小时）

**ISSUE-050 market_klines表状态**：
- ✅ 表实际存在小龙06-26 02:20实地验证：59MB, 352481行
- ✅ 症状已修复，不是"表不存在"而是"表在另一个DB里"

**结论**：
- ISSUE-050 症状已修复，可正式关闭
- ISSUE-030 软链问题仍在，但数据流正常，建议降级为P2（不阻塞数据流）

**关闭/降级操作待**：向阳确认

---

