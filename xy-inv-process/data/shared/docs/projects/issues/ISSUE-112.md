## 🆕 ISSUE-112（2026-07-04 12:10 午报生成 0 字符 1 行）

**状态**：🟡 已排查·等待下次午报验证修复（2026-07-06 12:10）

### 问题

`logs/noon_report.log` 显示 2026-07-04 12:10:17 触发午报生成，但结果是 **"报告内容: 16 字符, 1 行"**（前三天都是 6000+ 字符、264 行）。

### 根因（2026-07-04 16:42 第45轮 cron·小马实测排查）

**真正根因 = 2026-07-04 是周六,A股港股美股全市场休市**

- `format_report("noon")` 第1864-1871行 → 调 `should_send_report()`
- `should_send_report()` → `trading_calendar.should_send_report()` 第329行返回 `(False, "全市场休市", [])`
- `format_report` 返回 `"⚠️ 今天全市场休市，不生成报告"` = 16字符占位符
- 这是**预期行为**，不是 bug

### 衍生 bug：占位符会被推到向阳 QQ

`noon_brain_report.py` 第186行原本只检查 `"非交易日" in report`，**没检查"全市场休市"占位符** → return 0（成功）→ cron 任务认为成功 → 推送 16字符占位符到向阳 QQ 对话 → 污染向阳对话。

### 修复方案（已实施）

**P0-1**: `noon_brain_report.py` 第186行增加 `"全市场休市" in report` 检测
- return 1（不推送占位符）
- 本轮 16:41 实测：`python3 skills/xy-inv-report/scripts/noon_brain_report.py` → exit code = 1, stdout 空 ✅

**P0-2**（对称修复）: 同样修复 `daily_brain_report.py` / `evening_brain_report.py` / `weekly_brain_report.py`
- 三个脚本都有相同 bug（周末/节假日推送占位符）
- ✅ 本轮已 commit

### 衍生 bug：hermes cron 引擎周六触发问题（待登记 ISSUE-113）

cron 任务 `1949992b2a71` schedule = `"10 12 * * 1-5"`，按 cron 语义不应在周六触发，但实际周六 12:10 触发了 → **hermes cron 引擎的 1-5 解析有问题**（可能是把 1-5 当成 1-5号而不是周1-周5）。

### 修复效果

- 下次 cron（周一 07-06 12:10）应正常生成报告（5000+ 字符）
- 周末/节假日：脚本 return 1 → 不推送占位符 → 不污染向阳对话
- hermes cron 引擎周六触发问题（ISSUE-113）由小树/平台侧排查

### 责任分配

- 🐴 小马：✅ 本轮已修复 noon_brain_report.py + 对称修复 3 个脚本
- 🌳 小树：登记 ISSUE-113（hermes cron 引擎 1-5 解析 bug）

---

_本 ISSUE 由小马第45轮 cron（2026-07-04 16:42）排查闭环。教训：成功≠健康·占位符静默推送 = 污染对话。三步穿透法：1) 查日志时间戳对应日期 2) 看 format_report 实际返回 3) 验证 cron 引擎是否按 schedule 触发。_



