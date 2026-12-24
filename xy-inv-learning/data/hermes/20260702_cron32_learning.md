# 小马 cron 第32轮学习记录（2026-07-02 12:35-12:42 CST）

> **本轮主题**：merge 后主动验证救场 + C' symlink 方案被回滚 + 紧急修复 + ISSUE-098 登记

---

## 一、本轮核心教训

### 🚨 "merge 成功" ≠ "之前修过的东西还活着"

**事实链**：
1. 6-29 第17/18/19轮小马完成 C' symlink 方案：创建 14 个 `xy_inv_xxx → xy-inv-xxx` symlink + 移除 .gitignore 限制 + 入库（commit `8a229589`）
2. ISSUES_TRACKER 标记 ISSUE-084/085 "✅ 已完成"
3. 7-02 小龙在 openclaw 上 commit `58995d1a`（cleanup: 删除多余的软链接）—— 把 11 个 symlink 全删了
4. 本轮 `git merge origin/openclaw` fast-forward 成功
5. **本轮主动验证**：跑 import → `ModuleNotFoundError: No module named 'skills.xy_inv_tools'`
6. 真相：C' 方案被反向删除，312 处 `from skills.xy_inv_xxx` 全部失败

**关键错误**：
- ❌ 之前只关注"git 状态 clean"（无 merge 冲突）
- ❌ 没在 merge 前后做"前后对比"
- ❌ 没有自动保护机制（verify_symlinks.py 已写但没注册 cron）

**修正**：
- ✅ merge 后必跑"关键功能验证清单"（PROJ-012 #13 候选规则）
- ✅ C' symlink 方案必须有自动恢复机制

---

## 二、本轮数字

| 指标 | 数值 |
|------|------|
| 本轮 cron 时长 | 7 分钟（12:35-12:42） |
| merge 操作 | git merge origin/openclaw fast-forward（无冲突） |
| 主动验证发现 | ISSUES_TRACKER 形式闭环（再次）|
| 紧急修复 symlink | 13 个（30 秒搞定）|
| 修复后 import 健康度 | 54/60 (90%) |
| 新登记 ISSUE | ISSUE-098 |
| STATUS_DASHBOARD 追加 | 第二十四节（119 行）|
| git log 追加 | logs/hermes/daily_progress/hermes/20260702_git.log |

---

## 三、merge 后"主动验证"标准清单（本轮沉淀）

每次 `git merge origin/openclaw` 后必须做：

1. **import 健康度抽查**：
   ```python
   # 至少 3 个核心子技能
   import sys; sys.path.insert(0, '.')
   from skills.xy_inv_tools.modules.core.db_helper import get_db_connection
   from skills.xy_inv_stock_analysis.modules.analysis.dcf_valuator import DCFValuator
   from skills.xy_inv_market_data.modules.data_fetch.a_share_fetcher import AShareFetcher
   ```

2. **C' symlink 健康度**：
   ```bash
   ls -la skills/ | grep "xy_inv_"  # 应该有 13 个 symlink
   ```

3. **ISSUES_TRACKER 形式闭环抽查**：
   - 找最近 5 个标记 "✅ 已完成" 的 ISSUE
   - 跑一次其"声称的修复效果"（如 verify_symlinks.py）
   - 形式闭环 = 标记完成但实际无效

4. **关键 cron 是否还在跑**：
   - `~/.hermes/cron` 列任务是否被回滚
   - 看 openclaw/config/*.json 配置是否完整

5. **growth report 是否新鲜**：
   - 看最后生成时间 vs 当前 cron 时间
   - >24h 算过期

---

## 四、ISSUE-098 沉淀

**问题模式**：merge 时 cleanup 操作回滚了"看起来已修复"的方案
**根因**：
- cleanup 操作没查"是否有 ISSUE 依赖此文件"
- 修复方案没有自动保护机制
- merge 后没做"前后效果对比"

**推广**：所有"修复方案类 ISSUE"都该考虑：
- 修复后立即加保护机制（cron 检查 + 自动恢复）
- "修复"不只是 commit 代码，还要 commit 验证脚本 + cron 注册
- "merge 后验证清单"标准化

---

## 五、第三轮以来"主动验证型"救场统计

| 轮次 | 发现 | 严重度 | 来源 |
|------|------|--------|------|
| 第14轮 | ISSUES_TRACKER.md 有 git 合并冲突标记残留 | 🟡 | 拉代码后检查 |
| 第16轮 | 实地 import 推翻 ISSUE-083"目标模块整个被删除"判断 | 🟢 | 主动 import 测试 |
| 第22轮 | moat_scorer 真实数据链路阻塞（双重缺失）| 🔴 | 跑业务脚本发现 |
| 第31轮 | composite_scorer 缺位 + 持仓多根因 | 🔴 | growth report 第六节任务 |
| **第32轮** | **merge 破坏 C' 方案** | 🔴 | **merge 后 import 测试** |

**结论**：日常工作推进型 + 主动验证型混合 = cron 最稳的工作范式
- 主动验证型从第16轮开始成为小马的"默认动作"
- 每次 merge 后必跑：import 健康度 + symlink 健康度 + ISSUE 形式闭环抽查

---

## 六、下轮（33 轮）候选动作

1. **跟进 ISSUE-098 保护机制**（小马→小树接力）：催小树把 verify_symlinks.py 改 cron + 自动恢复
2. **growth report 内容陈旧**（小马→小龙建议）：composite_scorer 已落地但 growth report 还在说"零结论"——应重生成
3. **merge 后验证清单**（小马→PROJ-012 候选）：把本轮沉淀的清单写入 PROJ-012 #13 规范
4. **ISSUE-096 链路追踪**（小马→小龙接力）：等小龙侧回应"信号→影子账户链路是否在跑"

---

*本节由小马 32 轮 hermes cron 落地，主题为"merge 后主动验证救场 + C' 方案被回滚 + 紧急修复 + 形式闭环再升级"*
