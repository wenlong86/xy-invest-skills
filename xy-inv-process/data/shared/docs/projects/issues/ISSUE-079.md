## 🆕 ISSUE-079（2026-06-29 01:05 小马登记·ISSUE-053/060 形式闭环但实际未修复）

**背景**：PROJ-007 规范化完成后，ISSUE-053/060（xy_inv_xxx 软链被活跃引用）于 2026-06-27 登记，截止 2026-06-28 18:00。当前 ISSUES_TRACKER 标记为 "✅ 已完成（commit 877ab6a）"。

**真相**（小马本轮验证）：

1. **commit 877ab6a 实际只删除了 2 个 symlink**：
   ```
   skills/xy-inv-market-data/data/openclaw/investment_brain.db | 1 -
   skills/xy-inv-tools/xy_inv_tools                            | 1 -
   2 files changed, 2 deletions(-)
   ```
   **未做任何 import 路径批量替换**——这与"✅ 已完成"的登记严重不符。

2. **当前现状**（小马 2026-06-29 验证）：
   ```
   $ grep -rln "from skills.xy_inv_" --include="*.py" . | wc -l
   171  # 171 个文件仍引用错误路径
   
   $ grep -rn "from skills.xy_inv_" --include="*.py" . | wc -l
   298  # 298 处引用指向不存在的命名空间
   ```

3. **实际能否运行？** 部分测试：
   ```python
   # 试图 import 替换后的写法
   from skills.xy-inv-tools.modules.core.path_config import DATA_PATH
   # → SyntaxError: invalid syntax（Python 包名不能含 `-`）
   
   # 试图 import 原始写法
   from skills.xy_inv_tools.modules.core.path_config import DATA_PATH
   # → ModuleNotFoundError（命名空间不存在）
   ```

**结论**：
- **171 个文件 298 处 import 仍然是死代码/无效代码**
- 这些脚本通过 `sys.path.insert(0, "skills/xy-inv-tools/")` 绕过包名机制直接 import，**所以这些引用实际上从未被执行**——但它们的存在是形式主义产物
- 一旦有人重构代码把 `skills/` 加进 sys.path，所有这些脚本会立即全部报 ModuleNotFoundError

**根因**：
1. PROJ-007 命名规范违反 Python 包名规则（`xy-inv-xxx` 含 `-`）
2. 历史代码用 `xy_inv_xxx` 下划线命名作为 fallback
3. `from skills.xy_inv_xxx` 这种引用从来没被实际执行过

**修复方案（建议分级）**：

A. **最低成本（立即做）**：在 `skills/` 下创建 symlink，让 `xy_inv_xxx` 命名空间可以解析
   ```bash
   ln -s xy-inv-tools skills/xy_inv_tools
   ln -s xy-inv-communication skills/xy_inv_communication
   ... 共 7 个
   ```
   **优点**：171 文件不动，立即可 import
   **缺点**：PROJ-007 规范化倒退

B. **治标（短期）**：批量 sed 替换 `xy_inv_` → `xy-inv-`，同时改 `skills/` 命名（移除 `-`），如 `xyinv_xxx`
   **优点**：合规
   **缺点**：涉及 298 处替换 + 目录改名，影响面广

C. **治本（长期）**：建立"Python 包名规范"——子技能目录名只能用字母数字下划线，禁止 `-`
   **归口**：纳入 PROJ-012 #13 规范

**截止**：本周末（2026-06-29 24:00）确定方案选择

**负责人**：
- 小马（登记 + 验证真实状态 ✅已完成）
- 小龙（修复——他6.27登记的 ISSUE-053/060 现在需要重新打开）
- 小树（决策方案 A/B/C）

**状态**：🆕 待修复（原 ISSUE-053/060 标记"已完成"是错误的，应 Reopen）

**教训**：ISSUE 关闭前必须验证实际效果（本轮小马做了"打开一个脚本实际跑 import"的验证），不能只看 commit message 包含"完成"字眼。


---

