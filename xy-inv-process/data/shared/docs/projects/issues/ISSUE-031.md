## 🆕 ISSUE-031（2026-06-17 10:25 小龙登记·深市ETF 1开头规则盲区）

**问题**：`_infer_a_share_prefix` 函数对 `1` 开头的深市ETF（159xxx/分级基金150xxx）前缀推断错误

**根因**：规则只覆盖沪市ETF（51xxx/52xxx），漏了深市ETF

**修复方案**：增加 `if symbol.startswith('159') or symbol.startswith('150'): return 'sz'`

**修复人**：[xl]小龙
**修复时间**：2026-06-17 10:30
**提交 commit**：24a85722
**状态**：✅ 已闭环

---

