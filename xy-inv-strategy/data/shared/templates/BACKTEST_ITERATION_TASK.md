# 【三个策略回测任务】MA(20,60) 策略迭代对比

> 由小马创建 | 2026-05-22 | 请小树依次执行，完成后 push 结果

---

## 任务目标

对小树本地的 `futu_cache_full.db` 中全部75只自选股，执行三个策略变体的全量历史回测，输出对比分析。

---

## 三个策略

| 目录 | 策略名 | 核心差异 |
|------|--------|---------|
| `ma_trend_cross_no_stop/` | 无止损版 | 只用死叉退出，不设止损 |
| `ma_trend_cross_wide_stop_15pct/` | 宽止损15%版 | 止损15%，死叉退出 |
| `ma_trend_cross_atr_filter/` | ATR市场过滤版 | ATR>2%不开新仓，5%止损 |

---

## 执行步骤

### 方式一：依次跑三个策略

```bash
cd ~/xy-investment-brain
git pull origin hermes

# 策略1：无止损版
python3 strategy_rules/ma_trend_cross_no_stop/strategy.py

# 策略2：宽止损15%
python3 strategy_rules/ma_trend_cross_wide_stop_15pct/strategy.py

# 策略3：ATR过滤版
python3 strategy_rules/ma_trend_cross_atr_filter/strategy.py
```

### 方式二：写一个批量脚本一次跑完（推荐）

新建 `scripts/futu/futu_backtest_batch.py`：

```python
#!/usr/bin/env python3
"""批量回测三个策略"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

strategies = [
    ('strategy_rules/ma_trend_cross_no_stop/strategy.py',          '无止损版'),
    ('strategy_rules/ma_trend_cross_wide_stop_15pct/strategy.py', '宽止损15%'),
    ('strategy_rules/ma_trend_cross_atr_filter/strategy.py',       'ATR过滤版'),
]

for path, name in strategies:
    print(f"\n{'='*60}")
    print(f"  跑策略: {name}")
    print('='*60)
    os.system(f'python3 {path}')
```

---

## 数据来源

```
futu_local/cache/futu_cache_full.db
```

标的列表（75只）：`from futu_local.sync_all_my_codes import MY_CODES`

表结构：
```sql
SELECT trade_date, open, high, low, close, volume
FROM futu_klines
WHERE code=? AND ktype='K_DAY'
ORDER BY trade_date ASC
```

---

## 验收标准

每个策略目录下必须生成：
1. `results/summary.json` — 各标的汇总统计
2. `results/detailed_trades.csv` — 逐笔交易明细

---

## 提交方式

```bash
git checkout -b backtest-iteration
git add strategy_rules/ma_trend_cross_no_stop/results/
git add strategy_rules/ma_trend_cross_wide_stop_15pct/results/
git add strategy_rules/ma_trend_cross_atr_filter/results/
git commit -m "feat: 三个策略迭代回测结果 - 无止损/宽止损/ATR过滤"
git push origin backtest-iteration
```

完成后告知小马。
