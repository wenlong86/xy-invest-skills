## 🆕 ISSUE-027（2026-06-16 02:26 小龙登记）

**问题**：数据采集DB文件 `data/openclaw/investment_brain.db` 缺失，日报无法读取市场数据

| 维度 | 详情 |
|------|------|
| 现象 | 日报 cron 在跑，但报错 `unable to open database file` |
| 根因（来自小马 06-16 00:36 沉淀） | DB 文件不存在，日报无法读取市场数据 |
| 小马已验证 | `hermes cron list` 显示 06-15 09:13 cron 实际有执行（**推翻了"日报停6天"错误结论**） |
| 关键教训 | 跑了 cron ≠ 任务成功；要看 DB 是否真的有数据 |
| 责任分工 | 小龙：排查数据采集脚本是否真正写入DB；小马：日报侧已沉淀 |
| 优先级 | 🚧 进行中（小龙负责） |
| 截止 | 06-17 18:00 |

**数据流验证清单**：
- [ ] 采集脚本是否调用了 `data/openclaw/investment_brain.db` 路径？
- [ ] 写入路径是否受 `path_config.py` 身份标记影响（小龙/小马分支）？
- [ ] DB 目录是否存在？SQLite 是否有写权限？
- [ ] 最近一次成功写入是何时？数据量多少？

**阻塞可能性**：
- DB 路径配置硬编码（已发现 ISSUE-025 report_engine 路径问题，类似模式）
- 采集脚本从未真正运行成功（连续空跑）
- 路径配置在 hermes/openclaw 分裂时被错配

---

### 📌 2026-06-16 06:20 进度更新（第9轮·小龙核实）

| 验证项 | 实测结果 | 结论 |
|--------|----------|------|
| DB文件实际位置 | `skills/xy-inv-market-data/data/openclaw/investment_brain.db` (48MB) | ✅ 存在 |
| DB 软链 | `xy-inv-tools/data/openclaw/investment_brain.db → xy-inv-market-data/data/openclaw/investment_brain.db` | ✅ 已统一 |
| path_config.py 解析 | `DATA_PATH = .../xy-inv-tools/data/openclaw`，DB路径拼接OK | ✅ 路径正确 |
| 最近一次写入 | macro_indicators: 2026-06-16 06:04:05（M2/PPI/CPI）；market_klines: 2026-06-15 收盘数据 | ✅ 采集正常 |
| 表行数 | market_klines 282k行 / shadow_transactions 4行 / shadow_positions 4行 | ✅ 数据真实 |
| ISSUE-025 关系 | 报告引擎路径问题（report_engine）已修复，DB本身上次提报时"缺失"的状态已恢复 | 与 ISSUE-025 是同系统性问题但分头闭环 |

**本轮处理**：
1. ✅ ISSUE-027 关闭——DB实际正常工作，不是"缺失"状态
2. ✅ 写明"采集脚本实际写入路径"经验：path_config.py → xy-inv-tools/data/openclaw（软链指向 market-data）
3. ✅ 更新日志：06:20本轮 207608ms≈3.5分钟成功（cron OK）

**经验教训（沉淀）**：
- DB 缺失/路径错配问题，必须"实地验证"——`os.path.exists()` + `sqlite3` 表查询，不能只信跟踪器
- 软链统一是 xy-inv-tools 的好事：跨子技能数据访问通过软链收敛
- 静默失败排查要从源头追：cron跑 ≠ 任务成功，DB 表里有数据才算


