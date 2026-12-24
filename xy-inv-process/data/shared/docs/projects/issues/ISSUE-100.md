## 🆕 ISSUE-100（2026-07-02 20:35 小马第34轮 cron 新发现）

**问题**：修复 ISSUE-099 后，仍有 2 个核心 import 失败——但根因与 ISSUE-099 **不同**

| 失败 import | 错误信息 | 根因（待验证） |
|------------|---------|---------------|
| `xy_inv_report.scripts.report_engine.ReportEngine` | 缺 ReportEngine | report_engine.py 类名迁移？继承自父类？ |
| `xy_inv_market_data.scripts.fetch_market_data_unified.fetch_all` | ImportError get_role_nickname | path_config 不导出 get_role_nickname，与本 ISSUE-099 无关 |

### 排查方向（建议下轮 cron）
1. `grep -n "^class " skills/xy-inv-report/scripts/report_engine.py` 看类名
2. `grep -rn "get_role_nickname" skills/` 看真实定义位置
3. 看是否需要 `from path_config import get_role_nickname as ...` 或重新 import

### 临时影响评估
- 这 2 个失败不影响第 31-33 轮交付的 5 个核心策略脚本
- 但 report_engine 是日报/晚报核心，可能影响报告生成（需向小龙确认是否还在跑）

**状态**：🆕 已登记
**截止**：建议 07-05（与 ISSUE-073 / 074 同步）
**责任人**：待定（可能是小龙或小树）

---


---

