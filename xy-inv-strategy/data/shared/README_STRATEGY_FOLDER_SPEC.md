# 策略目录规范 Specification

## 为什么要统一目录结构？

解决以下痛点：
1. ❌ 策略脚本、结果文件散落各处，找不到对应关系
2. ❌ 没有地方记录参数，别人复现要问半天
3. ❌ 时间一长，连自己都忘了当时的结论

---

## 📁 强制统一目录结构（以后所有策略必须遵守）

```
strategy_rules/
└── {策略标识名}/                    # 命名规则：策略名_关键参数
    ├── strategy.py                   # 策略回测脚本/逻辑实现 【必选】
    ├── config.json                   # 参数配置文件 【必选】
    ├── README.md                     # 策略说明/结果概览 【强烈推荐】
    ├── __init__.py                   # 包导入需要（可选，用于import）
    └── results/                      # 本策略专属结果输出目录 【必选】
        ├── summary.json              # 各标的汇总统计指标
        ├── detailed_trades.csv       # 逐笔交易明细（推荐文件名）
        ├── {其他你想要的格式}.xlsx   # 自由加
        └── analysis/                 # 分析子目录（可选）
            ├── some_plots.png
            └── overfit_test.json
```

---

## 🎯 策略标识名命名参考

清晰为主，能快速看懂：

| 示例 | 说明 |
|------|------|
| `ma_trend_cross_20_60` | MA均线交叉，参数20和60 |
| `golden_cross_5_20_stop3` | 金叉策略，5/20日线，止损3% |
| `rsi_14_over70_below30` | RSI14，超买70/超卖30 |
| `bollinger_bands_20_std2` | 布林带，周期20，标准差2 |

---

## 📋 config.json 最小模板

保证别人拿到就能复现：

```json
{
  "strategy_name": "策略中文全名",
  "strategy_key": "ma_trend_cross_20_60",
  "params": {
    "short_period": 20,
    "long_period": 60,
    "stop_loss_pct": 0.05
  },
  "data_source": "futu_cache_full.db",
  "universe": "75只自选股 / 22只港股 / 6大ETF",
  "backtest_range": "2015-01-01至2026-05-22",
  "created_at": "2026-05-22",
  "author": "小树/小马/向阳"
}
```

---

## 🚀 快速开始模板

下一个策略直接复制这个结构：

```bash
mkdir -p strategy_rules/your_strategy_name/results
touch strategy_rules/your_strategy_name/strategy.py
touch strategy_rules/your_strategy_name/config.json
touch strategy_rules/your_strategy_name/README.md
```

然后脚本里输出文件路径统一写 `./strategy_rules/your_strategy_name/results/...`

---

## ✅ 已按规范整理的第一个策略（参考样例）

```
strategy_rules/ma_trend_cross_20_60/
├── strategy.py          # 回测脚本
├── config.json          # 参数：20/60/20/5%止损
├── README.md            # 概览
└── results/
    ├── summary.json     # 22只标的统计
    └── detailed_trades.csv  # 1945笔交易明细
```

以后我们75只、100只、全市场的策略结果，再也不会乱了！
