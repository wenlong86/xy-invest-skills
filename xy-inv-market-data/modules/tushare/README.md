# Tushare 数据接入模块

向阳投资大脑 - Tushare Pro 数据源封装

## 模块结构

```
modules/tushare/
├── __init__.py              # 模块初始化
├── client.py                # Tushare API 客户端
├── moneyflow_analyzer.py    # 资金流向分析器
├── valuation_scanner.py     # 估值扫描器
├── top_list_monitor.py      # 龙虎榜监控器
└── README.md                # 本文件
```

## 快速开始

```python
from modules.tushare import (
    TushareClient,
    MoneyFlowAnalyzer,
    ValuationScanner,
    TopListMonitor
)

# 初始化客户端
client = TushareClient()

# 资金流向分析
analyzer = MoneyFlowAnalyzer(client)
result = analyzer.analyze_stock('000001.SZ')

# 估值扫描
scanner = ValuationScanner(client)
market = scanner.scan_market()

# 龙虎榜监控
monitor = TopListMonitor(client)
summary = monitor.get_daily_summary()
```

## 环境要求

- Python >= 3.8
- tushare >= 1.2.10
- pandas >= 1.3.0
- numpy >= 1.20.0

## 配置

设置环境变量：
```bash
export TUSHARE_TOKEN="your_token_here"
```

或在代码中传入：
```python
client = TushareClient(token="your_token")
```

## 功能详解

### 1. TushareClient

API 客户端，封装所有 Tushare 接口调用。

**主要方法：**
- `get_moneyflow()` - 资金流向
- `get_daily_basic()` - 每日估值指标
- `get_top_list()` - 龙虎榜
- `get_top_inst()` - 龙虎榜机构明细
- `get_margin()` - 融资融券
- `get_dividend()` - 分红数据

### 2. MoneyFlowAnalyzer

资金流向分析器，计算主力/散户资金动向。

**核心功能：**
- 单只股票资金流向分析
- 市场情绪指数计算
- 持仓资金流向监控
- 资金异动预警

### 3. ValuationScanner

估值扫描器，全市场估值分析。

**核心功能：**
- 市场估值扫描（PE/PB/股息率）
- 持仓估值健康度评估
- 行业估值对比
- 高估/低估预警

### 4. TopListMonitor

龙虎榜监控器，追踪游资/机构动向。

**核心功能：**
- 每日龙虎榜摘要
- 机构席位追踪
- 游资动向分析
- 模式识别（机构接力/游资接力/分歧）

## 积分要求

| 功能 | 接口 | 最低积分 |
|------|------|---------|
| 资金流向 | moneyflow | 2000 |
| 每日估值 | daily_basic | 2000 |
| 龙虎榜 | top_list | 3000 |
| 融资融券 | margin | 2000 |
| 分红数据 | dividend | 2000 |

## 文档

- [快速开始指南](../../deprecated/docs/TUSHARE_QUICKSTART.md)
- [接入分析](../../deprecated/docs/TUSHARE_INTEGRATION_ANALYSIS.md)
- [配置说明](../../config/tushare_config.yaml)

## 测试

```bash
# 测试客户端
python modules/tushare/client.py

# 测试资金流向分析
python modules/tushare/moneyflow_analyzer.py

# 测试估值扫描
python modules/tushare/valuation_scanner.py

# 测试龙虎榜监控
python modules/tushare/top_list_monitor.py
```

## 许可证

与向阳投资大脑主项目保持一致。
