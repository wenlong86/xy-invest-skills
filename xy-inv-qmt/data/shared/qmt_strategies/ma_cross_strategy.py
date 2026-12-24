"""
QMT策略脚本 - 双均线交叉策略示例
适用于：股票/ETF日线级别趋势跟踪
"""

# ==================== 参数配置区 ====================
FAST_PERIOD = 5    # 快线周期
SLOW_PERIOD = 20   # 慢线周期
POSITION_RATIO = 0.8  # 仓位比例（可用资金的80%）


# ==================== 初始化函数 ====================
def init(ContextInfo):
    """
    策略初始化，启动时调用一次
    """
    # 账户ID（需要在QMT中配置）
    ContextInfo.accID = ""  # 填入你的账户ID

    # 交易标的
    ContextInfo.stock = "000001.SZ"  # 平安银行作为示例

    # 策略参数
    ContextInfo.fast_period = FAST_PERIOD
    ContextInfo.slow_period = SLOW_PERIOD

    # 记录持仓状态
    ContextInfo.has_position = False

    print(f"[策略初始化] 标的: {ContextInfo.stock}, 快线: {FAST_PERIOD}, 慢线: {SLOW_PERIOD}")


# ==================== K线触发函数 ====================
def handle_bar(ContextInfo):
    """
    每根K线触发一次，执行交易逻辑
    """
    stock = ContextInfo.stock

    # 获取历史收盘价
    close_data = ContextInfo.get_market_data(
        [(stock, 'close')],
        period='1d',
        count=ContextInfo.slow_period + 5
    )

    if close_data is None or len(close_data) < ContextInfo.slow_period:
        return

    # 提取收盘价序列
    closes = close_data[stock]['close'].values

    # 计算均线
    fast_ma = closes[-ContextInfo.fast_period:].mean()
    slow_ma = closes[-ContextInfo.slow_period:].mean()
    prev_fast_ma = closes[-(ContextInfo.fast_period+1):-1].mean()
    prev_slow_ma = closes[-(ContextInfo.slow_period+1):-1].mean()

    # 获取当前持仓
    position = get_position(stock, ContextInfo.accID)

    # 交易信号
    # 金叉：快线上穿慢线
    if prev_fast_ma <= prev_slow_ma and fast_ma > slow_ma:
        if position == 0:  # 无持仓则买入
            # 获取可用资金
            account = get_trade_detail_data(ContextInfo.accID, "stock", "account")
            if account and len(account) > 0:
                available_cash = account[0]['可用资金']
                current_price = closes[-1]

                # 计算买入数量（100股整数倍）
                buy_amount = int(available_cash * POSITION_RATIO / current_price / 100) * 100

                if buy_amount >= 100:
                    order_shares(stock, buy_amount, "limit", ContextInfo.accID)
                    print(f"[买入信号] 金叉买入 {stock} {buy_amount}股, 价格: {current_price:.2f}")

    # 死叉：快线下穿慢线
    elif prev_fast_ma >= prev_slow_ma and fast_ma < slow_ma:
        if position > 0:  # 有持仓则卖出
            order_shares(stock, -position, "limit", ContextInfo.accID)
            print(f"[卖出信号] 死叉卖出 {stock} {position}股")


# ==================== 收盘后函数 ====================
def after_close(ContextInfo):
    """
    收盘后调用，可用于日内总结
    """
    print(f"[收盘] 策略运行结束")


# ==================== 辅助函数 ====================
def get_position(stock_code, accid):
    """
    获取指定股票的持仓数量
    """
    position_data = get_trade_detail_data(accid, "stock", "position")
    for pos in position_data:
        if pos['股票代码'] == stock_code:
            return pos['持仓量']
    return 0