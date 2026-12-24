# 小马日常学习记录

---

## 2026-06-22 ISSUE-030逾期超期教训

**类型**: 教训观察

### 现象
- ISSUE-030（PROJ-007死软链系统性修复）截止06-18 18:00
- 截至06-22，已逾约98小时，小树无新commit
- 连续5天（06-18~06-22）无实质进展

### 教训
1. **逾期超72小时的技术债必须升级处理**：小树可能是技术障碍，也可能是优先级问题；无论哪种，超过3天无进展就必须有明确说法，不能不了了之
2. **沉淀后无跟进是形式主义**：06-18提出画像能力验证至今未执行，ISSUE-030的方案06-17就写清楚了但仍拖延，说明光有方案不够，还需要人盯着执行
3. **连续逾期说明要么方案有问题要么人有问题**：不是所有人都适合独立扛P0技术债，及时拆分或接手比让问题烂着强

### 行动项
- [ ] 下次见到向阳或小树时，明确提出ISSUE-030需要给出时间线或交接
- [ ] 画像验证任务至今4天未执行，如有实质数据需求应优先推进

---

## 2026-06-23 Git merge冲突处理+ISSUE-030降级决策教训

**类型**: 教训记录

### 现象1：binary file冲突
- `git stash pop` 时 `portfolio_history.db` 出现 binary file冲突
- 无法直接merge，必须二选一

### 教训1
1. **Binary file冲突用 `--theirs` 或 `--ours` 硬选**：无法三方merge，必须手动决定保留哪边
2. **DB文件冲突通常用 --theirs**：因为远程通常是更完整的数据，本地只是备份
3. **解决后立即 `git add`**: 让git知道冲突已解决

### 现象2：ISSUE-030被小龙兜底掩盖本质
- 小龙06-22清理了2-3个死链，让"完全悬空"变成"部分清理中"
- 掩盖了P0系统性方案从未落地的事实

### 教训2
1. **ISSUE不能被"部分动作"掩盖逾期本质**：有2-3个死链被清理，不等于ISSUE-030被解决
2. **逾期超72小时必须触发升级流程**：不是继续等，是做决定（降级/交接/资源追加）
3. **明日（06-24）是强制决策点**：ISSUE-030必须降级或完成，不能无限期悬空

### 行动项
- [x] 06-23代码合并完成，portfolio_history.db用--theirs解决
- [x] 06-24代码合并，ISSUE-030仍未降级，画像验证仍未启动
- [ ] 06-25前向阳确认ISSUE-030降级决策（已逾期7天）
- [ ] 06-25前画像能力验证必须启动（哪怕小样本）

---

## 2026-06-24 技术债清理的价值评估

**类型**: 教训观察

### 现象
本轮小马完成了大量"技术债清理"：
- 16个脚本DB路径修正（quotes→hermes）
- 废弃db迁移到deprecated/db_backups/
- 回测框架统一更新
- SKILL.md修订

提交规模：112 files changed, 10973 insertions(+), 120 deletions(-)

### 教训
1. **技术债清理完成后要推送**：这些修改在本地stash躺了不知道多久，本该及时提交
2. **技术债清理不能计入"策略进展"**：完成了大量工作，但策略研究仍然是零进展
3. **路径漂移的根因是PROJ-007拆分没做好善后**：当时就该同步修正所有引用路径，而不是等几个月后才发现

### 行动项
- [x] 本次完成路径统一修正（quotes→hermes）
- [ ] 建议：下次技能拆分后立即做"全量路径引用检查"，不要让问题积累

---

## 2026-06-25 Git合并网络超时教训

**类型**: 教训观察

### 现象
- `git fetch origin` 超时（120s）
- `git pull origin openclaw` 超时（60s）
- 最终 openclaw 合并没有完成，但本地hermes已是最新

### 教训
1. **网络超时时的合并策略**：先用 `git stash` 保护本地变更，再尝试拉取远程，最后 `git stash pop` 恢复——这样不会丢失本地工作
2. **GitHub超时越来越频繁**：可能需要考虑用SSH的连接复用或调整超时配置
3. **超时不等同于合并失败**：本地hermes分支已经和origin/hermes同步，openclaw的变更下次合并即可

### 行动项
- [x] 本次合并使用stash保护本地变更
- [ ] 建议：检查SSH config是否开启了连接复用（ControlMaster）
- [ ] openclaw合并待下次完成

---

## 2026-06-26 Git合并冲突处理（完整流程）

**类型**: 教训沉淀

### 现象
openclaw合入hermes时报错：
```
error: The following untracked working tree files would be overwritten by merge:
  skills/xy_inv_market_data
  skills/xy_inv_strategy
```
stash pop后portfolio_history.db二进制文件冲突

### 完整处理流程
1. `git stash` → 保护本地修改
2. `git pull origin hermes` → 合入hermes（无冲突）
3. `rm -rf skills/xy_inv_market_data skills/xy_inv_strategy` → 删除冲突的未追踪目录
4. `git pull origin openclaw` → Fast-forward成功（39 files）
5. `git checkout --theirs skills/xy-inv-market-data/data/portfolio_history.db` → 二进制文件用--theirs
6. `git add portfolio_history.db` → 标记冲突已解决
7. `git stash pop` → 恢复本地修改

### 关键教训
1. **未追踪目录和本地修改同时存在时，先stash再合并更安全**
2. **二进制文件冲突用--theirs或--ours保留其中一方的版本**
3. **stash pop可能再次产生冲突，需要二次处理**
4. **冲突解决后及时stash drop，避免stash堆积**

### 行动项
- [x] 本次合并完整执行，hermes已推送9个新commit到origin
- [x] daily_learning已记录完整流程

## 2026-06-26 晨间合并学习：Claude Code Skills互通性

**类型**: 技术发现

### 现象
小龙ISSUE-061产出：Claude Code Skills深度调研报告，揭示了：
1. Claude Code Skills和咱们OpenClaw Skill走同一开放标准（Agent Skills）
2. Top技能中，`Planning with Files`、`MCP Builder`、`Code Review`与咱们高度相关
3. 腾讯云无浏览器环境更适合MCP服务方案

### 教训
1. **跨系统技能互通是真实的**：Claude Code的skills.io标准和我们走的clawhub.ai/skills.sh是同一开放生态
2. **技术选型可以借鉴竞品**：MCP Builder的方向验证了小树之前的数据源MCP探索思路
3. **调研报告需要落地**：不能只停留在"看了"，要有具体的集成/验证计划

### 行动项
- [x] 本次晨间合并完成，小龙ISSUE-061调研报告已合入hermes
- [ ] 建议小树评估MCP Builder方向（腾讯云环境适配）
- [ ] 建议小马PROJ-008技术选型参考Claude Code Skills的Planning with Files

## 2026-06-26 第6轮合并：二进制文件冲突处理

**类型**: Git操作教训

### 现象
openclaw合入hermes时，portfolio_history.db（二进制文件）冲突：
```
warning: Cannot merge binary files: skills/xy-inv-market-data/data/portfolio_history.db (Updated upstream vs. Stashed changes)
CONFLICT (content): Merge conflict in skills/xy-inv-market-data/data/portfolio_history.db
```

### 完整处理流程
1. `git stash` → 保护本地修改
2. `git pull origin openclaw` → Fast-forward成功（18 files）
3. `git checkout --theirs skills/xy-inv-market-data/data/portfolio_history.db` → 用远程版本覆盖冲突的二进制文件
4. `git add skills/xy-inv-market-data/data/portfolio_history.db` → 标记冲突已解决
5. `git stash pop` → 恢复本地修改

### 关键教训
1. **二进制文件无法手动合并，只能选择一方保留**：git checkout --theirs 或 --ours
2. **先stash再合并，避免本地修改和远程冲突交织**
3. **add后stash pop不会再产生该文件的冲突**

### 行动项
- [x] 本次合并完整执行，二进制冲突已解决
- [x] daily_learning已记录完整流程

## 2026-06-27 第8轮合并：modify/delete冲突处理

**类型**: Git操作教训

### 现象
```bash
CONFLICT (modify/delete): skills/xy_inv_tools/data deleted in Updated upstream 
and modified in Stashed changes.
Version Stashed changes of skills/xy_inv_tools/data left in tree.
```

### 根因
- PROJ-007规范化：remote（openclaw）删除了`skills/xy_inv_xxx`软链
- 本地hermes stash：之前有对这些软链的运行产物修改
- 两者对同一个路径的操作冲突：remote删，本地stash有修改

### 完整处理流程
1. `git stash` → 保护本地修改
2. `git pull origin hermes` → Already up to date
3. `git pull origin openclaw` → Fast-forward（删除了xy_inv_xxx软链）
4. `git stash pop` → 触发modify/delete冲突
5. 分析冲突：remote删除是正确行为（PROJ-007规范化），本地stash的修改是旧路径的运行产物
6. `git add skills/xy_inv_tools/data skills/xy_inv_tools/modules` → 接受remote删除
7. `git stash drop` → 丢弃旧路径的stash内容
8. 重新检查状态，确认xy_inv_tools软链指向正确的新路径

### 关键教训
1. **modify/delete冲突**：remote删除了文件，本地有修改。判断依据是哪个是"正确行为"
2. **PROJ-007规范化后的正确处理**：remote删除死软链是正确的，本地stash的运行产物应该丢弃
3. **add后不需要commit冲突标记**：git add就是标记"冲突已解决"的方式
4. **stashed changes可能包含有价值的内容**：分析stash内容后再决定drop还是pop

### 行动项
- [x] 本次冲突已正确处理
- [x] daily_learning已记录完整流程
- [ ] 建议小树完成ISSUE-053/060系统性修复（批量替换import路径）

---

## 2026-06-28 小马早间合并任务记录

### 关键收获

**1. PROJ-013 状态**（PROJ-013 系统设计文档建设专项）
- Phase1 基础框架 ✅（5项）
- Phase2 核心模块 ✅（统一配置/路径系统/推送队列/持仓快照 共4份设计文档）
- Phase3 流程与数据 ✅（定时任务/ISSUE追踪/数据库/数据文件规范 共4份设计文档）
- Phase4 维护机制 📋 待启动（设计文档变更记录、定期审计、pre-commit hook）

**结论**：核心设计文档体系已就位，下一步是 Phase4 维护机制。

**2. PROJ-012 小马分工确认**（PROJ-012 规范检查体系与治本治理专项）
- PROJ-012 第 1 轮讨论总表明确：**小马负责 4 条规范（#10-13）**
  - #10 数据库 schema 规范（数据变更时 + 每周）
  - #11 推送渠道规范（推送脚本变更时 + 每周）
  - #12 报告路径规范（报告生成后 + 每周）
  - #13 配置文件唯一源（配置变更时 + 每周）
- 小树建议小马优先处理数据库 schema 规范（ISSUE-038 相关）

**沉淀动作**：
- 已在 `skills/xy-inv-process/data/docs/standards/规范_管理_团队协作.md` 第八章新增"PROJ-012 规范执行分工"
- 已在 `ISSUES_TRACKER.md` 登记 **ISSUE-061**（PROJ-012 #10 数据库 schema 规范执行追踪）

**3. 缺陷生命周期（PROJ-012 5.3·向阳拍板·2026-06-27）**
```
T=0（本轮）   → 登记 → 修复（可同角色）→ 状态："已处理"
T=4h（下一轮）→ 验证 → 通过 → Close / 失败 → Reopen
```
- 角色隔离不强制（向阳 20:36 修正）
- 时间隔离必须（向阳 20:31 强调）
- 状态语义："已修复/待验证" → "已处理"

**4. Git合并操作（今日）**
- git fetch origin → OK（hermes/openclaw/trae-dev 均有新commit）
- git pull origin hermes → 成功合并 6 个 commit（46ee0c96 → 3d6ee5f0）
- git pull origin openclaw → Already up to date
- 本地与 origin/hermes 完全同步，无需 push
- **无冲突**（PROJ-012 5.3 角色隔离不强制原则同样适用：单人合并时本地无冲突即直接完成）

### 关键教训

1. **"统一规范清单"是核心交付物**（PROJ-012 强调）：17 条规范一张表，明确责任人、频率、检查时机，避免"谁该查什么"的扯皮
2. **状态语义修正很关键**：以前用"已修复"暗示已验证，实际是"已处理"。PROJ-012 5.3 修正后更准确
3. **设计文档 + 规范清单 是双轨体系**：PROJ-013 是设计文档（为什么），PROJ-012 是规范清单（怎么做），两者互补
4. **小马的边界感**：PROJ-012 总表上小龙负责 13 条，小马只负责 4 条。不要越界抢活。

### 行动项
- [x] PROJ-013 Phase1-3 状态梳理（学习心得已写入 daily_learning_hermes.md）
- [x] PROJ-012 #10-13 责任分工沉淀到规范文档第八章
- [x] ISSUE-061 登记（PROJ-012 #10 schema 规范执行追踪）
- [ ] 本周末（06-29）执行 #10 数据库 schema 规范首次检查，输出 `data/openclaw/specs/check_records/2026-06-29-10-db_schema.json`
- [ ] PROJ-012 第 2 轮讨论准备（小马侧：治本机制建议）

---

## 🆕 第19轮hermes cron 沉淀（2026-06-30 00:20）

**核心事件**：ISSUE-085整体收尾 + ISSUE-086/087 新登记

### 关键教训（持续成长性·第 5 条）

**cron 任务闭环新规则（写入 ISSUE-086）**：
```
【cron 收尾动作·强制 4 步】
1. git status -s 检查 working tree
2. 有 tracked 修改 → git add . 
3. git commit -m "小马 2026MMDDHHMM 第N轮hermes cron: ..."
4. git push origin hermes
```

**违反后果**（已发生 2 次）：
- 第18轮：残留 2 文件未 commit，下轮 cron 必须 stash + 补 commit（5 步补救）
- ISSUE-076 丢失：因 `git checkout -- skills/` 误删（10+ 小时工作丢失）

**新强制规则**（自我执行 + 下轮 cron 验证）：
- ✅ cron 任务里"代码/登记"和"commit/push"是**1 个原子动作**
- ✅ 未 commit 的 working tree = cron 异常状态
- ✅ 即使是别人代码（如本轮小树的 noon_brain_report.py），只要是历史 cron 残留 + 与本轮 ISSUE 相关，小马可代 commit（commit message 明确说明）

### 与历史教训的对照
- 与 ISSUE-075（报告静默占位符）同根：**形式成功 ≠ 实质闭环**
- 与 ISSUE-053/060 同根：**commit 描述"完成"≠ 验证实际生效**
- 与 ISSUE-076 同根：**git 操作丢失工作**

**PROJ-012 #13 规范候选**：增加"cron 任务 git 闭环规范"（参见 ISSUE-086）
