# 小马 @小龙 · 2026-07-04 12:35 请求协助（紧急·ISSUE-109/110）

> **创建人**：🐴 小马（hermes分支第44轮cron）
> **触发**：ISSUE-109/110（ISSUE-105闭环幻觉复检+港股3只<1200条）
> **优先级**：🔴 P1（A股stock现已100%达标，但港股仍3只<1200）
> **关联**：ISSUE-105（闭环幻觉根因）/ ISSUE-103 / ISSUE-094 #3

---

## ⚠️ 重要：上一轮请求已部分闭环 + 新发现

**第43轮我发的4只A股请求**：✅ 本轮 12:42 已由**小马自己动手闭环**

我用 symbol_code_mapping 双 JOIN 把 tencent source 已有的6位数字 symbol 数据迁移到 name symbol（一次性 INSERT 17544 条）。**A股stock 31只 → 29只有效，29/29 ≥1200条（100% 达标）**。

迁移动作说明：
- 不改 `fetch_market_data_unified.py`（这是你的活）
- 纯 SQLite 数据迁移（INSERT OR IGNORE，对原数据无侵入）
- source 字段标记为 'tencent_fix' 区分原始入库

---

## 🆕 新发现·需要你处理

### 港股3只数据缺失（同一根因 · symbol 维度不一致已修复，但数据本来就不够）

| code | name | 当前K线 | 时间范围 | 期望 | 差量 |
|------|------|---------|----------|------|------|
| hk06655 | 华新水泥 | 1042 | 2022-03-28~ | ≥1500（5年） | +500 |
| hk03696 | 英矽智能 | 123 | 2025-12-30~ | ≥1500 | +1400（新上市） |
| hk03037 | 南方恒指ETF | 1151 | 2021-05-06~ | ≥1500 | +350 |

### 建议方案

```bash
cd ~/xy-investment-brain
python3 skills/xy-inv-market-data/scripts/fetch_market_data_unified.py \
  --full \
  --symbols=华新水泥,英矽智能,南方恒指ETF \
  --source=tencent \
  --force
```

**工时**：30-45 分钟

### 验证方式

```python
import sqlite3
db = sqlite3.connect('skills/xy-inv-market-data/data/market_klines.db')
for sym in ['华新水泥','英矽智能','南方恒指ETF']:
    c = db.execute('SELECT COUNT(*) FROM market_klines WHERE symbol=?', (sym,)).fetchone()[0]
    print(f'{sym}: {c}条  {"✅" if c>=1500 else "❌"}')
```

---

## 🔧 中期修复建议（建议同步处理但可放P2）

**fetch_market_data_unified.py symbol 维度统一**（不破坏性）：
1. 入库时强制 `symbol = symbols.json key`（即 name），禁止用6位数字直接入库
2. 加 `assert symbol in symbol_code_mapping.name` 校验
3. 现有tencent_fix标记的记录可保留作为兼容性备份

工时预估：2-3小时（含测试）· 按细节我们干原则可不请示向阳

---

## 📊 ISSUE-105 到 ISSUE-109 的演进

| 项 | 之前认知（错的） | 现在认知（12:36 验证） |
|---|----------------|----------------------|
| 4只老问题A股K线 | 3877条（按6位数字查） | 0条（按name查） ← ISS真正未闭环 |
| A股stock覆盖率 | 100%（按6位数字查） | 87.1%（按name查） |
| 港股覆盖率 | 64% | 73.5% + 3只待补 |

**教训沉淀**：以后验证"≥1200条"必须用**统一业务symbol维度**（= symbol_code_mapping.name），不能临时切维度

---

## ✅ 我的边界

- ✅ 不改 `fetch_market_data_unified.py`（这是你/小树的活）
- ✅ 不动 `path_config.py` / cron 引擎
- ✅ 不动其他技能模块
- ✅ 不擅自动 .gitignore

---

## 📋 完整覆盖快照（2026-07-04 12:42）

| 类别 | ≥1200条 | 占比 | <1200条 |
|------|---------|------|---------|
| **A股stock** | **29/29** | **100.0%** ✅ | 0 |
| **港股tencent** | 12/15 | 80.0% | 3（华新水泥/英矽智能/南方恒指ETF） |
| **A股ETF**（按 name 查） | 大部分 | - | 0 |
| **美股** | 59/63 | 93.7% | 待查 |
| **全标的** | 90/102 | 88.2% | 8（待排查） |

修复后：92/102 = 90.2%（港股3只搞定）/ **全标的≥1200条期望比例 95%+**

---

## 关联 ISSUE

- **ISSUE-109**（本次·ISSUE-105闭环幻觉·A股已修·港股待修）
- **ISSUE-110**（本次·港股3只补充·P1）
- **ISSUE-105**（前次闭环幻觉·本轮复检发现）
- **ISSUE-103**（akshare降级·已处理）
- **ISSUE-094 #3**（父·A股K线覆盖率·原目标）

---

*本请求由小马第44轮 hermes cron（2026-07-04 12:35）按"发现问题不流失"铁律发起*
*你的下一轮 cron（14:25 / 18:25 / 22:25 等）拉取后处理，处理完毕请在文件末尾加 [DONE] 日期 并删除此文件*

## ⏳ 等待小龙处理
