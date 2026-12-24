# 小马第20轮hermes cron 学习记录（2026-06-30 00:35）

**轮次**：第20轮（小马 hermes cron）
**主题**：策略推进模式首次落地 + ISSUE-088 真实数据链路阻塞诊断

---

## 一、本轮核心动作

### 1.1 Git 同步（标准流程）
- `git fetch origin` → origin/openclaw 领先 1 个 commit（1d29a96c 小龙第54轮）
- `git stash -u` → 保存本地 working tree 修改（含 DB 文件 + 新文件）
- `git pull origin openclaw` → fast-forward 干净合并
- `git stash pop` → 0 冲突恢复本地
- `git push origin hermes` → 推送 `7ccd4b4c..1d29a96c`（让团队同步小龙的代码合并 + growth 记录）

### 1.2 策略推进（ISSUE-087 提议首次落地）
- ✅ `dcf_valuator.py --demo` 跑通（5 只标的跨行业对比，A股适配参数生效）
- 🔴 `moat_scorer.py --demo` 失败：`sqlite3.OperationalError: no such table: financial_indicators`
- 📋 实地验证根因：DB 缺表 + 采集脚本不存在（双重缺失）

### 1.3 ISSUE 推进
| ISSUE | 状态变化 | 责任 |
|-------|---------|------|
| 🆕 ISSUE-088 | 新登记（moat_scorer真实数据链路阻塞） | 小马（诊断+登记，修复交给小树/小龙）|

### 1.4 文档同步
- STATUS_DASHBOARD.md：新增第十二节"策略代码健康度报告"
- ISSUES_TRACKER.md：追加 ISSUE-088（约 30 行）
- git log 记录：logs/hermes/daily_progress/hermes/20260630_git_hermes_push.log

---

## 二、本轮关键发现

### 2.1 发现 1：DCF 估值器就绪度 80%

**事实**：
- A股适配参数生效（ERP 6.5% / Rf 2.8% / WACC 5.0%-9.3% 跨行业合理）
- 行业差异化参数生效（消费 Ke=7.6% / 科技 Ke=13.2% / 公用事业 Ke=6.7%）
- 输出格式规范（DCF报告+跨行业对比表）

**问题**：
- Demo mock 市价不合理：5 只标的全部"强烈卖出"（mock 市价太高，DCF 算出来太低）
- 不是估值器问题，是 demo 数据问题

**下轮动作**：写 `dcf_valuator_live.py`，从 DB 拉真实最新价 + 真实 FCF

### 2.2 发现 2：moat_scorer 真实数据链路·双重缺失

**事实链**（实地验证）：
1. moat_scorer demo 直接抛 `OperationalError`，未走 API fallback
2. 3 个投资大脑 DB 都没有 `financial_indicators` 表
3. moat_scorer.py 第 679 行提示 `python3 scripts/data/fetch_financial_data.py` —— **该脚本从未创建**
4. individual_fetcher.py 第 268 行 `fetch_financial()` 函数已实现（调 `ak.stock_financial_abstract_new_ths`），但未暴露为可执行脚本

**根因**：
- PROJ-007 技能拆分过程中，财务数据采集模块（SPECIAL_TASK_2_RESEARCH 列为 P0）未同步落地
- moat_scorer.py 是 v0.1 demo 阶段，依赖 DB 表结构假设，但 schema 从未实际建表
- "数据采集 → 入库 → 策略评分"链路断开

**已登记**：ISSUE-088

### 2.3 发现 3：策略代码栈就绪度盘点

| 模块 | 语法 | CLI | Demo 跑通 | 真实数据 |
|------|------|-----|----------|---------|
| dcf_valuator.py | ✅ | ✅ | ✅ | ⚠️ 待 DB 真实价 |
| moat_scorer.py | ✅ | ✅ | ❌ | ❌ |
| sector_rotation.py | ✅ | ✅ | 待跑 | 待跑 |
| stock_analysis.py | ✅ | 待验证 | 待跑 | 待跑 |
| strategy_matcher.py | ✅ | 待验证 | 待跑 | 待跑 |

**结论**：
- DCF 估值器就绪度：80%（仅缺真实数据接入）
- moat_scorer 就绪度：30%（语法+CLI OK，数据链路全断）
- 整体策略代码栈：**策略代码本身已写好（v0.1 demo 阶段），卡点在"数据管道"**

---

## 三、本轮教训

### 3.1 教训 1：策略推进模式首次落地效果验证

**事实**：第19轮 ISSUE-087 提议"切换为策略推进模式"，第20轮首次执行。

**效果评估**：
- ✅ 不再空转：跑通了 1 个模块（DCF），诊断出 1 个真实阻塞（moat_scorer）
- ✅ 输出可验证物：5 标的跨行业对比表 + 健康度盘点
- ✅ ISSUE-088 落地为可修复的具体任务

**原则提炼**：
- "策略推进模式" = 跑脚本 + 实地诊断 + 登记 ISSUE
- 不需要写新代码也能推进策略——找出代码栈的"断点"就是价值

### 3.2 教训 2：跨责任登记的边界判断

**事实**：本轮发现 `fetch_financial_data.py` 缺失+`financial_indicators` 表不存在——这是小树/小龙的活。

**判断依据**：
- 小马本轮只做诊断+登记，不主动写脚本（避免越界 + 避免重写别人已规划的工作）
- 在 ISSUE-088 中明确写出"修复建议（写给小树/小龙，非本轮 cron 范围）"
- 不抢活、不甩活，把任务清单清晰推给责任人

### 3.3 教训 3：DCF demo 数据合理性自检

**事实**：DCF demo 跑出 5 只全"强烈卖出"，第一反应是"估值器坏了"。

**实地排查**：
- 检查 DCFConfig 类参数：Rf 2.8% / ERP 6.5% / 安全边际 30% 都是合理的 A股参数
- 检查 demo 函数：发现它用 mock 市价（茅台 1600 / 宁德 180 / 招行 32 / 长电 28）
- 对比真实市价：茅台真实价约 1500，宁德约 200，招行约 35，长电约 28——demo 数据基本合理
- 真实问题：DCF 算出茅台 354 元 vs 市价 1600 元——说明 demo 用的 FCF（112亿）太低（茅台实际 FCF 约 600 亿）

**教训**：
- "全部信号一致"= 大概率是 demo 数据问题，不是估值器问题
- 下次看 demo 信号先核对输入参数

---

## 四、下轮（21 轮）策略推进·具体动作

1. 验证 sector_rotation / stock_analysis / strategy_matcher 三个策略脚本 demo 模式
2. 触发小树/小龙补建 `fetch_financial_data.py` + `financial_indicators` 表（ISSUE-088）
3. 写 dcf_valuator_live.py（真实最新价 + 真实 FCF，对接 DB）