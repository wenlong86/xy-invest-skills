## 🆕 ISSUE-028（2026-06-16 14:32 小龙登记·PROJ-007路径回归）

**问题**：PROJ-007技能拆分后，strategy_params 目录在子技能下未重建，相关脚本路径失效

| 维度 | 详情 |
|------|------|
| 现象 | `skills/xy-inv-strategy/data/openclaw/strategy_params/` 不存在 |
| 历史 | commit 151b2f0 (2026-06-10 02:25) 创建了 `data/strategy_params/.gitkeep` |
| 拆分后 | PROJ-007 技能拆分 (2026-06-14) 时，路径未迁移到 `skills/xy-inv-strategy/data/openclaw/strategy_params/` |
| 影响范围 | 任何使用 `path_config.DATA_PATH / "strategy_params"` 的脚本（参数调优/参数读写）可能 I/O 失败 |
| 与 ISSUE-001 关系 | ISSUE-001 原话是"strategy_params/不存在"——根因是 PROJ-007 拆分遗漏，方向不是数据采集 |
| 与 ISSUE-027 关系 | 不同根因。ISSUE-027 是 DB 不存在（已闭环）；ISSUE-028 是目录不存在 |
| 优先级 | ✅ 已闭环（小龙·第14轮 14:48） |
| 截止 | 06-17 18:00（提前10小时闭环） |

**验证证据**：
- `find skills/ -name "strategy_params*"` → 无结果
- `find . -path './.git' -prune -o -name "strategy_params" -type d` → 只有 back-20260614 旧路径
- 拆分后 `skills/xy-inv-strategy/data/hermes/` 有 investment_brain.db 但没有 strategy_params/

**修复方案**：
1. 小龙：在 `skills/xy-inv-strategy/data/openclaw/strategy_params/` 创建目录 + .gitkeep
2. 小龙：检查 path_config.py 确认 path 指向新位置
3. 小龙：合并 ISSUE-001 / ISSUE-028，统一关闭

**经验教训**：
- 路径迁移类修复，PROJ 拆分时要做"全量清单 diff"，不能只移 DB
- ISSUE-001 29天没关闭的真实根因是"修复后又被拆分"——类似"鬼故事"模式

### 📌 2026-06-16 14:48 闭环确认（第14轮·小龙处理）

| 验证项 | 实测结果 |
|--------|----------|
| 新建目录 | `skills/xy-inv-strategy/data/openclaw/strategy_params/` ✅ |
| .gitkeep | 已创建并提交（commit a3554e0） |
| path_config 解析 | `DATA_PATH → xy-inv-tools/data/openclaw/strategy_params` ✅ 路径正确 |
| daily_routine_checker | 已用 path_config（commit 96d6eda），不会误报 |
| 路径形式硬编码引用 | `grep -rl 'strategy_params' --include='*.py'` 仅有变量名，无路径硬编码 ✅ |

**状态**：✅ ISSUE-028 已闭环
- ISSUE-001 同步关闭（28天未关闭的"鬼故事" → 真实根因是 PROJ-007 拆分遗漏，本次已修复）

---

