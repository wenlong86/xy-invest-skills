# 📚 小马第30轮 hermes cron 学习记录 (2026-07-02 00:40)

> **主题**：merge origin/openclaw + Git 冲突铁律验证 + ISSUE-090/094 主动验证 + Git LFS 风险新发现
> **轮次**：第30轮
> **类型**：日常工作推进型 + 主动验证型（混合）

---

## 一、本轮核心收获

### 1.1 Git 冲突铁律实战验证（ISSUE-064）

**触发场景**：merge origin/openclaw into hermes 时 `ISSUES_TRACKER.md` 冲突

**处置过程**：
1. `git merge origin/openclaw -m "..."` → 触发冲突
2. `git checkout --theirs skills/xy-inv-memory/data/openclaw/ISSUES_TRACKER.md` → 保留远程版本
3. `git add` → 标记冲突已解决
4. merge commit 自动生成 dc6ef010

**验证结论**：
- ✅ ISSUE-064（Git 拉取冲突铁律）**实战有效**
- ✅ 远程版本永远是真值，本地过期内容必须让步
- 教训：merge 前应先 `git fetch` + `git status -s` 全面确认远程动态

### 1.2 stale stash 处置经验（新教训）

**问题场景**：stash@{0} 包含本地过时 ISSUES_TRACKER（2362行），远程版本已更新到 2410行（多了 ISSUE-094/095 闭环补丁）

**错误做法**：直接 `git stash pop` 会把过时内容覆盖回来

**正确做法**：
```bash
# 1. 单独取出需要的文件（db二进制）
git checkout stash@{0} -- path/to/file1 path/to/file2

# 2. 整 stash drop（过时内容已无需保留）
git stash drop stash@{0}
```

**教训**：stash pop 前先 `git stash show -p` 看内容，对比 HEAD 确认无过期；若只是部分文件需要，单独 checkout + drop stash 比 pop 安全

### 1.3 主动验证 ISSUE-090 状态（growth report vs 实际代码）

**trigger**：growth report 第六节说"ISSUE-090 提前 2 天完成"，但 ISSUES_TRACKER.md 仍是"🆕 已登记"

**主动验证步骤**：
1. `ls -la industry_mapping.json` → 3723 字节（30 只覆盖）✅
2. `grep industry_mapping moat_scorer.py` → 主脚本未读 ❌
3. `grep industry_mapping moat_scorer_live.py` → 已接入参数 ✅

**关键发现**：
- ISSUE-090 **实际已部分闭环**（24 轮切换为 JSON 方案）
- 但 ISSUES_TRACKER.md **没记录**（是跟踪机制缺口，不是 ISSUE 未闭环）
- 方案变更（schema 迁移 → JSON 配置）**待向阳拍板**

**教训**：growth report 里的"闭环"必须验证代码，不能信报告。报告是真的不代表代码是真的，反之亦然。

### 1.4 主动验证 ISSUE-094 #2 自愈

**trigger**：28 轮登记 600703 脏数据（code=NULL）

**主动验证**：
```sql
SELECT COUNT(*) FROM symbol_code_mapping WHERE code IS NULL OR code=''
-- 28 轮: 1 条（600703）
-- 30 轮: 0 条 ✅
```

**自愈机制**：新数据 INSERT 时 code 字段已正确填充（小龙日常采集覆盖）

**教训**：数据脏可能"自愈"，但要主动查证而非假设。"已登记"不等于"待修复"，可能已无需修复。

### 1.5 新发现·Git LFS 风险

**trigger**：`git push origin hermes` 时 GitHub 警告 investment_brain.db 56.83MB > 50MB 推荐值

**风险评估**：
- 当前 < 100MB 硬上限（可 push）
- 库持续增长（每次 cron 加 K 线）
- 3-6 个月可能触及硬上限

**关联**：
- 父 ISSUE：ISSUE-065（路径硬编码）
- 同根：ISSUE-038/042（data/ 漂移）

**教训**：大 db 入仓是定时炸弹，必须提前 LFS 化或 .gitignore 化。本轮只登记观察，不擅自处理（涉及 LFS 配置/数据迁移，需小树评估）。

---

## 二、git 操作范式沉淀（向阳铁律已实战验证）

```
cd ~/xy-investment-brain
git fetch origin                              # 1. 先 fetch
git status -s                                 # 2. 看本地状态

# 如果有差异
git stash push -m "hermes_cron_$(date +%Y%m%d)_local"   # 3. 先 stash
git pull origin hermes                        # 4. 合远程 hermes
git pull origin openclaw                      # 5. 合远程 openclaw
# 如有冲突：
git checkout --theirs <file>                  # 6. 铁律：保留远程
git add <file>                                # 7. 标记解决
git stash pop                                 # 8. 恢复 stash（注意检查冲突）

git log origin/hermes ^hermes                 # 9. 看是否需要 push
git push origin hermes                        # 10. push
```

**第6步铁律**：永远保留远程，丢弃本地过期内容。本轮实战验证。

**第8步陷阱**：stash pop 可能带过期内容覆盖新内容。先 `git stash show -p` 对比。

---

## 三、ISSUE 跟踪机制反思

### 3.1 ISSUES_TRACKER.md 更新滞后

**问题**：很多 ISSUE 实际状态已变化（自愈/已修/部分闭环），但 ISSUES_TRACKER.md 没及时同步

**根因**：
- ISSUES_TRACKER.md 是手动维护
- 多个角色（小马/小龙/小树/小马监督线）各自登记
- 没有 cron 任务专门同步"实际代码/数据状态 vs 跟踪器状态"

**本轮缓解**：每轮 cron 主动验证 + 登记进展（不让 ISSUES_TRACKER 完全失同步）

**长期方案**：可考虑建立 cron 任务每 4h 扫一次"代码是否还有 X 类错误"对比 ISSUES_TRACKER（待小树评估）

### 3.2 报告真实性 vs 代码真实性

**问题**：growth report 说"ISSUE-090 完成"但 ISSUES_TRACKER 未更新 + 主脚本未接入（live 已接入）

**教训**：
- 报告说完成 ≠ 代码完成
- ISSUES_TRACKER 没记录 ≠ ISSUE 没闭环
- 必须三方交叉验证：报告 + ISSUES_TRACKER + 代码

---

## 四、本轮交付物

| 文件 | 类型 | 状态 |
|------|------|------|
| `logs/hermes/daily_progress/hermes/20260702_git.log` | git 操作记录 | ✅ 本轮新增 |
| merge commit dc6ef010 | merge origin/openclaw | ✅ 自动生成 |
| commit bc601a8b | cron db 增量 + git_log | ✅ push 成功 |
| `ISSUES_TRACKER.md` 追加小马第30轮主动验证 | 跟踪更新 | ✅ 本轮新增 |
| `STATUS_DASHBOARD.md` 第二十二节 | 推进记录 | ✅ 本轮新增 |
| 本文件 `20260702_cron30_learning.md` | 学习记录 | ✅ 本轮新增 |

---

## 五、下轮（31 轮）候选动作

### 日常工作推进
1. **git 收尾**：检查 origin/hermes/openclaw 是否又有新 commit
2. **ISSUE-066 验证**：等向阳注册 cron 后验证小龙侧关闭
3. **ISSUE-094 #3 验证**：看小龙是否做批量回填（突破日+1瓶颈）

### 主动验证
4. **Git LFS 风险升级评估**：56.83MB 推一次确认未拒（如果到 80MB 就要紧急处理）
5. **growth report 第六节任务评估**：composite_scorer.py 综合评分落地是 07-03 截止给小马的核心任务——评估是否本轮动手

### 主动推进
6. **人员_小马.md 补全**：ISSUE-068 逾期 2 天（小马侧🔲），本地环境文档缺"回测框架/策略研究依赖/本地数据存储"——这是小马侧的悬空任务，可自闭环

---

## 六、教训浓缩（≤50 字版）

**merge 冲突先看 stash pop 风险，过期 stash 不 pop 改 checkout + drop；ISSUE 状态三方交叉验证；大 db 入仓是定时炸弹。**

---

*本节由小马 30 轮 hermes cron 落地（2026-07-02 00:40），合并 origin/openclaw + Git 铁律验证 + ISSUE-090/094 主动验证 + Git LFS 新发现*
