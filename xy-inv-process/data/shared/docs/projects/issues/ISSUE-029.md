## 🆕 ISSUE-029（2026-06-16 18:31 小龙登记·市场情绪数据缺失）

**问题**：港股A股市场情绪数据连续2天全部为0/缺失

| 检查项 | 详情 |
|--------|------|
| 报告引擎读 `market_sentiment` 表 | ✅ 表存在（10行数据） |
| 表中字段 | id/date/market/indicator/value/unit/granularity/source/fetch_time/status/note/created_at |
| 表中实际数据 | **只有"指数收盘价/涨跌幅"**（dji_close/ixic_close/hsi_close等） |
| 报告需要但读取为0 | **涨跌比、成交额、涨跌停数、上涨家数、下降家数** |
| 影响报告 | 晚报18:10显示"涨跌比0:0、成交额缺失、涨跌停0/0"；连续2天 |

**根因**：
1. `market_sentiment` 表结构设计**只覆盖了指数行情**，未覆盖市场情绪指标
2. `fetch_sentiment_data_unified.py` 未实现这些字段的采集逻辑（待确认）
3. 报告引擎读取这些字段时返回默认值0/None，导致报告静默失真（和06-13日报失真教训同类问题）

**修复方案**：
1. 短期：在报告中标注"市场情绪数据待修复"，避免误导
2. 中期：扩展`market_sentiment`表结构 + `fetch_sentiment_data_unified.py`增加采集逻辑
3. 长期：参考成熟数据源（AKShare `stock_market_activity_legu` 接口）

**负责人**：小龙（数据源探索）
**截止**：06-17 18:00

**与历史问题关系**：同类问题06-13已发生过（小马沉淀教训），属于反复出现的系统性问题


---

