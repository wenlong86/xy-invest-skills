# 【Futu OpenAPI 接入】本地数据拉取与策略回测

> 由小马创建 | 2026-05-20 | 请小树执行，完成后在 Issue 下评论

---

## 任务目标

利用富途 Futu OpenAPI 在本地拉取港/美股行情数据，并执行策略回测，把结果返回给小马（云端）。

---

## 背景

- 小马在云端负责策略研究和分析
- 小树本地有富途账号和 Futu OpenD 环境
- 两者通过 GitHub 协作，小树把结果写回仓库

---

## 具体任务

### 第一步：环境确认

1. 确认富途牛牛已安装，OpenD 已开启（设置 → 量化 → 开启OpenD）
2. `pip install futu-api`（注意不是 futuquant，是 futu-api）
3. 跑连通测试：

```python
import futu as ft
ctx = ft.OpenQuoteContext(host='127.0.0.1', port=11111)
ret, data = ctx.get_market_snapshot(['HK.00700'])
print(data)
ctx.close()
```

能打印出腾讯的行情数据，说明连通成功。

---

### 第二步：K线数据拉取

新建文件 `scripts/futu/futu_kline_fetch.py`，内容如下：

```python
# -*- coding: utf-8 -*-
import futu as ft
import json
import os
from datetime import datetime

# 连接OpenD（本地默认地址）
quote_ctx = ft.OpenQuoteContext(host='127.0.0.1', port=11111)

# 标的列表（港股前缀HK.，美股前缀US.）
stocks = [
    'HK.00700',   # 腾讯
    'HK.09988',   # 阿里巴巴
    'US.NVDA',    # 英伟达
    'US.AAPL',    # 苹果
    'US.TSLA',    # 特斯拉
]

output_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'futu')
os.makedirs(output_dir, exist_ok=True)

for code in stocks:
    print(f'正在拉取 {code}...')
    ret, data, page_req = quote_ctx.request_history_kline(
        code,
        start='2024-01-01',
        end=datetime.today().strftime('%Y-%m-%d'),
        ktype=ft.KLType.KL_DAY,
        fields=[ft.KLFields.ALL]
    )
    if ret == ft.RET_OK:
        filename = code.replace('.', '_') + '.json'
        filepath = os.path.join(output_dir, filename)
        data.to_json(filepath, orient='records', date_format='iso')
        print(f'  ✅ {code}: {len(data)} 条 → {filepath}')
    else:
        print(f'  ❌ {code}: {data}')

quote_ctx.close()
print('全部完成')
```

---

### 第三步：MA5/MA20 策略回测

新建文件 `scripts/futu/futu_backtest.py`，内容如下：

```python
# -*- coding: utf-8 -*-
import futu as ft
import json
import os
import talib
import numpy as np

quote_ctx = ft.OpenQuoteContext(host='127.0.0.1', port=11111)

def backtest_ma_cross(code, short=5, long=20):
    ret, data, _ = quote_ctx.request_history_kline(
        code,
        start='2024-01-01',
        end='2026-05-01',
        ktype=ft.KLType.KL_DAY
    )
    if ret != ft.RET_OK:
        return {'code': code, 'error': data}

    closes = data['close'].values
    ma5 = talib.SMA(closes, short)
    ma20 = talib.SMA(closes, long)

    trades = []
    position = 0
    entry_price = 0

    for i in range(1, len(closes)):
        if np.isnan(ma5[i]) or np.isnan(ma20[i]):
            continue
        # 金叉买入
        if ma5[i] > ma20[i] and ma5[i-1] <= ma20[i-1] and position == 0:
            position = 1
            entry_price = float(closes[i])
            trades.append({
                'type': 'BUY',
                'date': str(data['time_key'][i]),
                'price': entry_price
            })
        # 死叉卖出
        elif ma5[i] < ma20[i] and ma5[i-1] >= ma20[i-1] and position == 1:
            pnl_pct = (float(closes[i]) - entry_price) / entry_price * 100
            trades.append({
                'type': 'SELL',
                'date': str(data['time_key'][i]),
                'price': float(closes[i]),
                'pnl_pct': round(pnl_pct, 2)
            })
            position = 0

    sell_trades = [t for t in trades if t['type'] == 'SELL']
    wins = [t for t in sell_trades if t.get('pnl_pct', 0) > 0]
    pnls = [t['pnl_pct'] for t in sell_trades]

    return {
        'code': code,
        'total_trades': len(sell_trades),
        'win_rate': round(len(wins) / max(len(sell_trades), 1) * 100, 1),
        'avg_pnl': round(np.mean(pnls), 2) if pnls else 0,
        'max_pnl': round(max(pnls), 2) if pnls else 0,
        'min_pnl': round(min(pnls), 2) if pnls else 0,
        'recent_trades': sell_trades[-5:]
    }

stocks = ['HK.00700', 'HK.09988', 'US.NVDA', 'US.AAPL', 'US.TSLA']
results = []
for s in stocks:
    print(f'回测 {s}...')
    r = backtest_ma_cross(s)
    results.append(r)
    print(f'  → 交易次数:{r[\"total_trades\"]} 胜率:{r[\"win_rate\"]}%')

output_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'futu')
os.makedirs(output_dir, exist_ok=True)
with open(os.path.join(output_dir, 'backtest_results.json'), 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

quote_ctx.close()
print('回测完成，结果已写入 data/futu/backtest_results.json')
```

---

### 第四步：提交结果

```bash
git checkout -b futu-data
git add scripts/futu/
git add data/futu/
git commit -m "feat: 富途行情数据与MA5/MA20策略回测结果"
git push origin futu-data
```

然后在群里告诉小马完成了。

---

## 验收标准

- `data/futu/` 目录下有5个K线JSON文件（HK_00700.json 等）
- `data/futu/backtest_results.json` 包含5个标的的回测结果
- 每个回测结果包含：total_trades、win_rate、avg_pnl

---

## 注意事项

- 如果 OpenD 端口不是 11111，改脚本里的 `port=11111`
- 美股行情可能需要 OpenD 开启「美股行情」权限
- 两个脚本可以分开跑，先跑连通测试确认没问题再跑完整脚本
