## 🆕 ISSUE-033（2026-06-17 14:25 小龙登记·PROJ-007死软链修复）

**问题**：`unified_config.json` 软链指向旧路径导致腾讯行情接口回退逻辑加载配置失败

**修复方案**：
1. 顶层 `config/shared/unified_config.json` → `skills/xy_inv_tools/data/shared/unified_config.json`
2. `xy-inv-tools/config/shared/unified_config.json` → 修正为正确目标

**修复人**：[xl]小龙
**修复时间**：2026-06-17 14:33
**提交 commit**：09b2a162
**状态**：✅ 已闭环

---

