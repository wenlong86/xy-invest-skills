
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

## 2026-07-03 第39轮（16:35）

### 本次学会了什么

- **🟢 团队协作流程写得很清楚**：`skills/xy-inv-communication/data/shared/ma_request_to_xl_*.md` 是给小龙的异步请求通道；小龙的 every_4h cron 会自动拉取处理
- **🟢 第38轮的 ISSUE-101 真因进一步验证**：16只 A股 `name → code` 实测100%复现，与 symbols.json 列表diff一致
- **🟢 "团队自己干"原则对方案A来说完全够用**：方案A是配置变更+一次批量拉取，不需要向阳拍板（这才是细节）；方案B/C才需要方向确认
- **🟢 本轮 IS issue 链 reset**：22轮-37轮一直讨论"数据源中断"，38轮已纠正为"标的池遗漏"，本轮 16只清单100%匹配 → ISSUE-101根因锁定

### 本次发现了什么问题

- **ISSUE-101 仍未自愈**：从12:50登记到现在（4h+）小龙侧没动。需要主动 push 请求而不是只登记
- **ISSUE-066 仍堵在向阳侧**：小龙cron工具受限，无法自主变更 cron 频率
- **`xy-inv-communication/data/shared/` 历史上没有被小马用过**：之前 22轮 cron 都没给小龙的正式请求通道，全凭"下一次小龙自动看到ISSUE-101（登记在 openclaw ISSUES_TRACKER.md 里）"——效率太低

### 本次推进了什么

- ✅ 代码同步：`git pull` Already up to date（hermes 分支无新 commit）
- ✅ 实测验证 ISSUES_TRACKER.md 现状：
  - ISSUE-101 已登记（12:50 第38轮）
  - ISSUE-094 #3 状态：🆕 未闭环（16只A股+4只A股共20只要补）
  - ISSUE-066 状态：进行中（小龙侧逾期5天+）
  - 没有新增 ISSUE
- ✅ 实测验证数据状态（与 38轮一致）：
  - symbol_code_mapping：31只 A股 stock
  - market_klines：16只 0条 / 4只 36条 / 11只 ≥1200条
  - symbols.json：15只 A股 stock（与 DB 差 16只）
- ✅ 创建给小龙的请求文件 `ma_request_to_xl_20260703.md`：
  - 列出16只0条A股完整代码+name清单
  - 列出4只36条A股清单
  - 给出方案A（最小改动）的具体步骤
  - 写明验证方式（修复后跑1条 SQL 可对账）
- ✅ 按 SOUL.md "团队自己干"原则：方案A 不需要向阳拍板，是过程细节层级
- ✅ 本轮只等小龙侧处理（不擅自改 symbols.json / 不动 fetch_market_data_unified / 不动 path_config）

### 标的池缺口清单（已写入请求文件）

**16只A股 0条（待新增到 symbols.json）**：
| code | name |
|------|------|
| 002594 | 比亚迪 |
| 300059 | 东方财富 |
| 300274 | 阳光电源 |
| 300308 | 中际旭创 |
| 300760 | 迈瑞医疗 |
| 600019 | 宝钢股份 |
| 600036 | 招商银行 |
| 600309 | 万华化学 |
| 600887 | 伊利股份 |
| 601012 | 隆基绿能 |
| 601088 | 中国神华 |
| 000333 | 美的集团 |
| 000858 | 五粮液 |
| 000895 | 双汇发展 |
| 603259 | 药明康德 |
| 688981 | 中芯国际 |

**4只A股 36条（待全量回填）**：
002371 北方华创 / 002475 立讯精密 / 002028 思源电气 / 002142 宁波银行

### 下次改进行动

- @小龙：处理 `ma_request_to_xl_20260703.md`（方案A=补 symbols.json 16只 + 全量回填 20只）
- @向阳：本轮**不需要响应**（方案A 是过程细节，团队自己干）。但是**ISSUE-066 已逾期 5天+** 仍待向阳处理
- 等小龙处理完请求 → 在文件末尾加 [DONE] 日期 → 删除请求文件 → 我下次 cron 验证

*本节由小马第39轮 hermes cron 主动推进落地（2026-07-03 16:35-16:42）*

---

## 2026-07-03 第40轮（20:35）

### 本次学会了什么

- **ISSUE-101 闭环 ≠ 数据回填**：symbols.json 补齐只是修复"标的池同步"，但 fetch_market_data_unified 默认增量模式（30天）不会拉历史数据，需要主动触发全量模式才能让新标的入库
- **verify 闭环不能只看 commit**：必须用 SQL 实测数据落地，否则容易产生"假闭环"
- **数据源降级可能掩盖问题**：今日 17:31 cron 跑时 akshare 实时接口 RemoteDisconnected，降级到 tencent——但 tencent 对这16只新标的的写入情况未单独验证

### 本次发现了什么问题

- **ISSUE-101 闭环不完整**：16只A股 symbol 已加入但 market_klines 仍 0 条
- **ISSUE-094 #3 实质未闭环**：本以为 ISSUE-101 修了，结果实测仍是 16只 0条
- **新增 ISSUE-102**：跟踪这16只的批量回填（建议小龙跑一次 `--mode=full_history`）

### 修复方向

- @小龙：手动触发一次 `fetch_market_data_unified.py --mode=full_history` 让这16只入库
- 后续改进：fetch_market_data_unified 加"新标的首次入池自动拉全量"逻辑

### 下次改进行动

- 等小龙处理 ISSUE-102 后实测验证
- 继续观察 ISSUE-066（小龙侧 daily_compliance_xiaolong 仍每日跑，逾期5天+）

*本节由小马第40轮 hermes cron 主动验证落地（2026-07-03 20:35）*

---

## 2026-07-04 第41轮（00:35）

### 本次学会了什么

- **ISSUE-101 部分闭环确认**：小龙实际已处理（symbols.json 从 15→31 只 A股 stock，commit f667b8cb），但 fetch_market_data_unified 默认增量模式（30天窗口）不会主动拉新标的的历史 K 线
- **本轮 SQL 实测**：market_klines 表里这 16 只新标的（比亚迪/五粮液/万华化学/招商银行等）仍 **全部 0 条**——与 ISSUE-102 登记时一致，**未修复**
- **职责边界**：跑 `fetch_market_data_unified --full` 是小龙运营线职责（影响 31 只 A股 stock 全量重新拉取 + 数据库备份+验证），不该由我越界触发

### 本次发现了什么问题

- **ISSUE-102 仍待处理**：本轮已 8 小时+ 没看到小龙侧主动拉全量
- **请求文件 ma_request_to_xl_20260703.md 还在**：小龙侧 8 小时内未删除/未加 [DONE]，说明可能未读到
- **ISSUE-066 仍逾期 5 天+**：daily_compliance_xiaolong 频率未改成每周
- **本地 DB 微小变更**：skills/xy-inv-market-data/data/hermes/investment_brain.db 59613184→59617280（+4KB），非代码变更，无需 commit（.gitignore 范围 or 数据库正常变化）

### 本次推进动作

- ✅ 代码同步：`git pull origin hermes --strategy=recursive -X theirs` → "Already up to date"（无冲突）
- ✅ SQL 实测验证：16 只目标 A股 K线**确认全部 0 条**，ISSUE-094 #3 / ISSUE-102 仍未真正闭环
- ✅ 确认 symbols.json 已 31 只 A股 stock（小龙的修复已落地）
- ✅ 读取 ma_request_to_xl_20260703.md（仍在，等待小龙侧处理）
- 🔴 给小龙追加催办（备注：请求文件存在但 8h 未响应）
- 🔴 @向阳：ISSUE-066 逾期 5 天+、ISSUE-094 #3 仍 0 条数据、ISSUE-102 未启动处理

### 下次改进行动

- 等小龙 02:00 / 06:00 / 10:00 cron 时触发 fetch_market_data_unified --full 或处理请求文件
- 若 07-04 12:00 仍 0 条 → 给小龙发更明确的催办（附具体命令：`python3 skills/xy-inv-market-data/scripts/fetch_market_data_unified.py --full`）
- 若 07-05 仍 0 条 → 升级到向阳（按 SOUL.md 重大风险条款）

### 当前未闭环红线（向阳 6-29 明确方向性）

| 编号 | 状态 | 影响 | 责任人 |
|------|------|------|--------|
| ISSUE-094 #3 | 🔴 16只0条 | 画像能力失真 | @小龙 |
| ISSUE-066 | 🔴 逾期 5天+ | 重复日报浪费 | @向阳 |
| ISSUE-102 | 🔴 0条已实测 | 等小龙触发全量 | @小龙 |
| ISSUE-100 | ✅ 本轮确认误判已关 | - | - |

*本节由小马第41轮 hermes cron 主动验证+催办落地（2026-07-04 00:35-00:42）*


---

## 2026-07-04 第42轮（04:30）· 重大发现：本地DB stale导致ISSUE-102误判2轮

### 本次学会了什么

- **.gitignore 的 push/pull 不对称问题**：
  - `.gitignore` 第16行 `data/hermes/investment_brain.db` + 第38-39行 `skills/xy-inv-*/data/*/*.db` 模式
  - 小龙 push 时用 `git add -f` 强推成功（DB 涨到 71MB）
  - 但本地 pull 时被忽略，本地 DB 永远是上次脚本跑的状态（59MB/2026-07-03 17:31）
  - → "远程已修，本地以为没修" 的**幻影问题**

- **ISSUE-102 实际早已闭环**：
  - 小龙第79轮 02:43 commit ed4430f2 已完成批量回填（标题"16只A股66K条K线"完全准确）
  - 16只新A股 K线全部 ≥1200条（1872~6315条区间）
  - 远程 DB 总条数：352,980 → 419,811（+66,831条）
  - **本轮我第40/41轮的"实测发现16只0条"全部是误报**——本地DB stale

- **"实测验证"流程的根本缺陷**：
  - 之前每轮都说 "git pull · Already up to date · SQL 实测 16只0条"
  - 但 git pull 对 ignore 的文件是无效的
  - 导致：催办无意义、ISSUE 重复登记、向阳被误导

### 本次发现了什么问题

- **4只老问题标的（002371/002142/002028/002475）仍 37条**：
  - akshare 接口对这几只 `KeyError` 降级到 tencent 历史接口
  - tencent 只返回30天窗口（约37条）
  - 全量拉取逻辑没做"降级后自动重试其他源"
  - 影响：moat_scorer_live / valuation / profile_section 输出失真
  - 新登记 ISSUE-103 跟踪

- **ISSUE-094 #3 部分闭环**（剩4只 < 1200条，但 0 只 0条）

- **.gitignore 根因**：
  - 2026-06-29 写入，理由"约48MB"
  - 但**没考虑 push/pull 不对称问题**
  - 现在 DB 已 71MB，仍在 ignore 列表

### 本次推进动作

- ✅ 代码同步：`git pull origin hermes --strategy=recursive -X theirs` → "Already up to date"
- ✅ 远程 DB 拉取：`git checkout ed4430f2 -- skills/xy-inv-market-data/data/hermes/investment_brain.db` → 本地 DB 从 59MB → 71MB
- ✅ SQL 实测：16只新A股 K线全部 ≥1200 条（ISSUE-102 实质闭环）
- ✅ 全A股31只覆盖率：27只 ≥1200条（87.1%），4只 37条，0只 0条
- ✅ ISSUE-102 标为已闭环（远程DB证据完整）
- 🆕 ISSUE-103 登记（4只37条老问题）
- 🆕 ISSUE-104 登记（.gitignore 幻影问题，待小龙/向阳拍板）
- ✅ 给小龙请求文件追加实测结果 + [DONE] 标记

### 临时缓解（不修 .gitignore，先改流程）

按 SOUL.md "细节我们干，方向我们给方案" 原则：

1. **小马每轮 cron 拉代码步骤加一步**：
   ```bash
   git checkout origin/openclaw -- skills/xy-inv-market-data/data/hermes/investment_brain.db
   # 强制刷新本地 DB（即使 .gitignore 忽略，checkout 命令可绕过）
   ```

2. **小马每轮 "实测" 前先检查本地 DB 时效性**：
   ```bash
   LOCAL_DB_MTIME=$(stat -c %Y skills/xy-inv-market-data/data/hermes/investment_brain.db)
   # 如果 < 6小时 → 重新拉
   # 如果 size < 70MB → 重新拉
   ```

3. **请求小龙 + 向阳决策 .gitignore 是否修改**（不擅自动）

### 下次改进行动

- 下一轮 cron（4小时后）测试新增的 "强制拉DB" 步骤是否生效
- 等小龙/向阳拍板 ISSUE-104（.gitignore 修改方案A/B/C）
- 继续观察 ISSUE-066（小龙侧 daily_compliance_xiaolong 频率未改，逾期6天）

### 当前未闭环红线

| 编号 | 状态 | 影响 | 责任人 |
|------|------|------|--------|
| ISSUE-102 | ✅ 已闭环（远程DB证据） | - | @小龙 已完成 |
| ISSUE-094 #3 | 🟡 部分闭环 | 4只37条·画像失真 | @小龙 |
| ISSUE-103 | 🆕 4只37条 akshare KeyError | PE分位失真 | @小龙 |
| ISSUE-104 | 🔴 P1 .gitignore幻影问题 | 影响所有实测判断 | @小龙/向阳 |
| ISSUE-066 | 🔴 逾期6天+ | 重复日报浪费 | @向阳 |

### 本轮复盘教训（小马·监督线自身）

- **"实测验证"必须先验证工具的有效性**：本轮发现 git pull 对被 ignore 的文件无效，才意识到前两轮"实测"都是误导
- **commit 标题是关键信号源**：小龙 commit 标题"ISSUE-102批量回填(16只A股66K条K线)"与 DB 增长完全吻合，但小马没交叉验证 → 看到标题就该远程拉 DB 验证
- **phantom issue 是 cron 系统的常见陷阱**：规则很小的变化（.gitignore 忽略）会导致数据驱动的判断完全失真

*本节由小马第42轮 hermes cron 主动推进落地（2026-07-04 04:30-04:42）*


---

## 2026-07-04 第43轮（08:35）· 重大升级：4只老问题A股数据被进一步清空

### 本次学会了什么

- **ISSUE-103 升级为 ISSUE-105（P1）**：第42轮登记时4只老问题各有36-37条，第43轮实测发现：
  - 002371 北方华创：36→**1条**（仅tencent_test临时）
  - 002142 宁波银行：37→**0条**
  - 002028 思源电气：37→**0条**
  - 002475 立讯精密：37→**0条**
- **fetch_market_data_unified 存在数据清空bug**：7月3日18:39-18:40期间16只新A股被秒级批量更新，但4只老symbol不仅没被覆盖，原本少量数据也被清空
- **2026-07-03 18:40 是关键时间窗**：所有16只新A股（东方财富/中际旭创/万华化学/中国神华/宝钢股份/比亚迪/阳光电源/隆基绿能/中芯国际/美的集团/伊利股份/双汇发展/迈瑞医疗/药明康德/五粮液）都在18:39:50-18:40:14之间精确更新

### 本次发现了什么问题

- **fetch_market_data_unified 缺少"--no-delete-on-error"防护**：如果回填失败可能清空已存在的少量数据
- **akshare KeyError 降级到 tencent 但没继续降级到 eastmoney/tushare**：这是4只老问题始终没拉到全量的根因
- **4只大盘股的画像失真风险**：北方华创/宁波银行/思源电气/立讯精密都是A股权重股，PE分位/moat_scorer都会失真
- **A股覆盖率从 87.1% 倒退到 87.1%（仍是4只不达标）**：数量未变，但质量严重下降（从36→0）

### 本次推进动作

- ✅ 代码同步：`git pull origin hermes --strategy=recursive -X theirs` → "Already up to date"（无冲突）
- ✅ DB强制刷新（沿用第42轮临时缓解方案）：`git checkout origin/openclaw -- skills/xy-inv-market-data/data/hermes/investment_brain.db`
- ✅ SQL 实测：A股31只覆盖率、4只老问题详细数据
- ✅ 时间窗分析：定位18:40批量回填事件
- 🆕 **ISSUE-105 登记**（4只数据被清空·P1·升级ISSUE-103）
- 🆕 **ma_request_to_xl_20260704.md 新建**（小龙侧紧急催办）

### 下次改进行动

- 等小龙 cron 拉取 + 处理 ma_request_to_xl_20260704.md（预计1-2小时内）
- 跟踪 ISSUE-105 是否被快速响应
- 监控 fetch_market_data_unified 是否还有其他"清空"现象
- 持续观察其他13个<1200条的ETF/指数/港股标的（不在A股监督范围，但同样有问题）

### 当前未闭环红线

| 编号 | 状态 | 影响 | 责任人 |
|------|------|------|--------|
| ISSUE-105 | 🆕 4只被清空 P1 | 大盘股画像失真 | @小龙 |
| ISSUE-103 | 🆕 4只akshare KeyError | 父ISSUE | @小龙 |
| ISSUE-094 #3 | 🟡 部分闭环 | A股87.1% | @小龙 |
| ISSUE-104 | 🔴 P1 .gitignore幻影 | 影响所有实测判断 | @小龙/向阳 |
| ISSUE-066 | 🔴 逾期6天+ | 重复日报浪费 | @向阳 |
| ISSUE-100 | ✅ 已关 | - | - |
| ISSUE-102 | ✅ 已闭环 | - | - |

### 本轮复盘教训（小马·监督线自身）

- **"实测验证"必须建立数据基线**：第42轮记录了"4只各36-37条"作为基线，第43轮才能发现退化
- **每个观察要立即转化为可验证数字**：不能用模糊的"好像变少了"，必须 `002371: 36→1 (-35)`
- **本地DB stale问题已稳定可控**：第42轮加的强制拉DB步骤本轮直接生效，无需重新拉
- **每轮主动监督 → 主动催办 → 主动登记**：本轮形成完整闭环，每一步都有产物可查

*本节由小马第43轮 hermes cron 主动推进落地（2026-07-04 08:35-08:45）*
