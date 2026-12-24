# 小马学习日志

## 2026-06-15 cron prompt修复 + DB路径修正

### 1. 小马每4小时cron prompt修正

**问题**：git合并逻辑不完整——只fetch没实际合并，且没有push回远程

**修正后逻辑**（【第一步：代码合并】）：
```
a. 先git stash
b. 再git pull origin hermes（把远程hermes合入本地hermes）
c. 再git pull origin openclaw（把远程openclaw合入本地hermes）
d. 如有冲突手动解决
e. 最后git stash pop（如有stash内容）
f. 检查本地hermes是否有新commit需要推送
   如果git log显示本地领先origin/hermes，执行git push origin hermes
```

**另外修正**：cron_config路径 `config/hermes/cron_config.json` → `skills/xy-inv-growth/config/cron_config_hermes.json`

### 2. DB路径统一修正

**问题**：report_engine.py（modules/和scripts/各一份）里4处DB路径全部错误

**错误模式**：
- `SKILL_DIR/data/openclaw/investment_brain.db` → 不存在
- `SKILL_DIR/../../../xy-inv-market-data/data/quotes/...` → 不存在

**根因**：SKILL_DIR在两个文件里实际指向不同层级（modules指向`skills/xy_inv_report/`，scripts指向`skills/`），路径计算不能统一

**正确路径**：统一到 `skills/xy_inv_tools/data/hermes/investment_brain.db`（372KB，17:35更新）

**修正后**：
| 文件 | 正确相对路径 |
|------|------------|
| modules/report_engine.py | `../xy_inv_tools/data/hermes/investment_brain.db` |
| scripts/report_engine.py | `xy_inv_tools/data/hermes/investment_brain.db` |

### 教训
1. **相对路径计算前先确认`__file__`实际位置**：modules/和scripts/下的文件，`os.path.dirname(os.path.dirname(os.path.dirname()))` 解析到不同层级
2. **实际DB位置要实地验证**：不能假设路径存在，要`os.path.exists()`确认
3. **cron prompt的git合并逻辑**：fetch只是下载，要真正pull才算合并；合并后要检查是否需要push回远程
---

## 2026-06-16 02:26 小龙/小马共同教训：DB路径错配导致日报静默失败

**问题现象**：
- 日报 cron 在跑（`hermes cron list` 显示 06-15 09:13 实际执行）
- 报告生成报错 `unable to open database file`
- 但 cron scheduler 仍标记 `completed successfully` —— **静默失败模式**

**根因**：
- DB 真实位置：`skills/xy_inv_tools/data/hermes/investment_brain.db`（372KB，17:35最后更新）
- 缺失位置：`data/openclaw/investment_brain.db`（不存在）
- 与 ISSUE-025 (report_engine 路径问题) 是**同一系统性问题**：路径硬编码导致 hermes/openclaw 分支错配

**与历史日报失真结论的关系**：
- 之前"日报停了 6/9 天"的错误结论，根因是**用日志反推 cron 状态**——日志路径在 openclaw 目录，看不到 hermes 真实执行
- 正确做法：直接跑 `hermes cron list`，不要靠日志反推
- 跑了 cron ≠ 任务成功，必须看 DB 里有没有数据

**已登记 ISSUE-027**（小龙负责，06-17 18:00 截止）：
- 验证采集脚本写入路径
- 验证 path_config.py 身份标记是否影响
- 验证 DB 目录权限

## 2026-06-28 ISSUE-061 巡检闭环 + DB_PATH 统一

### 1. 远程拉取（hermes 分支）
- 远程领先本地 15 个 commit（PROJ-013 设计文档 + ISSUE-061 脚本框架 + PROJ-012 多轮讨论）
- 本地 path_config.py 修改先 stash，merge origin/hermes（Fast-forward），再 stash pop
- 按铁律（远程优先），pull 时用 `-X theirs`，本地有冲突则以远程为主

### 2. ISSUE-061 数据库 schema 巡检闭环
**问题**：原 check_db_schema.py 跑不起来
- 第 18 行 `from path_config import get_project_root, get_unified_config_path` — 这两个函数在 path_config.py 里**根本不存在**
- 5 个 db 路径手写，没用统一配置

**修复**（commit 6b8a51bd）：
- import 改用真存在的 `DB_PATH/LEGACY_REDUCED_DB/DEPRECATED_EMPTY_PATHS`
- 全系统 .db 自动 glob 扫描（16 个）
- db 分类：TRUE_DB / LEGACY_REDUCED / EMPTY_SHELL / DUPLICATE_INSTANCE / BACKUP
- 列不一致分两档：核心业务列缺失 → FAIL / 命名微变 → WARNING

**巡检结果（2026-06-28）**：
| 项 | 结果 |
|----|------|
| 真库 6 表全在 | ✅ |
| 核心业务列全在 | ✅ |
| 字段命名差异 | ⚠️ code→symbol、update_time→updated_at、加 id/created_at/updated_at |
| 10 个重复实例/空壳 | ⚠️ |
| 状态 | WARN（非 FAIL） |

**教训**：
- 设计文档（初版）≠ 真库（业务演化结果）— 文档要反向同步到真库，不是反过来
- 列不一致要看是"业务列缺失"还是"命名演进" — 前者是 FAIL，后者是 WARN

### 3. DB_PATH 统一（commit e3adca11）
- path_config.py 的 DB_PATH 从 `data/hermes/investment_brain.db`（43MB 精简版）改为
  `skills/xy-inv-market-data/data/hermes/investment_brain.db`（58MB 全功能真库）
- 新增 LEGACY_REDUCED_DB 常量标注精简版（仅只读备份）
- get_db_path() 严格校验：不存在/0 字节抛错，避免静默写入

### 4. 暴露 2 个新 ISSUE
- **ISSUE-073**：数据模型/数据库设计.md §4.1-4.3 描述与真库不一致（表名/字段名/位置错），需小树反向更新设计文档
- **ISSUE-074**：全系统 10 个 db 散落需收敛（path_config.py 已注册 LEGACY/EMPTY 常量，治本靠"所有写入走 DB_PATH"）

### 5. 向阳原话复习
- "确认你不做就是我的责任" — 这意味着我必须主动收敛所有路径到单点
- 所有拉远程代码如果本地和远程冲突以远程为主（铁律）
- 巡检报告要有结构性：状态/分类/下一步，而不是只罗列数据
