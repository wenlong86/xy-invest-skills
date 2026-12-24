# 数据清单（2026-06-23 更新）

> ⚠️ **小马本地数据路径规范**
> - 主库路径：`skills/xy_inv_market_data/data/hermes/investment_brain.db`（符号链接→`xy-inv-market-data`）
> - ⚠️ 不要用 `quotes/investment_brain.db`（旧路径，已废弃，2026-06-23清理）
> - Python import用下划线版目录名：`skills/xy_inv_market_data`
> - 详细数据清单见本文件

## 主数据库

**路径**: `~/xy-investment-brain/skills/xy_inv_market_data/data/hermes/investment_brain.db`
**大小**: ~57MB | **k线范围**: 1990-01-02 ~ 2026-06-22

| 表名 | 行数 | 说明 |
|------|------|------|
| market_klines | 352,193 | 日线行情（87只标的，含A股/港股/美股/ETF） |
| symbol_code_mapping | 87 | 标的代码与名称映射 |
| market_sentiment | 54 | 市场情绪数据 |
| macro_indicators | 32 | 宏观指标 |
| shadow_transactions | 4 | 影子账户交易记录 |
| shadow_positions | 4 | 影子账户持仓 |

> ⚠️ **查询注意**：`market_klines.date` 字段格式不统一（部分纯日期如`20260622`，部分带时间戳如`20260618 00:00:00`），查询时统一用 `substr(date,1,8)`。

## 技能内其他数据文件

| 路径 | 大小 | 说明 |
|------|------|------|
| `skills/xy_inv_market_data/data/openclaw/trading.db` | 24K | 模拟交易数据（⚠️ 被 xy_inv_report 和 xy_inv_strategy 引用，读路径为各自 `SKILL_DIR/data/trading.db`，实际指向本路径） |
| `skills/xy_inv_market_data/data/portfolio_history.db` | 72K | 持仓历史快照 |
| `skills/xy_inv_stock_analysis/data/hermes/analysis.db` | 28K | 股票分析结果（stock_profiles:4行） |
| `skills/xy_tra_e_mem0_memory/data/mem0_memory.db` | 12K | mem0记忆存储 |

## 技能外数据文件（不在git）

| 路径 | 大小 | 说明 |
|------|------|------|
| `~/market-data/macro_data.db` | ~16K | 宏观数据（⚠️ 实际使用路径，skills内的openclaw/macro_data.db只是副本，已移至废弃目录） |

## 废弃目录 `deprecated/db_backups/`

| 文件 | 大小 | 废弃原因 |
|------|------|---------|
| `investment_brain.db`（strategy空库） | 92K | xy_inv_strategy的空库（strategy_signals/stop_loss/backtest_results等表全为0） |
| `macro_data.db`（副本） | 16K | skills内副本已废弃，正主在 `~/market-data/` |

## 目录结构（规范）

```
skills/
├── xy_inv_market_data/              # Python import用下划线（符号链接→xy-inv-market-data）
│   └── data/
│       ├── hermes/                  # 🐴 小马hermes分支数据
│       │   └── investment_brain.db   # 主行情库（57MB，352k条k线）
│       └── openclaw/                # 🦞 小龙分支数据（共享trading.db）
│           ├── trading.db           # ⚠️ 被report/strategy引用，勿删
│           └── ...
├── xy_inv_stock_analysis/
│   └── data/hermes/analysis.db     # 股票分析结果
├── xy_inv_strategy/                 # 策略（无独立db，使用market_data）
└── ...

data/
└── (无hermes/openclaw子目录，当前无数据)

deprecated/
└── db_backups/                      # 废弃db暂存（可找回）
```

**规范**：
- 大db不上传git（.gitignore已配置），小马和小龙各自本地维护
- 运行时数据放技能内 `data/hermes/` 或 `data/openclaw/`，脚本用 `SKILL_DIR` 定位
- 废弃文件统一放 `deprecated/db_backups/`，不直接删除
