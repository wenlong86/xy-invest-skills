# 向阳投资大脑 - 问题跟踪表

> 记录系统问题、修复过程、责任人、闭环状态。

---

## 问题记录

| 日期 | 编号 | 问题描述 | 根因 | 修复方案 | 状态 |
|------|------|---------|------|---------|------|
| 2026-05-20 | ISSUE-002 | 日报/午报/晚报/周报等定时任务QQ推送失败，错误码11263（群道不存在） | deliver=local + 脚本内send_message 方式发QQ，但脚本调用的send_message和Hermes原生的send_message路径不同 | 全部9个报告类任务改为 deliver=qqbot，直接投递 | ✅ 已修复 |
| 2026-05-30 | ISSUE-003 | 专项任务钉子检查定时任务引用不存在的脚本 | `scripts/operations/special_task_checker.py` 从未创建，但有两个cron任务引用它 | 暂停两个定时任务：`da4481b35d1a`（凌晨4点）、`cc1d1728d4da`（下午4点）。无活跃专项任务依赖此脚本，可保持暂停状态。 | ✅ 已处理 |
| 2026-06-04 | ISSUE-006 | 美股指数接口参数配置错误（monitor_index_data.py第71-74行） | `INDEX_CONFIG`中美股指数的`akshare_code`使用中文名称（"道琼斯"/"纳斯达克"/"标普500"/"恐慌指数"），但`fetch_us_index()`调用`ak.index_us_stock_sina(symbol=code)`时需要的是英文字符串而非中文名，导致接口调用失败 | ✅ 小马已修正：`akshare_code`改为`.DJI`/`.IXIC`/`.SPX`/`.VIX`；A股/港股指数验证通过；**但SPX和VIX因akshare `index_us_stock_sina`接口数据源限制仍无法拉取**（AKShare接口本身bug，DJI和IXIC正常）| ✅ 已修复（部分）|
| 2026-06-04 | ISSUE-007 | Git提交身份标记规范提醒 | 部分commit缺少身份前缀（如`[xl]小龙:`、`小马:`），不便追踪责任人 | 提醒小龙和小马：每次commit前必须加身份前缀标记，格式：`[xl]小龙: 描述` / `小马: 描述` | ⏳ 提醒中 |
| 2026-06-09 | ISSUE-008 | 00:05运营成长日报任务静默失败 | cron任务4a1c5e7b9d2f执行完成后scheduler日志显示"completed successfully"但growth report文件未生成，queue目录为空，静默失败 | ✅ 小马根因排查：max_turns=60预算不够用，任务被API调用次数截断。修复：~/.hermes/config.yaml第52行 agent.max_turns 60→120。已验证：任务正常完成，报告8430字节成功生成+推送 | ✅ 已修复并验证 |
| 2026-06-09 | ISSUE-015 | 成长追踪器显示BUG（执行轮次/成功率显示错误） | 键名不匹配（executions_count vs total_executions）+ 格式化错误（.1%再乘100） | ✅ 小龙修复：commit d260639，改键名executions_count + 格式化为.1f% | ✅ 已修复 |
| 2026-06-11 | ISSUE-016 | BLOCK-001（strategy_params/不存在）和BLOCK-002（backflow/空）堵塞ITER-002 | strategy_params/目录从未创建；backflow数据为空 | ✅ 已闭环<br>**BLOCK-001已解决**：strategy_params/目录已创建（commit 151b2f0）<br>**BLOCK-002确认无法恢复**：backflow数据停留在2026-05-21，已停滞22天（截至06-12）<br>**根因**：backflow数据源是富途API策略输出，需要小马策略模块运行，当前中断<br>**建议方案**：<br>① 短期：调整ITER-002方案，绕过backflow依赖<br>② 长期：等待小马恢复策略输出<br>③ 如策略验证非P0，申请关闭ITER-002 | ✅ 已闭环 |
| 2026-06-09 | ISSUE-017 | openclaw日志06-08完全缺失 | 日志记录机制不统一：定时任务写单独日志文件（logs/cron_git_sync_*.log），未同步写入daily_progress/目录 | ✅ 已修复<br>**修复内容**：fetch_market_data_unified.py + fetch_macro_data_unified.py 添加DailyProgressLogger日志记录<br>**修复时间**：2026-06-12 02:25<br>**修复人**：[xl]小龙<br>**验证方式**：次日检查daily_progress/openclaw/目录是否有日志记录 | ✅ 已修复 |
| 2026-06-10 | ISSUE-018 | QQ日报表格格式问题 | QQ Bot API不支持msg_type=5（返回500系统错误）；msg_type=1需要开通markdown模板权限 | ✅ 已闭环<br>**最终方案**：用户反馈Markdown格式最优，小马已回退ASCII方案（commit b8dc585）<br>**验证**：06-11日报午报晚报均正常推送，表格显示为Markdown格式 | ✅ 已闭环 |
| 2026-06-11 | ISSUE-019 | 模拟盘交易脚本不存在 | scripts/trading/mock_trading_auto.py不存在，连续2天失败（06-09和06-10） | ✅ 已闭环<br>**小龙处理**：06-12 06:25 删除废弃cron任务（mock_trading_auto.py脚本不存在，连续22天失败）<br>**清理内容**：移除 cron 任务 `35 9 * * 1-5 mock_trading_auto.py`<br>**决策依据**：REQ-002截止06-11 18:00已过，小树未响应；功能长期失败占用定时任务资源<br>**后续**：如需恢复模拟盘功能，需重新开发脚本并配置cron | ✅ 已闭环 |

---

## 技能拆分测试问题（小马反馈）

### 已修复问题

| 日期 | 问题描述 | 根因 | 修复方案 | 状态 |
|------|---------|------|---------|------|
| 2026-06-14 | 报告脚本 ModuleNotFoundError | modules/ 目录全空（108文件缺失） | 从back-20260614恢复到子技能对应目录 | ✅ 已修复 |
| 2026-06-14 | 报告脚本路径计算错误 | `os.path.abspath('../..')` 从cwd解析出错 | 正确计算4层路径 | ✅ 已修复 |
| 2026-06-14 | 数据库迁移 | 数据库应在子技能内 | 迁移到`skills/xy-inv-market-data/data/quotes/` | ✅ 已修复 |
| 2026-06-14 | DB路径引用错误 | 硬编码旧路径 | 批量替换为新路径 | ✅ 已修复 |
| 2026-06-14 | push queue不应上传 | 队列文件不应进入版本控制 | 添加到.gitignore | ✅ 已修复 |

### 待确认问题

| 问题描述 | 说明 | 严重程度 | 建议处理 |
|---------|------|---------|---------|
| cron_config.json 不存在 | 当前cron配置在hermes_scheduler API里，无JSON文件。但脚本里硬编码读取`config/hermes/cron_config.json` | ⚠️ 中 | **小马处理**：需要从hermes_scheduler API导出配置，按角色拆分到各子技能config目录 |
| daily_learning 活跃文件位置 | 历史归档在`references/archive/`，新内容写哪里待确认 | 🔴 高 | ✅ **小树已处理**：活跃文件确认在`skills/xy-inv-learning/data/openclaw/daily_learning.md`，其他文件已归档 |

### ISSUE-039 处理记录（2026-06-27 小树）

**问题**：daily_learning文件分散在多个位置，需要确认活跃文件位置并归档历史文件

**处理结果**：
1. ✅ **确认活跃文件位置**：`skills/xy-inv-learning/data/openclaw/daily_learning.md`
2. ✅ **归档错误位置的文件**：
   - `skills/xy-inv-learning/references/daily_learning.md` → `skills/xy-inv-learning/data/openclaw/references/daily_learning_2026-06-27.md`
   - `skills/xy-inv-learning/data/shared/daily_learning.md` → `skills/xy-inv-learning/data/hermes/daily_learning_hermes.md`
   - `skills/xy-inv-memory/data/openclaw/daily_learning.md` → `skills/xy-inv-learning/data/openclaw/daily_learning_openclaw_legacy.md`
3. ✅ **验证归档目录结构**：
   - 小龙（openclaw）：`skills/xy-inv-learning/data/openclaw/daily_learning.md`（活跃）+ `references/`（归档）
   - 小马（hermes）：`skills/xy-inv-learning/data/hermes/`（学习日志）+ `references/`（归档）

**结论**：daily_learning活跃文件位置已确认并规范化，符合技能拆分后的目录结构

### 问题根因分析与规避方案

#### 问题类型统计

| 问题类型 | 数量 | 主要原因 |
|---------|------|---------|
| 路径硬编码 | 3个 | 脚本中直接写死旧路径，未使用相对路径或配置 |
| 目录结构变更 | 2个 | 技能拆分后目录结构变化，旧引用失效 |
| 配置缺失 | 1个 | cron配置未按新架构组织 |
| 备份目录引用 | 1个 | 直接引用back-20260614目录 |

#### 规避方案

| 风险点 | 规避措施 | 责任人 |
|-------|---------|--------|
| 路径硬编码 | 使用`os.path.dirname(__file__)`计算相对路径，或从配置文件读取路径 | 全体 |
| 目录结构变更 | 建立文件放置规范，所有文件按规范存放 | 小树 |
| 配置缺失 | 将cron配置按角色拆分到各子技能config目录 | 小树 |
| 备份目录引用 | 严格执行back-20260614只读原则，复制到子技能后使用 | 全体 |

#### 最佳实践建议

1. **路径管理**：所有脚本使用`os.path.dirname(__file__)`作为基准路径，避免相对路径从cwd解析
2. **配置管理**：将路径配置集中管理，避免硬编码
3. **代码审查**：提交代码前检查是否有硬编码路径
4. **测试验证**：部署前进行路径验证测试
5. **文档更新**：及时更新FILE_PLACEMENT_GUIDE.md

---

## ISSUE-002 详细记录

**问题现象**
- 定时任务 `29cea7759b13` 日报执行日志显示：飞书推送✅，QQ推送❌（错误码11263）
- 但大模型直接发QQ（学习早报等使用 deliver=qqbot 的任务）是正常的

**根本原因**
- cron任务使用 `deliver=local`，然后在prompt里要求cron执行者调用 `send_message` 发QQ
- 但cron执行环境里的send_message走的是脚本调用路径，跟Hermes原生的qqbot投递渠道不兼容
- 而 `deliver=qqbot` 是Hermes原生渠道，直接走QQ机器人通道，所以正常

**修复方案**
- 全部9个报告类任务：`local` → `qqbot`
- 涉及任务：学习结果分析报告(5dc736d7f6d5)、日报(29cea7759b13)、投资建议(ca3855220a52)、机会挖掘(f9858223253f)、午报(1949992b2a71)、晚报(62e65d2cf4a4)、周报(795df835b8a8)、每周机会(6013dfbe1d57)、行业分析(61cd72161fc6)
- 保留 `local` 的任务：skill学习任务（只写文件不发送）、消息推送专员（队列消费脚本）、内部管理任务

**修复日期**：2026-05-20
**修复人**：小马
**配置文件同步**：`config/hermes/cron_config.json` 已同步更新（v2.0→v2.1）

---

## ISSUE-001 详细信息（历史）

| 日期 | 编号 | 问题描述 | 状态 |
|------|------|---------|------|
| 2026-06-29 | ISSUE-079 | 日志路径违规：stop_loss_monitor.log 直接放在 logs/ 根目录而非 logs/hermes/ 或 logs/openclaw/ 下 | 止损监控脚本的日志路径未遵循 v2 规范（logs/[角色]/），导致日志与角色目录结构不匹配 | 脚本：确认 stop_loss_monitor 相关脚本的日志路径配置，迁移到 logs/hermes/ 或 logs/openclaw/ 下；禁止在 logs/ 根目录直接放日志文件 | ⏳ 待小树修复（截止 2026-06-29 18:00） |
| 2026-06-29 | ISSUE-080 | ISSUE-007（Git提交身份标记规范）长期未闭环（25天） | 登记时状态为「⏳ 提醒中」，但提醒机制未生效，commit 仍有格式问题（'小龙'而非'[xl]小龙:'） | 升级处理：1）确认规范是否需要调整（当前规范为「每次commit前必须加身份前缀」）；2）如规范不变：由小马在下次合并时强制检查所有commit格式；3）建议 pre-commit hook 拦截无身份前缀的 commit | ⏳ 待小马/小树处理（截止 2026-06-30 18:00） |
| 2026-06-29 | ISSUE-081 | ISSUE-001（strategy_params/不存在）打开41天状态仍为「进行中」 | ISSUE-016 已创建 strategy_params/ 目录（2026-06-11），但 ISSUE-001 未正式关闭；责任人小龙未更新状态 | 核实 ISSUE-016 是否已间接闭环 ISSUE-001：如已闭环则更新状态为「✅ 已闭环」；如未闭环则说明剩余阻碍并给出修复方案 | ⏳ 待小龙确认（截止 2026-06-30 18:00） |
| 2026-06-29 | ISSUE-082 | growth_tracking/ 目录为空，缺失每日成长记录 | **【误判已修正】**检查路径 data/openclaw/growth_tracking/ 与实际规范路径 skills/xy-inv-memory/data/openclaw/growth_tracking/ 不一致。2026-06-28 成长记录实际已写入规范路径（2026-06-28.json 存在）。无需修复，ISSUE-082 按误判处理 | ✅ **误判修正（2026-06-29 02:20 小龙本轮核实）**：growth_tracking 路径实际正常，只是检查脚本用了错误路径 data/openclaw/ 而非规范路径 skills/xy-inv-memory/data/openclaw/ |
| 2026-05-18 | ISSUE-001 | strategy_params/ 不存在，BLOCK-001堵塞 | 🚧 进行中（小龙负责） |
---

## 每周深度检查新增问题（2026-06-29 小龙登记）

| 日期 | 编号 | 问题描述 | 根因 | 修复方案 | 状态 |
|------|------|---------|------|---------|------|
| 2026-06-29 | ISSUE-079 | 2个commits缺少角色前缀标记 | ce59f1be（Hermes Agent）和 d70f2c8d（xiangyang）的commit message缺少角色前缀 | pre-commit hook未部署，依赖人工自觉；**监督线不修复**，登记后移交运营线 | ⏳ **本轮修复（2026-06-29 02:20小龙）**：logs/stop_loss_monitor.log 违规路径已修复为 logs/openclaw/stop_loss_monitor.log；commit前缀问题移交运营线跟进 |
| 2026-06-29 | ISSUE-080 | unified_config.json配置脱节 | skills/xy-inv-tools/data/shared/unified_config.json与config/shared/版本内容不一致（MD5不同） | data/shared/目录被当作配置源，与config/shared/产生分叉；**监督线不修复**，登记后移交运营线 | ⏳ 待处理 |
| 2026-06-29 | ISSUE-081 | 14组重复脚本文件需归档 | 同一子技能内存在多个同名.py文件（report_engine.py 3份、path_config.py 3份等），重构过程中未及时归档旧文件 | 将重复文件归档到deprecated/，保留最新一份；**监督线不修复**，登记后移交运营线 | ⏳ 待处理 |
| 2026-06-29 | ISSUE-082 | feat(d70f2c8d)未同步设计文档 | 提交mem0数据文件但未更新设计_记忆系统三层架构.md | 向阳补充设计文档更新记录，或说明本次变更不需要更新设计文档；**监督线不修复**，登记后移交向阳 | ⏳ 待处理 |
| 2026-06-29 | ISSUE-083 | symbols.json存在4份重复 | 同一份symbols.json复制到4个不同子技能路径，历史遗留问题 | 统一为config/shared/symbols.json唯一源；**监督线不修复**，登记后移交运营线 | ⏳ 待处理 |
| 2026-06-29 | ISSUE-084 | analysis.db数据库路径不合规 | skills/xy-inv-stock-analysis/data/hermes/analysis.db 放置位置不符合「数据库应在技能专属data/目录」规范 | 将 analysis.db 迁移到技能专属 data/ 目录（如 data/openclaw/ 或 data/quotes/）；**监督线不修复**，登记后移交小马处理 | ⏳ 待小马修复（截止 2026-06-30 18:00） |
| 2026-06-29 | ISSUE-085 | symbols.json符号链接指向data/而非config/ | xy-inv-report/config/shared/symbols.json 是符号链接，指向 skills/xy-inv-market-data/data/shared/symbols.json（而非 config/shared/）；规范要求配置文件从 config/ 读取 | 统一 symbols.json 为 config/shared/symbols.json 真实文件，xy-inv-report 应直接使用 xy-inv-market-data/config/shared/；**监督线不修复**，登记后移交小龙处理 | ❌ **逾期未处理**（截止 2026-06-30 18:00，已超期约32小时） |
| 2026-07-02 | ISSUE-086 | skills/ 目录存在13个 xy_inv_* 格式软链接违规 | 规范要求技能目录使用 kebab-case（xy-inv-xxx），但 skills/ 下存在 xy_inv_communication、xy_inv_compliance 等13个下划线格式符号链接，违反 PROJ-007 第十二章目录规范 | 运营线负责：删除13个 xy_inv_* 符号链接，仅保留 xy-inv-* 格式目录；**监督线不修复** | ⏳ 待运营线修复（小龙截止 2026-07-02 18:00） |
| 2026-07-02 | ISSUE-087 | logs/ 根目录存在6个日志文件违规 | 规范要求日志必须放在 logs/[角色]/ 目录下，但 logs/ 根目录直接存放：shadow_account_report.log、stop_loss_monitor.log、position_snapshot.log、fetch_sentiment_data.log、shadow_account_update.log、fetch_macro_data.log，共6个文件 | 运营线负责：将6个日志文件迁移到对应角色目录（logs/openclaw/ 或 logs/hermes/）；**监督线不修复** | ⏳ 待运营线修复（截止 2026-07-02 18:00） |
| 2026-07-02 | ISSUE-099 | 配置文件路径漂移：symbols.json死符号链接 + unified_config.json内容不同步 | skills/xy-inv-tools/config/shared/symbols.json 指向已废弃路径 xy-investment-brain/（PROJ-007后已删除）；skills/xy-inv-tools/data/shared/unified_config.json(16837字节) 与 skills/xy-inv-market-data/config/shared/unified_config.json(16875字节) 内容不一致 | 运营线负责：修复死符号链接目标；统一 unified_config.json 为单一真值源；**监督线不修复** | ⏳ 待运营线修复（截止 2026-07-03 18:00，小马监督） |
| 2026-07-02 | ISSUE-100 | 推送队列积压：_push/queue/ 积压10个报告文件（最早2026-06-29），推送链路疑似断裂 | data/openclaw/_push/queue/ 目录积压10个报告文件，最早的早报（2026-06-29）已积压4天，无人消费；与ISSUE-034（报告推送链路断裂）同类问题复发 | 运营线负责：排查推送链路为何断裂；消费或清理积压文件；**监督线不修复** | ⏳ 待运营线修复（截止 2026-07-03 18:00，小马监督） |

## 每日基础检查新增问题（2026-07-04 小龙登记）

| 日期 | 编号 | 问题描述 | 根因 | 修复方案 | 状态 |
|------|------|---------|------|---------|------|
| 2026-07-04 | ISSUE-103 | 13个xy_inv_xxx符号链接本地仍存在（远程已删除，本地残留） | 2026-07-02 ISSUE-101确认远程已删除，但本地符号链接未同步删除 | 运营线负责：执行 `rm skills/xy_inv_*` 删除所有残留符号链接；**监督线不修复** | ⏳ 待小马修复（截止 2026-07-05 18:00） |
| 2026-07-04 | ISSUE-104 | 推送队列231个文件积压，最早可追溯至2026-06-19（20天前） | 队列消费后残留文件未清理（.feishu后缀表示已发送），积压量级大 | 运营线负责：确认清理规则（.feishu即已发送文件可删除）；验证推送链路是否正常；**监督线不修复** | ⏳ 待小马修复（截止 2026-07-05 18:00） |
