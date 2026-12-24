# 向阳投资大脑 - 问题跟踪表

> 记录系统问题、修复过程、责任人、闭环状态。

---

## 问题记录

| 日期 | 编号 | 问题描述 | 根因 | 修复方案 | 状态 | 详情 |
|------|------|---------|------|---------|------|------|
| 2026-05-20 | [ISSUE-002](issues/ISSUE-002.md) | 日报/午报/晚报/周报等定时任务QQ推送失败，错误码11263（群道不存在） | deliver=local + 脚本内send_message 方式发QQ，但脚本调用的send_message和Hermes原生的send_message路径不同 | 全部9个报告类任务改为 deliver=qqbot，直接投递 | ✅ 已修复 |

| 2026-05-30 | [ISSUE-003](issues/ISSUE-003.md) | 专项任务钉子检查定时任务引用不存在的脚本 | `scripts/operations/special_task_checker.py` 从未创建，但有两个cron任务引用它 | 暂停两个定时任务：`da4481b35d1a`（凌晨4点）、`cc1d1728d4da`（下午4点）。无活跃专项任务依赖此脚本，可保持暂停状态。 | ✅ 已处理 |

| 2026-06-04 | [ISSUE-006](issues/ISSUE-006.md) | 美股指数接口参数配置错误（monitor_index_data.py第71-74行） | `INDEX_CONFIG`中美股指数的`akshare_code`使用中文名称（"道琼斯"/"纳斯达克"/"标普500"/"恐慌指数"），但`fetch_us_index()`调用`ak.index_us_stock_sina(symbol=code)`时需要的是英文字符串而非中文名，导致接口调用失败 | ✅ 小马已修正：`akshare_code`改为`.DJI`/`.IXIC`/`.SPX`/`.VIX`；A股/港股指数验证通过；**但SPX和VIX因akshare `index_us_stock_sina`接口数据源限制仍无法拉取**（AKShare接口本身bug，DJI和IXIC正常）| ✅ 已修复（部分）|

| 2026-06-04 | [ISSUE-007](issues/ISSUE-007.md) | Git提交身份标记规范提醒 | 部分commit缺少身份前缀（如`[xl]小龙:`、`小马:`），不便追踪责任人 | 提醒小龙和小马：每次commit前必须加身份前缀标记，格式：`[xl]小龙: 描述` / `小马: 描述` | ⏳ 提醒中 |

| 2026-06-09 | [ISSUE-008](issues/ISSUE-008.md) | 00:05运营成长日报任务静默失败 | cron任务4a1c5e7b9d2f执行完成后scheduler日志显示"completed successfully"但growth report文件未生成，queue目录为空，静默失败 | ✅ 小马根因排查：max_turns=60预算不够用，任务被API调用次数截断。修复：~/.hermes/config.yaml第52行 agent.max_turns 60→120。已验证：任务正常完成，报告8430字节成功生成+推送 | ✅ 已修复并验证 |

| 2026-06-09 | [ISSUE-015](issues/ISSUE-015.md) | 成长追踪器显示BUG（执行轮次/成功率显示错误） | 键名不匹配（executions_count vs total_executions）+ 格式化错误（.1%再乘100） | ✅ 小龙修复：commit d260639，改键名executions_count + 格式化为.1f% | ✅ 已修复 |

| 2026-06-11 | [ISSUE-016](issues/ISSUE-016.md) | BLOCK-001（strategy_params/不存在）和BLOCK-002（backflow/空）堵塞ITER-002 | strategy_params/目录从未创建；backflow数据为空 | ✅ 已闭环<br>**BLOCK-001已解决**：strategy_params/目录已创建（commit 151b2f0）<br>**BLOCK-002确认无法恢复**：backflow数据停留在2026-05-21，已停滞22天（截至06-12）<br>**根因**：backflow数据源是富途API策略输出，需要小马策略模块运行，当前中断<br>**建议方案**：<br>① 短期：调整ITER-002方案，绕过backflow依赖<br>② 长期：等待小马恢复策略输出<br>③ 如策略验证非P0，申请关闭ITER-002 | ✅ 已闭环 |

| 2026-06-09 | [ISSUE-017](issues/ISSUE-017.md) | openclaw日志06-08完全缺失 | 日志记录机制不统一：定时任务写单独日志文件（logs/cron_git_sync_*.log），未同步写入daily_progress/目录 | ✅ 已修复<br>**修复内容**：fetch_market_data_unified.py + fetch_macro_data_unified.py 添加DailyProgressLogger日志记录<br>**修复时间**：2026-06-12 02:25<br>**修复人**：[xl]小龙<br>**验证方式**：次日检查daily_progress/openclaw/目录是否有日志记录 | ✅ 已修复 |

| 2026-06-10 | [ISSUE-018](issues/ISSUE-018.md) | QQ日报表格格式问题 | QQ Bot API不支持msg_type=5（返回500系统错误）；msg_type=1需要开通markdown模板权限 | ✅ 已闭环<br>**最终方案**：用户反馈Markdown格式最优，小马已回退ASCII方案（commit b8dc585）<br>**验证**：06-11日报午报晚报均正常推送，表格显示为Markdown格式 | ✅ 已闭环 |

| 2026-06-11 | [ISSUE-019](issues/ISSUE-019.md) | 模拟盘交易脚本不存在 | scripts/trading/mock_trading_auto.py不存在，连续2天失败（06-09和06-10） | ✅ 已闭环<br>**小龙处理**：06-12 06:25 删除废弃cron任务（mock_trading_auto.py脚本不存在，连续22天失败）<br>**清理内容**：移除 cron 任务 `35 9 * * 1-5 mock_trading_auto.py`<br>**决策依据**：REQ-002截止06-11 18:00已过，小树未响应；功能长期失败占用定时任务资源<br>**后续**：如需恢复模拟盘功能，需重新开发脚本并配置cron | ✅ 已闭环 |

|| 2026-06-11 | [ISSUE-020](issues/ISSUE-020.md) | TaskQueue.process_file()逻辑错误导致队列卡死 | 原逻辑：所有渠道失败→保留文件，所有渠道成功→归档；导致队列文件全部失败时不归档、全部成功才归档，与实际行为不符 | ✅ 小马修复：commit 3ac3e104，task_queue.py第68-82行逻辑改为"至少一个渠道成功→归档，全部失败→保留"，避免队列卡死 | ✅ 已修复 |

|| 2026-06-09 | [ISSUE-011](issues/ISSUE-011.md) | 定时任务代码拉取与合并转小树 | ⚠️ 影子ISSUE：原[ISSUE-011](issues/ISSUE-011.md)已于2026-06-07关闭（理解偏差），此条系06-09重复登记的影子ISSUE | 🚧 进行中<br>**2026-06-16 小龙核实**：原问题已关闭，无后续动作；本条同步关闭 | ✅ 已关闭（2026-06-28 小龙修正状态列） |

---

