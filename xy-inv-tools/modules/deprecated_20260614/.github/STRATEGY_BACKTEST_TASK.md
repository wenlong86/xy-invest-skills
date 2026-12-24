# 【策略回测任务】MA(20,60) 趋势过滤策略

> 由小马创建 | 2026-05-22 | 请小树执行，完成后在 `.github/BACKTEST_RESULT.md` 写回结果

---

## 任务目标

对75只自选股执行 **MA(20,60) 趋势过滤策略** 全量历史回测，返回逐笔交易明细和绩效指标。

---

## 策略文件

```
strategy_rules/ma_trend_cross_strategy.py
```

策略核心逻辑：
- **买入信号**：MA20 > MA60（金叉）且近20日动量 > 0
- **卖出信号**：MA20 < MA60（死叉）或触发5%止损
- **仓位**：单笔满仓，趋势破坏清仓

---

## 数据来源

```
futu_local/cache/futu_cache_full.db
```

表结构：
```sql
CREATE TABLE futu_klines (
    code TEXT,
    trade_date TEXT,
    ktype TEXT,        -- 取 'K_DAY'
    open REAL,
    close REAL,
    high REAL,
    low REAL,
    volume INTEGER,
    turnover REAL,
    PRIMARY KEY (code, trade_date, ktype)
);
```

标的列表（75只）：见 `futu_local/sync_all_my_codes.py` 里的 `MY_CODES`

---

## 回测时间范围

- **开始**：2015-01-01（或数据最早日期）
- **结束**：2026-05-22（或最新数据日期）

---

## 执行方式

```bash
cd ~/xy-investment-brain
git pull origin hermes

# 方式A：用策略脚本自带命令行（输出到屏幕）
python3 strategy_rules/ma_trend_cross_strategy.py \
    --short 20 \
    --long 60 \
    --from 2015-01-01 \
    --to 2026-05-22 \
    --codes SH.510300 SZ.159952 HK.03900 HK.03033 US.QQQ US.SPY

# 方式B：对全部75只自选股跑回测（写一个循环脚本）
```

**方式B参考脚本**（新建 `scripts/futu/futu_backtest_all.py`）：

```python
#!/usr/bin/env python3
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from futu_local.sync_all_my_codes import MY_CODES
from strategy_rules.ma_trend_cross_strategy import MATrendStrategy
import sqlite3

DB = 'futu_local/cache/futu_cache_full.db'
OUTPUT = 'data/backtest_results_ma2060.json'

def load_klines(symbol):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
        SELECT trade_date, open, high, low, close, volume
        FROM futu_klines
        WHERE code=? AND ktype='K_DAY'
        ORDER BY trade_date ASC
    """, (symbol,))
    rows = c.fetchall()
    conn.close()
    if not rows:
        return []
    return [{'date': r[0], 'open': r[1], 'high': r[2], 'low': r[3],
             'close': r[4], 'volume': r[5]} for r in rows]

strategy = MATrendStrategy({'short_period': 20, 'long_period': 60})
results = []

for i, code in enumerate(MY_CODES, 1):
    klines = load_klines(code)
    if not klines:
        print(f"[{i}/{len(MY_CODES)}] ⚠️  无数据: {code}")
        continue
    result = strategy.backtest_single(code, klines)
    results.append(result.to_dict())
    print(f"[{i}/{len(MY_CODES)}] ✅ {code}: {result.total_trades}笔, "
          f"{result.total_return_pct:+.2f}%, 回撤{result.max_drawdown_pct:.2f}%")

os.makedirs('data', exist_ok=True)
with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump({'strategy': 'MA(20,60) Trend', 'results': results}, f,
              ensure_ascii=False, indent=2)

print(f"\n🏁 完成，结果保存: {OUTPUT}")
```

---

## 验收标准

1. `data/backtest_results_ma2060.json` 存在，包含全部75只标的（或有数据的所有标的）
2. 每个标的包含：
   - `symbol`、`total_trades`、`win_rate`、`total_return_pct`
   - `max_drawdown_pct`、`sharpe_ratio`、`profit_factor`
   - `trades` 数组：每笔交易含 entry_date/exit_date/return_pct/hold_days/reason
3. 如部分标的数据库无数据，跳过并在输出中注明

---

## 提交方式

```bash
git checkout -b backtest-ma2060
git add data/backtest_results_ma2060.json
git commit -m "feat: MA(20,60)策略回测结果 - 75只自选股"
git push origin backtest-ma2060
```

然后在群里告知小马。
