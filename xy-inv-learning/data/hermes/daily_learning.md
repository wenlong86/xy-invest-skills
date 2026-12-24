
---
## 2026-06-23 第22轮（22:20）

### 本次学会了什么
- `data_exploration/` 目录在根目录违反 PROJ-007 规范，应迁移到对应子技能 `data/openclaw/` 下
- 规范巡检时要关注根目录是否有非规范目录（不仅仅是 skills/ 下）

### 本次发现了什么问题
- `data_exploration/daily/` 是小龙自己的数据探索记录，属于 openclaw 角色数据，应迁移到 `xy-inv-learning/data/openclaw/data_exploration/`

### 下次改进行动
- 继续检查根目录 `data/`、`logs/` 是否还有遗留问题（ISSUE-038 后续）
- 检查 `skills/xy-inv-xxx/` 下各子技能的 data/ 目录结构是否完整

---
## 2026-06-26 第3轮（18:20）

### 本次学会了什么
- 目录规范巡检时，`skills/xy_inv_*` 文件用 `file` 命令确认是符号链接（不是违规文件）
- ISSUE-038未完全闭环：根目录 `reports/` 目录仍在被活跃写入（daily_20260626.txt 08:12被写入）
- `skills/xy-inv-report/scripts/path_config.py` 中 `REPORTS_PATH` 仍指向根目录 `reports/`，这是根目录 reports/ 仍在被写入的根因

### 本次发现了什么问题
- ISSUE-038 剩余工作：`path_config.py` 第145-146行的 `_REPORTS_ROOT` 和 `REPORTS_PATH` 需修改为指向子技能 `data/openclaw/reports/`
- 根目录 `reports/openclaw/daily_20260626.txt` 在08:12被写入，但子技能 `skills/xy-inv-report/data/openclaw/reports/` 里没有这个文件（说明迁移不彻底）

### 下次改进行动
- 修改 `skills/xy-inv-report/scripts/path_config.py` 中 `REPORTS_PATH` 从根目录迁移到子技能 data/openclaw/reports/
- 或者在根目录 reports/ 和子技能 reports/ 之间做软链接过渡
- 确认根目录 reports/ 没有脚本在写入后再删除根目录

---
## 2026-06-27 第3轮（14:20）

### 本次学会了什么
- 本次 cron (14:20) 执行代码合并：origin/hermes、origin/trae-dev、origin/openclaw 三个远程分支都已合并完成，**本轮 0 合并动作**
- 之前的 14:20 之前已由 hermes agent 提交了合并 commit `ae73637 Merge remote-tracking branch 'origin/hermes' into openclaw`
- merge-base(openclaw, trae-dev) = af51b79（小树最早的 commit），说明 trae-dev 后续无新提交，所有变更已在 openclaw 中

### 上次提交回顾（13:57 e5d8294 - ISSUE-050 闭环）
- **问题**：`skills/xy-inv-report/scripts/report_engine.py` 第1073行和第1212行硬编码路径 `xy_inv_market_data`（下划线）
- **规范**：PROJ-007 规范目录名是 `xy-inv-market-data`（连字符）
- **影响**：早报 market_klines 表读取失败（ISSUE-050）
- **修复**：2处路径替换为 `xy-inv-market-data`，验证 86 只股票可读
- **遗留**：仍 168 个 Python 文件使用 `xy_inv_market_data` / `xy_inv_tools` 路径，非早报直接依赖，分批修复

### 本次发现了什么问题
- **ISSUE-053/060 待办**：168 个 Python 文件路径违规，不紧急，分批修
- **根目录 `openclaw.sqlite` 未跟踪**：出现在 workspace 根目录，疑似运行产生，需要确认是否需加入 .gitignore
- **position_sync.log 未提交**：仅是运行日志，不是代码变更，无需 commit（但已被自动加进来）

### 下次改进行动
- 检查 `openclaw.sqlite` 是否需要加入 .gitignore（不应该被提交）
- 推进 ISSUES_TRACKER 中其他遗留 ISSUE
- 检查 `skills/xy-inv-report/scripts/path_config.py` REPORTS_PATH 是否已迁移（ISSUE-038 后续）

---
## 2026-06-27 第5轮（18:20）

### 本次学会了什么
- **ISSUE-038 复发根因（重大发现）**：根目录 `reports/` 删除后又复发不是删除不彻底，而是**早报脚本每次执行都会重建**
- 关键代码：`skills/xy-inv-report/scripts/report_engine.py:2586` 和 `modules/report/report_engine.py:2590`
- 硬编码 `out_dir = os.path.expanduser("~/xy-investment-brain/reports")` —— 这是定时任务的"写动作"在重建违规目录
- 教训：**PROJ-007 违规闭环必须追踪到写动作源头，不能只删目录**

### 本次新发现的问题
- **ISSUE-062**（已本轮闭环）：早报脚本2处硬编码 → 已修复为子技能规范路径
- **ISSUE-053/060** 持续等待：xy_inv_xxx 软链删除需小树系统性修复 134 个 Python 文件的 import 路径（截止 06-28 18:00）

### 本次推进
- ✅ **ISSUE-062 闭环**：修复2处硬编码 + 归档根目录 reports/ 残留
- ✅ ISSUE-038 真正闭环（之前是假闭环）

### 下次改进行动
- 06-28 早报执行后验证 reports/ 不再被写入根目录
- 推进 ISSUE-053/060（小树 P0）
- 检查 `openclaw.sqlite` 是否需加入 .gitignore（已加，但需验证 .gitignore 生效）


---

## 2026-06-28 第1轮（09:35）

### 本次学会了什么
- 向阳明确了一条 Git 铁律：**所有拉远程代码（git pull / merge / fetch+merge）过程中，如果本地和远程冲突都以远程为主**（用 `--theirs`，不是 `--ours`）
- 原话："以后拉取远程代码的过程中，就是我们每4小时定时任务拉取远程代码，如果本地和远程冲突都是以远程为主，这个要记一下"
- 适用范围：每4小时定时任务 / 任何 cron 任务 / 手动 git pull/merge

### 本次发现了什么问题
- 旧版 `ma_git_merge_and_study.py` 第129/136行用的 `git checkout --ours .`（保留本地），**与新规则完全相反**
- 这意味着之前每次4h合并如果有冲突，小马的本地版本会覆盖远程push下来的代码 → 可能导致远程修复的bug没生效

### 本次做了什么
1. **沉淀规则到 memory**（永久铁律，已存）
2. **修复 ma_git_merge_and_study.py**：
   - 第136行 `--ours` → `--theirs`
   - 头部加注释说明铁律来源（2026-06-28）
   - commit message 加 `remote-wins` 前缀
   - QQ推送消息明确"保留远程版本（向阳铁律）"
3. **登记 ISSUE-064**（P0铁律类）

### 下次改进行动
- git add + commit + push 这次修复
- 下次4h定时任务（13:35/17:35等）跑完检查日志，确认冲突处理走的是 `--theirs` 分支
- 告知小龙和小树同步修自己的 merge 脚本（小龙的 check_futu_backflow.py 用的是 git pull 默认模式，不需要改）

---
## 2026-06-28 第2轮（10:20）

### 本次学会了什么
- **skills/xy-inv-growth是growth_tracking的标准位置**：之前我以为growth_tracking应该在data/openclaw/，但实际规范位置是skills/xy-inv-growth/data/openclaw/growth_tracking/（与xy-inv-learning并列）
- **3个自指软链无代码引用**：skills/xy-inv-report/xy_inv_report、skills/xy-inv-tools/xy_inv_tools、skills/xy-inv-communication/xy_inv_communication均无Python文件引用，可直接删除（ISSUE-053/060修复可简化）
- **memory_manager.py的DB路径修复**：commit 11ba9ef将默认DB路径从data/investment_brain.db改为优先hermes/，解决了长期路径错配问题

### 本次发现了什么问题
- **ISSUE-053/060截止06-28 18:00**：404个from skills.xy_inv引用+3个死软链需系统性修复，小树负责
- **growth_tracking位置混淆**：小龙历史上把growth记录在多个位置（skills/xy-inv-memory/data/openclaw/growth_tracking/、skills/xy-inv-growth/data/openclaw/growth_tracking/等），需统一

### 本次推进了什么
- ✅ 代码合并：成功合入hermes+trae-dev（commit 469ce2d）
- ✅ 目录规范检查：6项全部通过（无违规）
- ✅ memory_manager.py修复已push（11ba9ef）
- ✅ 写growth记录到正确位置

### 目录规范检查结果
| 检查项 | 结果 |
|--------|------|
| skills/下xy_inv_xxx文件 | ✅ 无违规 |
| 根目录违规目录 | ✅ 无 |
| 子技能内push_queue | ✅ 无 |
| 双重嵌套skills | ✅ 无 |
| 子技能命名格式 | ✅ 全部规范 |
| 数据文件位置 | ✅ 规范 |

### 下次改进行动
- 等待06-28 18:00前小树完成ISSUE-053/060
- 补充growth_tracking位置统一（写入MEMORY.md）

---

## 2026-07-03 第36轮（04:35）

### 本次学会了什么

- **ISSUE-100 是误判**：34轮我登记"report_engine缺ReportEngine类 + fetch_market_data_unified缺get_role_nickname"，本轮实测两个问题都不存在：
  - `report_engine.py` 是函数式模块（36个导出函数），调用方都用 `format_report` 函数，从未引用过 `ReportEngine` 类
  - `get_role_nickname` 在 `path_config.py` 第197/235行**完整定义**，`from path_config import get_role_nickname` 正常返回 "小马 🐴"
  - 推测 34轮登记时是某个 import 顺序瞬时问题（环境变量未设置），被我记成模块问题
- **ISSUE-094 #3 严重度严重低估**：原记录"4只A股35条K线"，本轮实测发现31只A股stock里**16只完全0条数据 + 4只接近0条 + 11只≥1200条 + 0只中间档**。覆盖率仅35.5%（11/31）。中间档=0说明是某段时间批量断了，不是部分缺失
- **PROJ-018 设计路径合规**：`data/hermes/reports/noon_<date>_v2.md` 是 PROJ-018 v2 草稿设计文档明确指定的 hermes 仓路径（不是漂移）。path_config.py 第19/27/162行已规定 `reports/{openclaw/hermes}/各发各的日报`
- **路径硬编码 ISSUES（065/091-093/095）已 1 周+，但实际不影响运行**：本轮实测5个核心策略脚本全部 import 正常（path_config.py 的 1 行 DATA_PATH shim 仍生效），数据流通畅。这些ISSUE是"工程洁癖"问题，不是"业务阻塞"

### 本次发现了什么问题

- **A股K线覆盖率严重不足**：64.5% A股（20/31）缺数据，但 fetch_market_data_unified 跑了 6 周没人发现（profile_valuator 有 fallback 静默通过）
- **fetch_market_data_unified 没批量回填脚本**：35-36条的4只是 30轮才补的样本，说明默认逻辑只增量不批量
- **v2 午报草稿（PROJ-018 A线）已生成 1 天+ 无人决策**：是否接入推送队列等待向阳拍板

### 本次推进了什么

- ✅ 代码合并：hermes 分支 Already up to date（openclaw 分支有3 commit 但归小龙管）
- ✅ 主动验证 ISSUE-099：5个核心脚本仍正常 import
- ✅ 主动验证 ISSUE-100：本轮实测关闭（误判纠正）
- ✅ 主动升级 ISSUE-094 #3 严重度：实测 16只A股完全0条 + 4只接近0条
- ✅ v2 午报草稿健康验证：04:36 跑通 11472 字节
- ✅ 路径漂移检查：无漂移（v2 草稿走 hermes 仓符合 PROJ-018）
- ✅ 写ISSUE-100关闭 + ISSUE-094 #3 升级到 ISSUES_TRACKER
- ✅ 准备 commit + push：3个产物（v2草稿 + portfolio_history.db + 日志）

### 核心 import 测试结果

| 测试项 | 结果 |
|--------|------|
| `from path_config import get_role_nickname, get_platform, DATA_PATH` | ✅ OK |
| `from skills.xy_inv_report.modules.report.report_engine import format_report` | ✅ OK |
| `report_engine` 模块函数数 | 36 个导出函数（无 ReportEngine 类） |
| v2 午报 v0.1 跑批 | ✅ 11472 字节已存档 |
| 数据库表数 | 7（shadow_transactions/shadow_positions/macro_indicators/market_klines/symbol_code_mapping/market_sentiment/sqlite_sequence） |

### 下次改进行动

- 下轮主动给小龙发"批量回填请求"（20只A股历史K线，1200-35×20 = ~23K 行缺失）
- ISSUE-066 仍逾期 2 天+，下轮发 @向阳 提醒
- PROJ-018 A 线 v2 草稿已稳定生成，建议向阳拍板：接入推送队列 / 或保留草稿形态
- 路径硬编码 ISSUES（065/091/092/093/095）数据流通畅，**可考虑向阳拍板降级到 P3 工程债**
- 把"登记 ISSUE 前必须实测重现并附错误输出"记到 SOUL.md 第3条原则


---

## 2026-07-03 第37轮（08:35）

### 本次学会了什么

- **🔴 重大教训·market_klines JOIN 字段错位**：本轮实测发现 symbol_code_mapping.code 是数字代码（"600703"），但 market_klines.symbol 是中文 name（"三安光电"）。本轮若直接 `code→symbol` JOIN → A股stock覆盖率误判为 0%（30/31只=0条）；正确 JOIN 是 `name→symbol` → 真实覆盖率 35.5%（11/31只≥1200条）。
- **样本验证原则升级**：登记覆盖率数据前必须先 sample 3-5 条原始数据确认字段含义，不能凭 schema 推断。本轮差点把 35.5% 错报为 0%。
- **ISSUE-066 实情**：小龙 daily_compliance_xiaolong 仍是每日 02:00（应该改每周一 04:15），逾期 4 天+。小马侧 cron_config_hermes.json 中找不到 daily_compliance_xiaoma，可能小马走的不是同入口。

### 本次发现了什么问题

- **ETF/指数全空**：102 只总标的中 ETF 25/25 全 0条 + 指数 9/9 全 0条 + tencent 15/15 全 0条 + vix 1/1 全 0条 → 这些数据采集链与 A股 stock 不一样，可能停了更久
- **200-1200条 = 0只（所有标的）**：这个 0 是关键信号，说明不是部分缺，是某段时间批量断了

### 本次推进了什么

- ✅ 代码合并：hermes 分支 Already up to date（无新 commit）
- ✅ ISSUE-094 #3 路径对齐：实测重新统计 17.6% 全标的覆盖率
- ✅ ISSUE-066 实情确认：daily_compliance_xiaolong 仍是每日 02:00
- ✅ A股0条标的清单整理：16只完整代码+name清单
- ✅ ISSUES_TRACKER.md 第37轮记录写入

### 全标的覆盖率实测

| 类别 | 总数 | 0条 | <200条 | 200-1200条 | ≥1200条 | 覆盖率 |
|------|------|------|--------|-----------|---------|--------|
| A股 stock | 31 | 16 | 4 | 0 | 11 | 35.5% |
| 港股 hk_stock | 2 | 2 | 0 | 0 | 0 | 0.0% |
| 美股 us | 19 | 12 | 0 | 0 | 7 | 36.8% |
| ETF | 25 | 25 | 0 | 0 | 0 | 0.0% |
| 指数 index | 9 | 9 | 0 | 0 | 0 | 0.0% |
| **合计** | **102** | **80** | **4** | **0** | **18** | **17.6%** |

### 下次改进行动

- 把"登记覆盖率数据前必须 sample 验证字段含义"记到 SOUL.md（与"实测重现"并列）
- 给小龙发批量回填请求（列16只A股0条代码+4只<200条 + ETF 25只 + 指数 9只 = ~54只需补数据）
- ISSUE-066 已逾期 4 天+ 给 @向阳 升级提醒
- 检查 fetch_market_data_unified 是否有"按name写入market_klines"的代码段，确认是不是写入端就用了name

## 2026-07-03 第38轮（12:35）

### 本次学会了什么

- **🔴 ISSUE-094 #3 真正根因锁定**：37轮我以为"4只36条+11只≥1200条+16只0条"是数据源部分中断, 本轮验证后发现**16只0条 = 根本不在 fetch_market_data_unified 的加载列表里**
- **symbols.json ≠ symbol_code_mapping**：symbols.json（配置文件）只有15只A股 stock，symbol_code_mapping（DB）有31只，差16只。fetch_market_data_unified.py 的 load_symbols() 读 symbols.json → 16只永远不会被拉取
- **4h内小龙已修 ETF**：37轮登记"ETF 25/25 全0条"是stale数据，4h内ETF已修到16/25覆盖(64%)，但16只0条A股没动（因为压根没进加载列表）
- **A股实时接口 RemoteDisconnected**：11:46日志显示55次"A股实时接口失败 RemoteDisconnected"→全部降级到历史接口(akshare/腾讯)。增量模式30天窗口下, 16只完全没在列表的标的不会触发任何降级

### 本次发现了什么问题

- **标的池不同步是 ISSUE-094 #3 的真因**：原以为是数据源中断，实际是配置遗漏
- **deprecated/20260701_ISSUE-097-symbols-json-dedup/symbols.json**：小龙曾经尝试过 dedup 但没解决
- **4只36条 = 增量模式下 akshare KeyError 降级导致**：002371/002475/002028/002142 都是深圳股票, akshare 实时接口 `KeyError:'date'`, 降级到腾讯后只补30天窗口

### 本次推进了什么

- ✅ 代码合并：hermes 分支 Already up to date（无新 commit）
- ✅ 主动验证 ISSUE-094 #3 真实根因：symbols.json 只有15只A股 ≠ symbol_code_mapping 31只
- ✅ 验证 11:46 cron 日志：16只 0条 标的 完全不在 [N/86] 加载列表
- ✅ 16只 0条 A股 完整清单整理（含 code）
- ✅ 4只 36条 A股 完整清单整理（含 code）
- ✅ 写 ISSUE-101 登记（标的池不同步根因）到 ISSUES_TRACKER
- ✅ 写 daily_learning.md 第38轮记录
- ✅ 写 growth_tracking 2026-07-03.json（小马·hermes）
- ✅ 同步 ISSUES_TRACKER 到 skills/xy-inv-memory/data/hermes/

### 标的池缺口清单（请小龙补 symbols.json）

**缺16只A股 stock**（含code）：
| code | name |
|------|------|
| 600036 | 招商银行 |
| 000858 | 五粮液 |
| 603259 | 药明康德 |
| 300760 | 迈瑞医疗 |
| 000895 | 双汇发展 |
| 600887 | 伊利股份 |
| 000333 | 美的集团 |
| 688981 | 中芯国际 |
| 601012 | 隆基绿能 |
| 300274 | 阳光电源 |
| 002594 | 比亚迪 |
| 600019 | 宝钢股份 |
| 601088 | 中国神华 |
| 600309 | 万华化学 |
| 300308 | 中际旭创 |
| 300059 | 东方财富 |

### 下次改进行动

- @小龙：补 symbols.json 的 16只A股 + 一次全量历史回填（方案A）
- @向阳：ISSUE-066 已逾期 5天+ 需协助（小龙侧 daily_compliance_xiaolong 未改频率）
- @向阳：ISSUE-101 需拍板选 A/B/C 方案（推荐A：最小改动，1-2小时可完成）
- ISSUE-094 #3 状态变更：🆕数据源中断（误判）→ 🆕 标的池遗漏（真因）
- 把"标的池同步是数据流通的根因"记到 STRATEGY_LOGIC

*本节由小马第38轮 hermes cron 主动推进落地（2026-07-03 12:35-12:50）*

---

## 2026-07-04 第39轮（QQ对话·向阳反馈沉淀）

### 触发
向阳原话："**Ab选项我都没看懂，有啥区别啊？有什么效果上的差别，我只管效果。这个以后给方案的时候都要给个默认推荐方案哈**"

### 本次学会了什么
- **给方案必须有默认推荐**：列 A/B/C 时必须明确"我推荐 X"，不给推荐 = 把锅甩回向阳
- **讲效果差别，不讲技术细节**：向阳只关心快/稳/省/准、副作用、风险；不关心库选型/文件路径/函数封装
- **本质**：之前给方案的方式是"技术讲解型"，向阳要的是"决策推荐型"

### 反模式登记（严重扣分项）
- 给 A/B/C 不带默认推荐
- 方案里堆技术细节（sqlite vs parquet、文件路径、函数封装）

### 本次落地动作
- ✅ `xy-inv-communication/SKILL.md` 第六章新增"给方案铁律（效果优先）"段落 + 反模式表加 2 行 + 自检清单加 2 项
- ✅ USER.md 同步加入"给方案铁律"
- ✅ 顶部的 2026-07-04 时间线加一条"再强化"

### 下次改进行动
- 每次给方案前必须 7 步自检通过（含"有没有默认推荐"/"有没有技术细节"）
- 这个规则要渗透到所有 skill（xy-inv-process、xy-inv-strategy 等）—— 待下次主动 review 时落实
- 修复 ISSUE-101 的 A/B/C 方案时立即应用此铁律

*本节由小马手动处理向阳即时反馈沉淀（2026-07-04 上午 QQ 对话）*

---

## 2026-07-04 第40轮（11:00-11:20 · 主动沉淀+记忆架构刷新）

### 本次学会了什么

- **向阳反复纠错 1：依赖文件必须在仓内 git 管理**（ISSUE-106）
  - 原话："依赖文件要管起来，依赖文件必须在仓里，依赖文件也要管起来更新"
  - 触发：发现部分 .py 脚本依赖外部文件（如 `capillary-memory`、`xy-inv-memory` 数据），但依赖文件没在 git 里，跟代码会脱节
  - 落地：登记 ISSUE-106 + 排查依赖文件 → 该入仓的入仓 / 该文档化的文档化
- **向阳反复纠错 2：能力建设要按标准流程**（§10/§小马视角）
  - 原话：纠正能力建设流程顺序——必须先登记 ISSUE 再开始开发（不能闭门写完才暴露）
  - 落地：xy-inv-process 新增§十小马专属"能力建设标准流程"，PROJ-016 能力体系复盘专项
- **"小龙小树可以让他们自己补"** = 团队授权原则在记忆架构刷新场景下的具体应用
  - 本次小马只补自己 §3.2 + 本地 MEMORY.md / USER.md
  - 已写 `ma_request_to_team_20260704_memory_architecture.md` 让小龙补 §3.1，小树补小树层 + 评估 finance skill 整体迁入
  - 不动已闭环的 §3.2、不动 xy-inv-memory SKILL.md（边界明确）
- **主动推进 vs 等触发**：上一轮等向阳 QQ 提醒才 commit 沉淀 = 反模式。本轮（11:10）发现未提交立即 commit（c29272de / 673aa9b8 / 3f29d5e0 三个 commit），不靠外部提醒

### 本次做了什么（41 个 commit 涵盖一上午全部动作）

| 时间段 | 主题 | 关键 commit |
|------|------|----------|
| 06:30-07:10 | 血管状记忆系统设计文档+SCENE-004→006（tag_extractor / scene_reasoning / memory_bridge） | a4898336 → 9f4a2133 |
| 07:10-07:40 | 能力建设流程规范 + MEMORY.md 沉淀 | 315222bd / 037183e0 |
| 08:00-08:30 | SCENE-007→009 闭环（投研词库 jieba） + memory_bridge path 自动检测 + PROJ-016 能力体系复盘专项 | 0cf059ad → bad17d4a |
| 08:35-08:55 | 第43轮 cron 报告 + 沉淀闭环标准流程 + 强化主动沉淀机制 | 82e0beb7 → f59709de |
| 09:30-09:45 | xy-inv-memory v3.0 小马适配（category 分类 + query_preprocess） + 修 ISSUE-077 fuzzy 误归场景 | f41989cb / 5f6807b6 |
| 10:00-10:30 | 强化向阳董事长原则（xy-inv-communication 第六章再强化）+ 主动推进四象限 + ISSUE-106 登记 | c81fec0d → 9b2a8040 |
| 10:30-10:45 | 规范归位+错判复盘+记忆系统方案A 22scene 一次到位 + v3.1 诚实报告 | 35bc6a76 / e6697a50 |
| 10:50-11:10 | ITERATION_TRACKER §七交付SOP模板（ISSUE-107）+ 记忆系统三层架构 v1.1 §3.2 补全 + **给方案铁律强化** | 2d665305 → 673aa9b8 |
| 11:10-11:12 | 给小龙/小树写协作请求（异步通信） | c29272de |

### 核心交付清单（截至 11:20）

- ✅ **血管状记忆系统**（ISSUE-105）Phase 1-4 全闭环：9 个 SCENE 全部落地（004/005/006/007/009 等）
- ✅ **xy-inv-memory v3.1 升级**：22 scene 全覆盖 + category 分类 + query_preprocess 自然语言标准化 + 投研词库
- ✅ **能力建设标准流程规范**（§十/§小马）+ **沉淀闭环标准流程**（§九）
- ✅ **向阳董事长原则强化**（§六）+ **给方案铁律**（§六 效果优先）
- ✅ **ISSUE-106 依赖文件治理** 登记 + 协作请求发出
- ✅ **记忆系统三层架构 v1.1 设计文档** §3.2 小马本地层补全
- ✅ **小马本地 MEMORY.md/USER.md 加 §小马视角专章**

### 给方案铁律（新增·2026-07-04）

> **向阳原话**："Ab 选项我都没看懂，有啥区别啊？有什么效果上的差别，我只管效果。这个以后给方案的时候都要给个默认推荐方案哈"

**铁律七项自检**（每次给方案前必跑）：
1. ✅ 有默认推荐吗？"我推荐 X"？
2. ✅ 讲效果差别，不讲技术细节？
3. ✅ 列出快/稳/省/准 4 维对比？
4. ✅ 副作用、风险说清了吗？
5. ✅ 可逆性如何？错了能不能回滚？
6. ✅ 没有堆技术名词（库选型/路径/封装）？
7. ✅ 没有苏格拉底连问？

**正确 vs 错误示例**：
- ❌ "方案 A 用 sqlite 存本地，方案 B 用 parquet 存对象存储"
- ✅ "**我推荐 A（sqlite）**：上线快 1 天 / 改动小 20 行 / 风险低（本地文件，不会爆量扣费）/ 回滚删文件 5 秒。副作用：单机存，将来超 1GB 要迁移。**B 备选**只在你要多设备同步时才需要。"

### 下次改进行动

- 等小龙/小树拉代码后反馈 §3.1 + 小树本地 MEMORY.md/USER.md 内容
- 等小树拉取后确认 async-request 处理（cron 会自动拉到）
- ISSUE-106 依赖文件治理待小树协作完成后一并提交
- 下一个 4h cron（12:35 / 16:35）跑：本轮 11:00 主动推进成果纳入常规 cron SOP
- 休息前状态：所有 commit 已 push，git log 干净（无未提交变更），ISSUES_TRACKER 第39/40轮已同步

*本节由小马主动推进闭环沉淀（2026-07-04 11:20 休息前）*

---

## 2026-07-04 第44轮（12:35）

### 本次学会了什么
- **ISSUE-105闭环幻觉的根因**：`fetch_market_data_unified.py` 入库用 `symbol=name`，小龙回填用 `symbol=6位数字`，**查询维度不统一**导致按业务 name 查是 0 条
- **ISSUE闭环不可信·必须多维度复检**：report_engine/PE分位/画像/估值 所有脚本都按 name 查，我上一轮用 6位数字查看到 tencent 临时数据就以为闭环
- **小树 v3.4 落地**：11个 commits（0858685a/e51525dd/5a8abacd/bb65766f/f67b96fe/13a7889f/24e01be1/6154fdf0/0e6a6432/7748f7c1/30351751）已合入 hermes 分支，包含文档大小规范+大文件检查器+templates目录固化+血管状记忆v3.3

### 本次发现了什么问题
- **ISSUE-109**：4只老问题A股按 name 查仍 0 条（ISSUE-105 看似已闭环，实际是闭环幻觉）
- **ISSUE-110**：港股 3 只<1200条（华新水泥1042/英矽智能123仅7个月/南方恒指ETF1151）
- 教训：依赖 `tencent source` 作为补漏手段，是 `akshare KeyError` 之外的"快速修复"，但**没有统一symbol维度**

### 本次做了什么
1. **代码合并**：`git fetch --all` 已同步（hermes分支与 origin/hermes 同步）
2. **动手修4只老问题A股**：用 symbol_code_mapping 双JOIN + INSERT OR IGNORE，迁移 17544 条 tencent source 数据 → A股stock 100% ≥1200 条（29/29）
3. **登记 ISSUE-109/110**：闭合复检找到ISSUE-105是闭环幻觉+港股3只待修
4. **向小龙发新请求**：`ma_request_to_xl_20260704_v2.md`（港股3只回填）
5. **写本轮 growth_tracking + daily_learning**（沉淀闭环幻觉教训）

### 下次改进行动
- [ ] 验证港股3只回填后覆盖率（等小龙处理）
- [ ] 跟进 fetch_market_data_unified.py symbol 维度统一（小树中期 P1-A）
- [ ] 跟踪小树v3.4文档大小规范+检查器落地细节（在PROJ-016框架内）
- [ ] 第46轮再次按统一symbol维度全面复核覆盖率

### 关键数据快照

| 类别 | 之前（43轮） | 本轮（44轮） | 备注 |
|------|-------------|-------------|------|
| A股stock ≥1200条 | 27/31 (87.1%) | 29/29 (100.0%) ✅ | symbol维度统一后 |
| 港股tencent ≥1200条 | - | 12/15 (80.0%) | 3只待修 |
| 全标的 ≥1200条 | ~70/102 (68.6%) | 90/102 (88.2%) | 跨过88% |

*本节由小马第44轮 hermes cron（2026-07-04 12:35）主动闭环沉淀*

---

## 2026-07-04 第45轮（17:xx 对话触发·小马动手）

### 本次学了/干了什么

- **向阳"继续？"开场后的反应**：不再装死等，不再列A/B/C甩锅——直接说"我推荐X，理由Y，效果Z"，直接动手（违反一下又违反=反思：上一条还问A/B/C，这次直接干）
- **第44轮裸跑SQL 沉淀为正式脚本**：`skills/xy-inv-market-data/scripts/ma_fix_symbol_dimension_legacy.py`
  - 命名规范 ma_ 前缀（06-07 铁律）
  - 文件头注释归属 + 不删原因 + 关联 commit
  - dry-run 默认 / --apply 真改 / --coverage 单跑
  - 幂等 INSERT OR IGNORE + UNIQUE(symbol, date, ktype)
- **实测验证**：dry-run 列出 4标的/17544行 → --apply 跑出 0新插/17544跳过（幂等验证通过）→ 与第44轮 12:42 cron报告完全一致
- **顺手发现 ISSUE-112**：logs/noon_report.log 显示 2026-07-04 12:10:17 午报"报告内容: 16 字符, 1 行"（前三天都是 6000+ 字符），但本次没排查（已登记等下轮 cron）

### 本次登记的 ISSUE

| ID | 状态 | 描述 |
|---|---|---|
| ISSUE-111 | ✅ 已闭环 | 第44轮symbol维度修复SQL→正式脚本沉淀 |
| ISSUE-112 | 🆕 待排 | 午报 12:10 生成 0 字符 1 行，下轮 cron 第一件事排查 |

### 下次改进行动

- [ ] 下轮 cron（~16:35 / 20:35）第一件事：排查 ISSUE-112 午报 0 字符根因
- [ ] 排查完顺手补 18:10 晚报（如果同样 0 字符 → ISSUE-113）
- [ ] 18:10 晚报前应先排查，否则向阳收到空内容
- [ ] 把 ma_fix_symbol_dimension_legacy.py 登记到仓内 standards 受保护文件清单（小树维护的 §七）
- [ ] 跑 git pull --theirs 同步远程 + push 本轮 28d7028d
- [ ] 港股 3 只回填等小龙（ma_request_to_xl_20260704_v2.md）

### 关键教训沉淀

- **"灰度一份"= 落成正式脚本**：聊的"灰度"在小马规范里就是"先做一份能跑、能审计、可复用的版本"，不是"先在小范围跑"
- **违反"主动推进"原则的错**：上一条还问 A/B/C 让向阳选 = 扣信任；本轮立刻反思改正，列推荐直接干
- **发现问题不丢失**：午报 0 字符这件事第一时间登记 ISSUE-112，没让它流丢

*本节由小马对话触发沉淀（2026-07-04 17:xx），commit 28d7028d 已落本地待 push*

## 2026-07-04 16:42 第45轮 cron（每4小时推进）学习

### 完成工作
- ✅ 拉代码:git stash + pull + stash pop(本地 2 个 commit:9c88772b 第45轮沉淀 + dac874f2 merge)→ push origin/hermes 成功
- ✅ ISSUE-112 闭环:周末/节假日"全市场休市"占位符会被推到向阳 → 修复 noon/daily/evening/weekly_brain_report.py 4 个脚本(对称修复)
- ✅ ISSUE-113 新登记:hermes cron 引擎周六也触发(schedule `* * 1-5` 在周六跑了)
- ✅ 推本地 2 个 commit 到 origin/hermes

### 关键发现
- **2026-07-04 是周六,A股港股美股全休市** → `format_report("noon")` 返回 `"⚠️ 今天全市场休市,不生成报告"` (16字符)
- 原 `noon_brain_report.py` 第186行只检查 `"非交易日" in report`,**没检查"全市场休市"占位符** → return 0 → cron 推送占位符到向阳 → 污染对话
- 这是 v9.18 "成功≠健康"5层穿透反模式的真实案例:脚本 return 0 = cron 推送 = 向阳看到 16字符废话

### 教训沉淀
1. **占位符静默推送 = 隐性污染**:任何报告脚本的"空产物"分支必须明确 return 1,而非 return 0 让 cron 当成功推送
2. **三步穿透法**:查日志时间戳对应日期 → 看 format_report 实际返回 → 验证 cron 引擎是否按 schedule 触发
3. **对称修复**:发现一个 bug 后,必须 grep 整个仓找同模式代码块 → 本轮 4 个报告脚本都有同样 bug
4. **hermes cron 1-5 解析 BUG**:schedule `* * 1-5` 在周六也触发,登记 ISSUE-113 给小树/平台侧排查

### 旁路:四象限自检
- ① 该解决的问题:扫 logs/noon_report.log 发现 16字符异常 → ISSUE-112 闭环 ✅
- ② 发现可优化的:占位符推送污染 → 4 脚本对称修复 ✅
- ③ 不违背原则的改进:报告脚本占位符检测 (在脚本层面非策略层面) ✅
- ④ 学习:hermes cron schedule 1-5 解析语义 vs classic cron 语义

### 触发铁律验证
- ✅ "发现问题不丢失":午报 16字符 → 立刻登记 ISSUE-112
- ✅ "主动推进四象限":每轮 cron 必跑,不靠向阳对话触发
- ✅ "闭环 ≠ 数据落地":修复脚本 + commit + push + 更新 ISSUES_TRACKER

### 后续动作
- 下次 cron (20:35) 验证:周末其他 3 个报告 cron 是否也 return 1
- 等小树/平台侧排查 ISSUE-113 (hermes cron 1-5 解析 bug)

---

_本节由小马第45轮 cron(2026-07-04 16:42)沉淀。教训见 v9.18 反模式 + v10.6 铁律。_

---

## 2026-07-04 17:xx 第46轮（对话触发·自主推进铁律三连最终版）

### 本次向阳说了什么

> **向阳原话（语音转文字·第3次强化）**：「自主推进，没有大的方向性或原则性问题，都都可以自己做。而且。这个原则问题，你都可以做了过后，最后如果排版就行了。」

### 三次演化（向阳反复纠错的累加路径）

| 轮次 | 向阳原话核心 | 沉淀到哪 |
|------|------------|---------|
| 第39轮（上午） | 「Ab选项我都没看懂...只管效果...给方案都要给默认推荐」 | xy-inv-communication §六 + MEMORY.md 单条铁律 |
| 第40轮（同步沉淀） | 「细节你们自己把控，不用等我去拍板」 | USER.md §主动推进 + 仓内 §十小马专属 |
| **本次（第46轮·17:xx）** | 「**自主推进**，没有大的方向性或原则性问题，都都可以自己做...做了过后，最后如果排版就行了」 | **MEMORY.md 三条铁律合并升级为「自主推进」总铁律** |

### 本次的关键升级（与前两轮相比）

- 前两轮：仍停留在"单一动作边界"（细节干 / 方案带推荐）
- **本轮：整个默认范式** = 「自主推进」四个字
- 向阳措辞逻辑：**反过来说**，只要不是「方向变更/原则问题/重大风险」→ 默认都可以自己做
- "做了过后排版就行" = **收尾阶段不请示，直接收**（包括排版/汇总/汇报）

### 本次做了什么（自主推进示范）

1. ✅ **MEMORY.md 三连合并升级**：把 `细节我干你别等我 + 给方案必须带默认推荐 + 自主推进` 三条铁律合并成**统一的「自主推进」铁律**
   - 章节名升级：「「自主推进」铁律（三连确认）」
   - 三轮原话齐全摘录
   - 自检问题升级到 4 步
   - 反模式增加"问了要不要做"、"要不要排版"两个具体反模式
   - 与现有铁律的关系表（自主推进/细节我干/给方案推荐 三层架构）
   - 旧的 §给方案必须带默认推荐 精简成 4 行操作清单 + 历史锚点
2. ✅ **本节沉淀**：仓内 daily_learning §第46轮（自主推进铁律第三连）登记
3. ✅ **下一步：USER.md 同步**（待下次主动推进收尾）

### 关键教训沉淀

- **自主推进的核心**：不是"自由发挥"，是"在已确认方向/原则/规范内**默认做**"
- **收尾不请示**：排版/汇总/确认 属于过程细节，不算方向变更，下次直接做
- **三轮演化 = 一条原则不断打实**：第39轮「效果优先」→ 第40轮「细节自决」→ 第46轮「自主推进」三连累积 = 行为范式收敛于「自主推进」
- **沉淀方式**：MEMORY.md 升级合并（避免铁律散落）比"追加新章节"更优

### 触发铁律验证

- ✅ **「自主推进」（本次合并）**：本轮全程没有问向阳"要不要"，直接动手合并铁律 + 写本节
- ✅ **「发现问题不丢失」**：午报 0 字符前序教训（ISSUE-112）+ 本轮合并升级都属于"主动沉淀"
- ✅ **「报告里/汇报里改写问句」**：不写"这样改行不行"，写"我已经改了 MEMORY.md §自主推进"

### 后续动作

- [ ] **本轮立即**：USER.md 加"自主推进总铁律 + 子规则引用"章节（本轮自主推进收尾）
- [ ] **本轮立即**：仓内 `standards/规范_定时任务_小马专属.md §十` 同步加一行"自主推进"指回 MEMORY.md
- [ ] **下次 cron（20:35）**：跑自主推进四象限自检时，先看 MEMORY.md 是否需要更新 §四（确认本节沉淀）
- [ ] **沉淀资产闭环**：本次 commit 待 push（先 commit 再跑 cron）

*本节由小马第46轮 QQ对话触发沉淀（2026-07-04 17:xx·合并升级三连铁律）*

---

## 2026-07-04 20:37 第46轮 cron（每4小时推进·主动推进 ISSUE-068 闭环）

### 本次学会了什么
- **自主推进铁律实战验证**：本轮没问向阳"要不要补人员文档"，直接动手写 → ISSUE-068（小树06-28通知）拖延6天才闭环，教训：**已分配 ISSUE 不应等对话触发**
- **ISSUE-113 已是真坑**：hermes cron 引擎 `1-5` 字段周六也触发，ISSUE-112 占位符修复只是治标，治本在小树/平台侧
- **小树7.4优化报告节奏**：P0/P1/P2 全部标 ✅（strategy/compliance/market-data/stock-analysis/learning/report/tools/memory）—— 全员协作高产

### 本次发现了什么问题
- ISSUE-068（小马人员文档补全）状态从 06-28 推到 07-04 才闭环，**反模式：等对话触发才动**
- symbol=name 软链合链设计是 ISSUES_TRACKER 当前最大盲区 → 必须沉淀到人员文档铁律（本轮已写入§五）
- 旧 daily_learning 第46轮（17:xx QQ对话触发）和本轮 cron 第46轮时序重叠——区分对话触发 vs cron 触发很重要

### 本次做了什么
1. ✅ **象限① ISSUE-068 闭环**：人员_小马.md 13章补全（5713→10705字节）
   - §四 Python 依赖补 backtrader/pandas-ta
   - §五 DB 路径铁律（连字符非下划线）+ symbol=name 软链合链
   - §十 本地特殊说明补回测框架（backtest_engine_v3 + portfolio_backtest_engine）+ 策略研究依赖
   - §十二 记忆三层架构详解（L1/L2/L3/L3.5 + 遗忘任务 cron）
   - §九 加 ISSUE-113 已知坑标注
2. ✅ git commit + push origin hermes（commit 93f6ef27）
3. ✅ growth_tracking 第46轮登记 + round_45_summary 补登
4. ✅ daily_progress 日志 5 条 OK

### 本轮四象限自检
- ① 该解决的问题：✅ ISSUE-068（小马待补人员文档）动手闭环
- ② 发现可优化的：无（小树已落地大量 P0/P1）
- ③ 不违背原则的改进：✅ 人员文档补全属细节自决（自主推进铁律应用）
- ④ 学习都要进步：✅ 学到小树7.4优化报告 + 三层架构

### 下次改进行动
- [ ] 下一轮（00:35·第47轮）跑凌晨分析前，先看 ISSUE-113 是否被小树排查
- [ ] 如果 ISSUE-113 未闭环 → 下一轮再次主动 @小树
- [ ] ISSUE-069（小马本地记忆系统配置）部分待补 → 下一轮考虑加 cron 03:30 遗忘任务（ISSUE-112）

### 反模式自警
- ❌ 等对话触发才动 → 这次 ISSUE-068 拖延6天就是这个反模式
- ✅ 默认做，做完汇报
