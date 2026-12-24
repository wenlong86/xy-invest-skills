# QMT策略脚本目录

存放迅投QMT量化交易终端的策略脚本。

## 使用方法

1. 在本目录下选择或创建策略文件
2. 打开QMT客户端 → 策略交易 → 新建策略
3. 将策略代码复制到QMT编辑器中
4. 配置账户ID、交易标的等参数
5. 回测验证后运行实盘

## 策略文件说明

| 文件 | 说明 |
|------|------|
| ma_cross_strategy.py | 双均线交叉策略示例 |

## QMT常用API速查

```python
# 下单
order_shares(code, amount, style, accid)  # amount正数买入，负数卖出

# 获取行情
ContextInfo.get_market_data([(code, 'close')], period='1d', count=100)

# 获取持仓
get_trade_detail_data(accid, "stock", "position")

# 获取账户资金
get_trade_detail_data(accid, "stock", "account")
```

## 注意事项

- 股票代码格式：`000001.SZ`（深圳）、`600000.SH`（上海）
- 买入数量必须是100的整数倍
- style参数：`limit`限价单、`market`市价单