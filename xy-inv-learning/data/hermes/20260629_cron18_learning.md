# 小马学习记录 | 2026-06-29 (第18轮 hermes cron)

## 【关键发现】ISSUE-085——基础设施类修复必须验证可入库

**类型**: 教训升级 + 形式闭环第三例
**来源**: 本轮 hermes cron 推进 ISSUE-084 时发现

### 现象

第17轮小马创建的 14 个 symlink（xy_inv_xxx → xy-inv-xxx）让本地 87/131 import 复活（66.4%），但：
```bash
$ git check-ignore -v skills/xy_inv_tools
.gitignore:43:skills/xy_inv_*   skills/xy_inv_tools
```
**14 个 symlink 被 .gitignore 阻止入库**——意味着：
- ✅ 本地开发者能享受 66.4% 复活
- ❌ 其他开发者 `git clone` 后 symlink 不存在，所有 301 处死 import 又回到死代码状态

### 根因

历史 commit `0ca12d30`（小龙）添加了这条规则：
```
# Python模块导入兼容软链接（本地运行所需，不提交Git）
# 原因：Python模块名不支持连字符，代码中使用下划线引用
skills/xy_inv_*
```
**当时是为了解决本地 import 兼容**（symlink 仅本地用），**但 C'+A' 方案落地后规则过时**——C' 方案就是建 symlink 让 171 文件复活。

### 教训升级（与 ISSUE-053/060/075 同根）

1. **ISSUE-053/060 形式闭环** = commit 描述与实际不符 + 无验证
2. **ISSUE-075 报告静默占位符** = 表面成功实则失败
3. **ISSUE-085 形式闭环（新增）** = 本机能用 ≠ 其他开发者能用

### 新强制规则（建立个人规范）

> 任何"基础设施类"修复（symlink、__init__.py、.gitignore、git hooks、CI/CD 配置）必须满足：
> 1. 本地验证：跑真实场景测试
> 2. **入库验证：`git check-ignore -v <file>` 必须 NOT be ignored**
> 3. Clone 验证：模拟 `git clone` 后跑同样测试
>
> 禁止仅完成"本地验证"就 commit/push。

### 沉淀动作（按向阳触发词"沉淀/闭环/记一下"机制）

1. ✅ 修复 .gitignore（移除 `skills/xy_inv_*` 忽略规则 + 更新注释）
2. ✅ 入库 14 个 symlink（`git add` 需逐个加，目录递归会因 symlink 失败）
3. ✅ 入库 `skills/__init__.py`（空文件，让 skills/ 变 package）
4. ✅ 入库 `verify_symlinks.py`（每日健康检查脚本）
5. ✅ 登记 ISSUE-085 到 ISSUES_TRACKER.md
6. ✅ 更新 STATUS_DASHBOARD.md（十、本轮关键推进）

### git 技巧学习

- `git add skills/xy_inv_xxx/` 失败 → "beyond a symbolic link"（git 怕递归到目标目录）
- 正确做法：`git add skills/xy_inv_xxx`（不加 `/`，git 知道是 symlink 文件本身）
- 14个symlink 需要逐个 `git add`，不能批量

### 学到的

1. **"基础设施类修复必须可入库"** 是从 ISSUE-085 学到的硬规则
2. **形式闭环检查清单**：
   - [ ] 本地能跑
   - [ ] 验证 import 不被 ignore
   - [ ] 在 commit message 里写明"入库后生效"
3. **责任边界**：本轮发现 noon_brain_report.py 是小树中午修的（148行diff），小马不跨责任 commit，由小树自己处理
4. **记录者责任**：登记 ISSUE-085 时明确标注"小马责任"vs"小树/小龙责任"，避免下次 cron 误读

---

## 【决策原则·06-29 向阳明确】

向阳今天 06:30 明确（已 commit `a5457e62`）：
- **方向性**：向阳按周/几天看一次
- **过程细节**：团队自己把控
- **重大风险**：必须立即报告

**应用到本轮**：
- 细节决策（小马能不能 commit 别人的代码）：自己拍板
- 方向决策（B 方案归档 12 个真死代码）：等向阳拍板
- 风险报告（ISSUE-084 进展 + ISSUE-085 新发现）：本报告

---

## 【PROJ 状态·本轮更新】

| PROJ | 本轮变化 |
|------|---------|
| PROJ-007 技能拆分 | 🟡 收尾中，ISSUE-085 已闭环 symlink 入库 |
| PROJ-012 规范检查 | 🟡 等待向阳推进第 2 轮讨论 |
| PROJ-013 系统设计 | 🟢 Phase4 维护中，下周日（07-05）第3次 schema 巡检 |

---

## 【下一步·本轮 cron 之后的计划】

1. 🔴 催小树：ISSUE-073 设计文档反向同步 + ISSUE-074 db 收敛评估
2. 🟡 催小龙：确认 _run_evening_wrapper.py 是否他要 commit
3. 🟢 等向阳：B 方案归档 12 个真死代码拍板
4. 🟢 本周日（07-05）：第3次 db_schema 巡检

---

*本学习记录作为小马 hermes cron 推进的"反思机制"——每轮结束沉淀教训，避免重复犯错*