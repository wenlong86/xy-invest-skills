# 数据抓取模块 - 统一管理

**创建时间**: 2026-05-04 22:56

---

## 📋 模块说明

本模块统一管理所有数据抓取相关的代码，包括：
- A股数据抓取
- 港股数据抓取
- 美股数据抓取
- 数据源管理和切换
- 数据验证和质量检查

---

## ✅ 验证通过的数据源

### A股数据源

| 数据源 | 接口 | 数据类型 | 状态 | 推荐度 |
|--------|------|---------|------|--------|
| AKShare ETF | `ak.fund_etf_hist_sina` | ETF历史 | ✅ 稳定 | ⭐⭐⭐ 主用 |
| AKShare 股票 | `ak.stock_zh_a_hist` | 股票历史 | ✅ 稳定 | ⭐⭐⭐ 主用 |
| 新浪财经 | `requests.get(sina_url)` | 实时行情 | ✅ 稳定 | ⭐⭐ 备用 |
| 东方财富 | `ak.stock_zh_a_hist` | 历史数据 | ✅ 稳定 | ⭐⭐ 备用 |

### 港股数据源

| 数据源 | 接口 | 数据类型 | 状态 | 推荐度 |
|--------|------|---------|------|--------|
| 腾讯财经港股 | `requests.get(tencent_hk_url)` | 历史+实时 | ✅ 稳定 | ⭐⭐⭐ 主用 |
| AKShare港股 | `ak.stock_hk_hist` | 历史数据 | ⚠️ 部分可用 | ⭐⭐ 备用 |

### 美股数据源

| 数据源 | 接口 | 数据类型 | 状态 | 推荐度 |
|--------|------|---------|------|--------|
| AKShare美股 | `ak.stock_us_daily` | 历史日线 | ✅ 稳定 | ⭐⭐⭐ 主用 |
| Alpha Vantage | `alphavantage API` | 历史20+年 | ✅ 稳定 | ⭐⭐⭐ 主用 |
| 腾讯财经美股 | `tencent_us_url` | 实时行情 | ✅ 稳定 | ⭐⭐ 实时 |
| 新浪财经美股 | `requests.get(sina_us_url)` | 实时行情 | ✅ 稳定 | ⭐⭐ 备用 |
| Yahoo Finance | `yfinance.Ticker` | 历史数据 | ❌ 429限流 | - 不推荐 |
| 东方财富美股 | `eastmoney_us_url` | 历史数据 | ❌ 返回空 | - 不推荐 |
| Finnhub | `finnhub API` | 历史数据 | ⚠️ 需Key | ⭐ 备用 |
| Polygon.io | `polygon API` | 历史数据 | ⚠️ 需Key | ⭐ 备用 |

---

## 📊 数据源详细说明

### A股数据源

#### 1. AKShare ETF（主用）

```python
import akshare as ak

# ETF历史数据
df = ak.fund_etf_hist_sina(symbol="159352")  # A500ETF南方

# 返回字段：date, open, close, high, low, volume
# 数据量：约800条（3年历史）
# 状态：✅ 稳定可用
```

#### 2. AKShare 股票（主用）

```python
import akshare as ak

# 股票历史数据
df = ak.stock_zh_a_hist(symbol="000001", period="daily", adjust="qfq")

# 返回字段：date, open, close, high, low, volume
# 数据量：约1250条（5年历史）
# 状态：✅ 稳定可用
```

---

### 港股数据源

#### 1. 腾讯财经港股（主用）

```python
import requests

# 港股历史数据
code = "hk00700"  # 腾讯控股
url = f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,250,qfq'

response = requests.get(url, headers={'User-Agent':'Mozilla/5.0'}, timeout=15)
data = response.json()

# 返回字段：date, open, close, high, low, volume
# 数据量：每次250条，可分批获取5年历史
# 状态：✅ 稳定可用
```

---

### 美股数据源

#### 1. AKShare美股（主用）

```python
import akshare as ak

# 美股历史数据（前复权）
df = ak.stock_us_daily(symbol='VTV', adjust='qfq')

# 返回字段：date, open, close, high, low, volume
# 数据量：2000-5600条（多年历史）
# 状态：✅ 稳定可用（用户验证通过）
```

#### 2. Alpha Vantage（主用）

```python
import requests

# 美股历史数据（20+年）
symbol = 'KWEB'
api_key = 'YOUR_API_KEY'  # 免费注册：https://www.alphavantage.co/support/#api-key
url = f'https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={symbol}&outputsize=full&apikey={api_key}'

response = requests.get(url)
data = response.json()

# 返回字段：Time Series (Daily)
# 数据量：20+年历史数据
# 状态：✅ 稳定可用（别的虾验证通过）
# 免费额度：5次/分钟，500次/天
```

#### 3. 腾讯财经美股（实时）

```python
import requests

# 美股实时行情
symbols = 'usKWEB,usAAPL,usTSLA'
url = f'https://web.sqt.gtimg.cn/q={symbols}'

response = requests.get(url)
data_text = response.content.decode('gbk')

# 返回格式：usKWEB="200~中国海外互联网ETF~KWEB.AM~28.75~..."
# 数据量：实时数据
# 状态：✅ 稳定可用（别的虾验证通过）
# 优势：无限制，速度快
```

#### 4. 新浪财经美股（备用）

```python
import akshare as ak

# 美股历史数据（前复权）
df = ak.stock_us_daily(symbol='VTV', adjust='qfq')

# 返回字段：date, open, close, high, low, volume
# 数据量：2000-5600条（多年历史）
# 状态：✅ 稳定可用（用户验证通过）
```

#### 2. 新浪财经美股（备用）

```python
import requests

# 美股实时数据
symbol = 'VTV'
url = f"https://hq.sinajs.cn/list=gb_{symbol.lower()}"
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Referer': 'https://finance.sina.com.cn'
}

response = requests.get(url, headers=headers, timeout=10)
data_text = response.text

# 解析：var hq_str_gb_vtv="名称,价格,涨跌,时间,涨跌幅,开盘,最高,最低,..."
# 数据量：1条（实时）
# 状态：✅ 稳定可用
```

---

## 🗂️ 模块文件结构

```
modules/data_fetch/
├── README.md              # 本文档
├── __init__.py           # 模块初始化
├── a_share_fetcher.py    # A股数据抓取
├── hk_fetcher.py         # 港股数据抓取
├── us_fetcher.py         # 美股数据抓取
├── data_source_manager.py # 数据源管理器
└── data_validator.py     # 数据验证器
```

---

## 🚀 使用方法

### 1. 抓取A股数据

```python
from modules.data_fetch import ASahreFetcher

fetcher = AShareFetcher()
df = fetcher.fetch_etf('159352')  # ETF
df = fetcher.fetch_stock('000001')  # 股票
```

### 2. 抓取港股数据

```python
from modules.data_fetch import HKFetcher

fetcher = HKFetcher()
df = fetcher.fetch('00700')  # 腾讯控股
```

### 3. 抓取美股数据

```python
from modules.data_fetch import USFetcher

fetcher = USFetcher()
df = fetcher.fetch('VTV')  # VTV价值股
```

---

## ⚠️ 注意事项

1. **数据源优先级**：优先使用主用接口，失败后切换到备用接口
2. **请求频率**：避免请求过快导致被限流，建议间隔2秒
3. **数据验证**：所有数据都要经过验证后再存储到数据库
4. **错误处理**：捕获异常，记录日志，不要影响其他标的数据抓取

---

## 📝 更新日志

- 2026-05-04: 创建模块，整理验证通过的数据源
- 2026-05-04: 添加AKShare美股主用接口（用户验证通过）

---

**最后更新**: 2026-05-04 22:56
