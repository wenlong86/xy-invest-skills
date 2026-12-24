"""
向阳投资大脑 — 多市场交易日历
支持A股、港股、美股三个市场的交易日判断
"""

from datetime import datetime, date
from typing import List, Tuple, Dict

# 市场标识
MARKET_ASHARE = "ashare"  # A股
MARKET_HK = "hk"         # 港股
MARKET_US = "us"         # 美股

# 2026年A股法定节假日
ASHARE_HOLIDAYS_2026 = [
    # 元旦
    (2026, 1, 1), (2026, 1, 2), (2026, 1, 3),
    # 春节
    (2026, 2, 17), (2026, 2, 18), (2026, 2, 19), (2026, 2, 20),
    (2026, 2, 21), (2026, 2, 22), (2026, 2, 23), (2026, 2, 24),
    # 清明节
    (2026, 4, 4), (2026, 4, 5), (2026, 4, 6),
    # 劳动节
    (2026, 5, 1), (2026, 5, 2), (2026, 5, 3), (2026, 5, 4), (2026, 5, 5),
    # 端午节
    (2026, 6, 19), (2026, 6, 20), (2026, 6, 21),
    # 中秋节
    (2026, 9, 15), (2026, 9, 16), (2026, 9, 17),
    # 国庆节
    (2026, 10, 1), (2026, 10, 2), (2026, 10, 3), (2026, 10, 4),
    (2026, 10, 5), (2026, 10, 6), (2026, 10, 7),
]

# A股补班日（周末上班）
ASHARE_WORKDAYS_2026 = [
    # 劳动节调休
    (2026, 4, 26),  # 周日上班
    (2026, 5, 9),   # 周六上班
    # 国庆节调休
    (2026, 9, 28),  # 周日上班
    (2026, 10, 11), # 周六上班
]

# 2026年港股法定节假日
HK_HOLIDAYS_2026 = [
    # 元旦
    (2026, 1, 1),
    # 农历新年
    (2026, 2, 17), (2026, 2, 18), (2026, 2, 19), (2026, 2, 20),
    # 清明节
    (2026, 4, 4), (2026, 4, 5),
    # 耶稣受难节
    (2026, 4, 2),
    # 劳动节
    (2026, 5, 1),
    # 佛诞
    (2026, 5, 2),
    # 端午节
    (2026, 6, 22),
    # 香港回归纪念日
    (2026, 7, 1),
    # 中秋节翌日
    (2026, 9, 18),
    # 国庆节
    (2026, 10, 1),
    # 重阳节
    (2026, 10, 25),
    # 圣诞节
    (2026, 12, 25), (2026, 12, 26),
]

# 港股补班日（周末上班）- 港股通常没有补班日，周末就是休市

# 2026年美股法定节假日
US_HOLIDAYS_2026 = [
    # 元旦
    (2026, 1, 1),
    # 马丁·路德·金纪念日
    (2026, 1, 19),
    # 总统日
    (2026, 2, 16),
    # 耶稣受难日
    (2026, 4, 3),
    # 阵亡将士纪念日
    (2026, 5, 25),
    # 独立日
    (2026, 7, 3), (2026, 7, 4),  # 7月4日是周六，提前到周五
    # 劳动节
    (2026, 9, 7),
    # 感恩节
    (2026, 11, 26),
    # 圣诞节
    (2026, 12, 25),
]

# 美股补班日 - 美股没有补班日


def is_trading_day(check_date: date = None, market: str = MARKET_ASHARE) -> Tuple[bool, str]:
    """
    判断是否为交易日
    
    Args:
        check_date: 要检查的日期，默认为今天
        market: 市场标识（ashare, hk, us）
    
    Returns:
        (is_trading, reason): (是否为交易日, 原因说明)
    """
    if check_date is None:
        check_date = date.today()
    
    if market == MARKET_ASHARE:
        return _is_ashare_trading_day(check_date)
    elif market == MARKET_HK:
        return _is_hk_trading_day(check_date)
    elif market == MARKET_US:
        return _is_us_trading_day(check_date)
    else:
        raise ValueError(f"未知市场: {market}")


def _is_ashare_trading_day(check_date: date) -> Tuple[bool, str]:
    """判断A股是否为交易日"""
    # 检查是否为法定节假日
    if (check_date.year, check_date.month, check_date.day) in ASHARE_HOLIDAYS_2026:
        holiday_name = _get_ashare_holiday_name(check_date)
        return False, f"休市（{holiday_name}）"
    
    # 检查是否为补班日
    if (check_date.year, check_date.month, check_date.day) in ASHARE_WORKDAYS_2026:
        return True, "交易日（调休上班）"
    
    # 检查是否为周末
    weekday = check_date.weekday()
    if weekday == 5:  # 周六
        return False, "休市（周六）"
    elif weekday == 6:  # 周日
        return False, "休市（周日）"
    
    # 工作日
    return True, "交易日"


def _is_hk_trading_day(check_date: date) -> Tuple[bool, str]:
    """判断港股是否为交易日"""
    # 检查是否为法定节假日
    if (check_date.year, check_date.month, check_date.day) in HK_HOLIDAYS_2026:
        holiday_name = _get_hk_holiday_name(check_date)
        return False, f"休市（{holiday_name}）"
    
    # 检查是否为周末
    weekday = check_date.weekday()
    if weekday == 5:  # 周六
        return False, "休市（周六）"
    elif weekday == 6:  # 周日
        return False, "休市（周日）"
    
    # 工作日
    return True, "交易日"


def _is_us_trading_day(check_date: date) -> Tuple[bool, str]:
    """判断美股是否为交易日"""
    # 检查是否为法定节假日
    if (check_date.year, check_date.month, check_date.day) in US_HOLIDAYS_2026:
        holiday_name = _get_us_holiday_name(check_date)
        return False, f"休市（{holiday_name}）"
    
    # 检查是否为周末
    weekday = check_date.weekday()
    if weekday == 5:  # 周六
        return False, "休市（周六）"
    elif weekday == 6:  # 周日
        return False, "休市（周日）"
    
    # 工作日
    return True, "交易日"


def _get_ashare_holiday_name(check_date: date) -> str:
    """获取A股节假日名称"""
    month, day = check_date.month, check_date.day
    
    if month == 1 and 1 <= day <= 3:
        return "元旦"
    elif month == 2 and 17 <= day <= 24:
        return "春节"
    elif month == 4 and 4 <= day <= 6:
        return "清明节"
    elif month == 5 and 1 <= day <= 5:
        return "劳动节"
    elif month == 6 and 19 <= day <= 21:
        return "端午节"
    elif month == 9 and 15 <= day <= 17:
        return "中秋节"
    elif month == 10 and 1 <= day <= 7:
        return "国庆节"
    else:
        return "法定节假日"


def _get_hk_holiday_name(check_date: date) -> str:
    """获取港股节假日名称"""
    month, day = check_date.month, check_date.day
    
    if month == 1 and day == 1:
        return "元旦"
    elif month == 2 and 17 <= day <= 20:
        return "农历新年"
    elif month == 4 and 2 <= day <= 5:
        return "清明节/耶稣受难节"
    elif month == 5 and 1 <= day <= 2:
        return "劳动节/佛诞"
    elif month == 6 and day == 22:
        return "端午节"
    elif month == 7 and day == 1:
        return "香港回归纪念日"
    elif month == 9 and day == 18:
        return "中秋节翌日"
    elif month == 10 and day == 1:
        return "国庆节"
    elif month == 10 and day == 25:
        return "重阳节"
    elif month == 12 and 25 <= day <= 26:
        return "圣诞节"
    else:
        return "法定节假日"


def _get_us_holiday_name(check_date: date) -> str:
    """获取美股节假日名称"""
    month, day = check_date.month, check_date.day
    
    if month == 1 and day == 1:
        return "元旦"
    elif month == 1 and day == 19:
        return "马丁·路德·金纪念日"
    elif month == 2 and day == 16:
        return "总统日"
    elif month == 4 and day == 3:
        return "耶稣受难日"
    elif month == 5 and day == 25:
        return "阵亡将士纪念日"
    elif month == 7 and 3 <= day <= 4:
        return "独立日"
    elif month == 9 and day == 7:
        return "劳动节"
    elif month == 11 and day == 26:
        return "感恩节"
    elif month == 12 and day == 25:
        return "圣诞节"
    else:
        return "法定节假日"


def get_trading_markets(check_date: date = None) -> Dict[str, Tuple[bool, str]]:
    """
    获取所有市场的交易状态
    
    Args:
        check_date: 要检查的日期，默认为今天
    
    Returns:
        {市场: (是否为交易日, 原因说明)}
    """
    if check_date is None:
        check_date = date.today()
    
    return {
        MARKET_ASHARE: is_trading_day(check_date, MARKET_ASHARE),
        MARKET_HK: is_trading_day(check_date, MARKET_HK),
        MARKET_US: is_trading_day(check_date, MARKET_US),
    }


def should_update_data(market: str, check_date: date = None) -> Tuple[bool, str]:
    """
    判断是否应该更新数据
    
    Args:
        market: 市场标识
        check_date: 要检查的日期，默认为今天
    
    Returns:
        (should_update, reason): (是否应该更新, 原因说明)
    """
    is_trading, reason = is_trading_day(check_date, market)
    
    if not is_trading:
        return False, reason
    
    return True, reason


def should_send_report(check_date: date = None) -> Tuple[bool, str, List[str]]:
    """
    判断是否应该发送报告
    
    Args:
        check_date: 要检查的日期，默认为今天
    
    Returns:
        (should_send, reason, trading_markets): (是否应该发送, 原因说明, 交易中的市场列表)
    """
    if check_date is None:
        check_date = date.today()
    
    trading_status = get_trading_markets(check_date)
    
    # 找出交易中的市场
    trading_markets = [
        market for market, (is_trading, _) in trading_status.items()
        if is_trading
    ]
    
    # 如果至少有一个市场在交易，就应该发送报告
    if trading_markets:
        market_names = {
            MARKET_ASHARE: "A股",
            MARKET_HK: "港股",
            MARKET_US: "美股"
        }
        trading_names = [market_names[m] for m in trading_markets]
        return True, f"交易日（{'+'.join(trading_names)}）", trading_markets
    else:
        # 所有市场都休市
        reasons = [reason for _, (_, reason) in trading_status.items()]
        return False, f"全市场休市", []


if __name__ == "__main__":
    # 测试
    today = date.today()
    
    print(f"今天: {today}")
    print()
    
    # 测试各市场
    for market, name in [(MARKET_ASHARE, "A股"), (MARKET_HK, "港股"), (MARKET_US, "美股")]:
        is_trading, reason = is_trading_day(today, market)
        print(f"{name}: {reason}")
    
    print()
    
    # 测试报告发送
    should_send, reason, trading_markets = should_send_report()
    print(f"是否应该发送报告: {should_send}")
    print(f"原因: {reason}")
    print(f"交易中的市场: {trading_markets}")
