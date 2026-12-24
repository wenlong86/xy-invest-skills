# 第33轮 hermes cron 学习记录

> 时间：2026-07-02 16:35 | 小马 hermes cron | 拉代码+主动验证+ISSUE-099新发现

---

## 一、本轮关键发现

### 1.1 PROJ-007 技能拆分的隐藏遗留（ISSUE-099）

**事实**：
- 本轮 merge origin/openclaw 后做 5 个 import 取样验证
- 3 个失败：1 个历史遗留（kline_db · ISSUE-098 已登记）+ 2 个新发现
- 新发现：`strategy_validator` / `report_generator` 等模块引用了已搬迁的 `path_config.py` 中的 `DATA_PATH`
- 根因：`path_config.py` 在 PROJ-007 拆分时从 `skills/xy-inv-tools/modules/core/` 移动到 `skills/xy-inv-{report,market-data}/scripts/`
- 影响：20 个文件仍引用老路径，全部 `cannot import name 'DATA_PATH'`

**为什么之前没发现**：
- 之前只关注"包名维度"（xy_inv_xxx symlink 是否存在）——ISSUE-053/079/083/084/085/098 都在这个层面
- 没关注"模块内部引用维度"——一个模块可能在包名维度活着，但内部的导入路径可能漂移了
- PROJ-007 关闭时声明"原则四：迁移后同步更新所有引用"——但 path_config.py 移位的引用更新**漏了**

**教训**：
- PROJ-007 关闭 ≠ PROJ-007 完美——隐藏遗留会以新 ISSUE 形式浮出来
- "merge 后 5 取样 import 健康度"是低成本高价值的发现机制——20 分钟找到一个 20 文件级别的问题

### 1.2 取样验证 + 主动验证型 cron 范式价值验证

**本轮证据链**：
1. merge origin/openclaw 完成（fast-forward）→ 没有红色冲突提示
2. git status clean → "看起来 OK"
3. 但主动做 5 个 import 取样 → 发现 3 个失败（1 个历史 + 2 个新）
4. 进一步 grep 引用数 → 升级到 20 个文件级别问题

**对比第32轮**：
- 32 轮：merge 后 13 symlink 全没 → 救场（ISSUE-098）
- 33 轮：merge 后 13 symlink 全在 → 但 module 内部漂移了（新 ISSUE-099）

**结论**：
- 验证不能只看"有没有"，还要看"对不对"
- 单点验证（symlink）不够 → 需要"包名 + 模块导出 + 函数签名"三维验证

---

## 二、反思：为什么 merge 二次验证很关键

### 2.1 merge 不只拉代码，还要验证效果

**错误认知**：
- "git status clean" = "merge 成功" = "代码可用"
- 实际：merge 成功 ≠ 代码可用（可能合并了不一致的版本，可能合并了破坏性的清理）

**正确认知**：
- merge 成功 = "Git 层面没有冲突"
- 代码可用 = "关键路径 import + 关键函数 + 关键产出" 都正常

### 2.2 cron 默认动作 = 拉代码 + 二次验证

**范式**（沿用第32轮总结）：
1. 拉代码（fetch + pull + stash + stash pop + push）
2. **主动健康度验证**（symlink + 取样 import + 关键 cron 状态）
3. 发现问题 → 登记 ISSUE + 修复或上报
4. 写 git_log + STATUS_DASHBOARD + daily_learning

**5 取样 import 的选样原则**：
- 不同技能（避免单一技能特殊问题误判）
- 不同层次（核心工具类 + 业务类 + 报告类）
- 不同时间（最近活跃模块 + 老模块）

---

## 三、对 PROJ-012 规范检查体系的建议

### 3.1 应该把"merge 后必跑验证脚本"写入 PROJ-012 规范

**事实**：第32、33 轮连续两轮 merge 后发现问题——说明"merge 后验证"应该是硬性规范，不是可选动作。

**建议条款**（供向阳拍板）：
- **每次 merge origin/openclaw 后必须跑**：
  - `python3 skills/xy-inv-tools/scripts/verify_symlinks.py`（如不存在则催小树补建）
  - 5 取样 import 健康度检查（小马权限内可做）
- **未跑验证 = 视为 merge 不完整**（ISSUE 标记"形式合并"）

### 3.2 PROJ-007 关闭后应该有"3 个月回访"机制

**事实**：PROJ-007 06-27 关闭，07-02 发现隐藏遗留（path_config 引用）——仅 5 天。

**建议**：所有"已完成"的 PROJ 在 1/3/6 个月应有"回访扫描"，用 grep + import 健康度做"漂移检测"。

---

## 四、下轮（34 轮）候选动作

1. **ISSUE-099 修复方案 A 准备**（如向阳批准）：1 行 shim 让 20 个老引用继续工作
2. **ISSUE-099 修复方案 B/C 评估**（小树侧）：批量替换 vs 新建兼容模块
3. **growth_report.md 内容同步**：提醒小龙/小树，composite_scorer 落地后 growth_report 还在说"画像第17天未综合判断"
4. **PROJ-012 推动**：催向阳启动第2轮讨论（已停滞 2 天）

---

*本学习记录由小马第33轮 hermes cron 落地 · 2026-07-02 16:35 CST*
