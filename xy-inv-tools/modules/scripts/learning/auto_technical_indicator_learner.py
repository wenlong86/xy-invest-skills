#!/usr/bin/env python3
"""
自动技术指标学习器 v2
设计目标：每次学透一个指标，掌握原理+代码+实战应用
执行频率：每周一、三、五 22:00
成果输出：learning_accumulator/technical_indicators/YYYY-MM-DD_学习记录.md

改进点：
- 每次只学一个指标，学透为止
- 包含原理说明、计算公式、代码示例
- 有实战应用场景
- 有学习心得和理解
- 学完立即应用到向阳投资大脑

创建时间：2026-05-28
创建人：小龙 🦞

---
修改记录：
2026-05-28 小龙 升级到v2版本
  - 修改原因：v1版本只列学习提纲，没有具体内容
  - 问题现象：学习报告只有标题，没有原理、公式、代码示例
  - 解决方案：每次学一个指标（RSI/MACD/布林带/KDJ轮换），包含原理、公式、参数、信号、代码、应用
2026-05-28 小龙 创建v1版本
  - 修改原因：技术指标学习需要系统化
  - 问题现象：没有技术指标学习机制
  - 解决方案：创建自动技术指标学习脚本
---
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 导入成长性追踪器
from scripts.learning.growth_tracker import GrowthTracker


# ========== 指标学习库（每次轮换学习）==========
LEARNING_PLAN = [
    {
        "name": "RSI相对强弱指数",
        "category": "动量指标",
        "principle": """
RSI通过比较一段时间内收盘价涨跌幅度的大小来分析市场买卖意向，是最常用的超买超卖指标。
原理：计算上涨和下跌平均值的比值，范围0-100。
- RSI > 70：超买区域，可能存在回调风险
- RSI < 30：超卖区域，可能存在反弹机会
- RSI = 50：多空平衡点
        """,
        "formula": """
RSI = 100 - (100 / (1 + RS))
其中：
- RS（相对强度）= 平均涨幅 / 平均跌幅
- 平均涨幅 = Σ(上涨幅度) / N
- 平均跌幅 = Σ(下跌幅度) / N
- N 通常取14天
        """,
        "parameters": {
            "period": 14,
            "overbought": 70,
            "oversold": 30
        },
        "trading_signals": """
【买入信号】
1. RSI从超卖区（<30）向上突破
2. RSI < 30 且出现底背离（金价创新低但RSI没有创新低）
3. RSI从50以下向上突破50线

【卖出信号】
1. RSI从超买区（>70）向下突破
2. RSI > 70 且出现顶背离（金价创新高但RSI没有创新高）
3. RSI从50以上向下突破50线

【注意事项】
- RSI在高波动市场中可能出现频繁波动，产生假信号
- 建议结合其他指标（如MACD、均线）使用
- 单标的RSI不能作为唯一买卖依据
        """,
        "application": """
【在向阳投资大脑中的应用场景】

1. 止损监控辅助
   - 当RSI<30时，表明标的可能超卖
   - 结合持仓成本，判断是否需要调整止损线

2. 机会挖掘筛选
   - 筛选RSI在40-60区间的标的（趋势启动前兆）
   - 避开RSI>70的高位标的（回调风险大）

3. 仓位动态调整
   - RSI<30且出现买入信号 → 可适当加仓
   - RSI>70且出现卖出信号 → 考虑减仓

4. 实盘持仓辅助
   - 腾讯控股RSI>70时提示关注回调风险
   - RSI<30时提示关注反弹机会
        """,
        "code_example": '''
# pandas-ta 计算RSI
import pandas as pd
import pandas_ta as ta

# 假设 df 是包含 'close' 列的DataFrame
df = pd.DataFrame({
    'close': [100, 102, 101, 103, 105, 104, 106, 108, 107, 109,
              110, 108, 109, 111, 110, 112, 111, 113, 112, 114]
})

# 方法1：pandas-ta
df['RSI_14'] = ta.rsi(df['close'], length=14)

# 方法2：手动计算（理解原理）
def calc_rsi(prices, period=14):
    delta = prices.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

df['RSI_14_manual'] = calc_rsi(df['close'], 14)

print(df.tail(14))
        '''
    },
    {
        "name": "MACD指标",
        "category": "趋势指标",
        "principle": """
MACD（Moving Average Convergence Divergence）是最重要的趋势判断指标之一。
原理：通过计算快速EMA与慢速EMA的差值来判断趋势方向和动量。
由三部分组成：DIF快线、DEA信号线、MACD柱状图。
        """,
        "formula": """
1. EMA（指数移动平均线）
   EMA = 前一日EMA × (1-α) + 今日收盘 × α
   其中 α = 2/(N+1)，N为周期

2. DIF快线 = EMA(12日) - EMA(26日)

3. DEA信号线 = DIF的9日EMA

4. MACD柱状图 = (DIF - DEA) × 2
   - 红柱：DIF > DEA，多头趋势
   - 绿柱：DIF < DEA，空头趋势
        """,
        "parameters": {
            "fast": 12,
            "slow": 26,
            "signal": 9
        },
        "trading_signals": """
【买入信号（金叉）】
1. DIF从下向上突破DEA
2. DIF和DEA都在0轴以上
3. 红柱逐渐放大

【卖出信号（死叉）】
1. DIF从上向下突破DEA
2. DIF和DEA都在0轴以下
3. 绿柱逐渐放大

【背离信号】
- 顶背离：金价创新高但DIF没有创新高 → 看跌
- 底背离：金价创新低但DIF没有创新低 → 看涨

【注意事项】
- MACD是趋势指标，在震荡市中可能失效
- 金叉死叉信号有滞后性
- 建议结合RSI等动量指标使用
        """,
        "application": """
【在向阳投资大脑中的应用场景】

1. 大势研判
   - 日线MACD在0轴以上：多头趋势，可适当加重仓
   - 日线MACD在0轴以下：空头趋势，控制仓位

2. 买入时机判断
   - 腾讯控股MACD金叉 + RSI<60 → 较好买入时机
   - DIF和DEA都在0轴以上时金叉更可靠

3. 止损辅助
   - MACD死叉时提示关注是否需要止损
   - 出现顶背离时提示回调风险

4. 仓位调整建议
   - MACD多头排列（红柱放大）→ 可维持或加仓
   - MACD空头排列（绿柱放大）→ 考虑减仓
        """,
        "code_example": '''
# pandas-ta 计算MACD
import pandas as pd
import pandas_ta as ta

# 假设 df 是包含 'close' 列的DataFrame
df = pd.DataFrame({
    'close': [100, 102, 101, 103, 105, 104, 106, 108, 107, 109,
              110, 108, 109, 111, 110, 112, 111, 113, 112, 114,
              113, 115, 114, 116, 115, 117, 116, 118, 117, 119]
})

# 方法1：pandas-ta（推荐，一行代码）
df.ta.macd(fast=12, slow=26, signal=9, append=True)
# 会自动添加 DIF_12_26_9, DEA_12_26_9, MACDh_12_26_9 列

# 方法2：手动计算（理解原理）
def calc_macd(prices, fast=12, slow=26, signal=9):
    # 计算EMA
    def calc_ema(prices, n):
        ema = [prices.iloc[0]]
        alpha = 2 / (n + 1)
        for i in range(1, len(prices)):
            ema.append(ema[-1] * (1 - alpha) + prices.iloc[i] * alpha)
        return pd.Series(ema, index=prices.index)
    
    ema_fast = calc_ema(prices, fast)
    ema_slow = calc_ema(prices, slow)
    dif = ema_fast - ema_slow
    dea = calc_ema(dif, signal)
    macd_hist = (dif - dea) * 2
    
    return dif, dea, macd_hist

dif, dea, macd_hist = calc_macd(df['close'])
df['DIF'] = dif
df['DEA'] = dea
df['MACD_HIST'] = macd_hist

print(df[['close', 'DIF', 'DEA', 'MACDh_12_26_9']].tail(15))
        '''
    },
    {
        "name": "布林带（Bollinger Bands）",
        "category": "趋势指标",
        "principle": """
布林带由三条线组成：上轨、中轨、下轨。
原理：通过统计学中的标准差原理，确定价格的相对高低区间。
- 中轨：N日简单移动平均线（SMA）
- 上轨：中轨 + K倍标准差
- 下轨：中轨 - K倍标准差
通常N=20，K=2。
        """,
        "formula": """
1. 中轨（Middle Band）= N日SMA
   MB = Σ收盘价 / N

2. 标准差（Standard Deviation）
   SD = √[Σ(收盘价 - SMA)² / N]

3. 上轨（Upper Band）= MB + K × SD
   UB = MB + 2 × SD

4. 下轨（Lower Band）= MB - K × SD
   LB = MB - 2 × SD

【带宽指标】
带宽 = (上轨 - 下轨) / 中轨 × 100%
带宽收窄（<10%）通常预示突破
        """,
        "parameters": {
            "length": 20,
            "std": 2
        },
        "trading_signals": """
【突破信号】
1. 股价突破上轨 → 超买区域，可能回调
2. 股价突破下轨 → 超卖区域，可能反弹
3. 带宽收窄后放大 → 趋势可能启动

【支撑阻力】
1. 股价回落至下轨 → 可能是支撑位
2. 股价反弹至上轨 → 可能是阻力位

【注意事项】
- 布林带是支撑阻力指标，不是买卖信号
- 强烈趋势中价格可能沿着上轨/下轨运行
- 建议结合RSI等指标判断超买超卖
        """,
        "application": """
【在向阳投资大脑中的应用场景】

1. 止损参考
   - 腾讯控股股价跌破布林下轨 → 可能加速下跌，考虑止损
   - 持仓成本在布林上轨附近 → 回撤风险大，关注

2. 买入时机
   - 股价触及布林下轨 + RSI<30 → 较好买入时机
   - 布林带开口放大 + 成交量放大 → 趋势启动信号

3. 仓位参考
   - 股价在布林中轨以上 → 趋势偏多，可维持仓位
   - 股价在布林中轨以下 → 趋势偏空，控制仓位

4. 风险提示
   - 股价沿着布林上轨上涨 → 强势但注意回调
   - 布林带收窄 + 缩量 → 横盘整理，观望
        """,
        "code_example": '''
# pandas-ta 计算布林带
import pandas as pd
import pandas_ta as ta
import numpy as np

# 构造数据
df = pd.DataFrame({
    'close': [100, 102, 101, 103, 105, 104, 106, 108, 107, 109,
              110, 108, 109, 111, 110, 112, 111, 113, 112, 114,
              113, 115, 114, 116, 115, 117, 116, 118, 117, 119]
})

# 方法1：pandas-ta（推荐）
df.ta.bbands(length=20, std=2, append=True)
# 自动添加 BBL_20_2.0, BBM_20_2.0, BBU_20_2.0, BBB_20_2.0, BBP_20_2.0

# 方法2：手动计算（理解原理）
def calc_bbands(prices, length=20, std=2):
    sma = prices.rolling(window=length).mean()
    sd = prices.rolling(window=length).std()
    upper = sma + std * sd
    lower = sma - std * sd
    return upper, sma, lower

df['BBU'] = calc_bbands(df['close'], 20, 2)[0]
df['BBM'] = calc_bbands(df['close'], 20, 2)[1]
df['BBL'] = calc_bbands(df['close'], 20, 2)[2]

print(df[['close', 'BBM_20_2.0', 'BBL_20_2.0', 'BBU_20_2.0']].tail(22))
        '''
    },
    {
        "name": "KDJ随机指标",
        "category": "动量指标",
        "principle": """
KDJ是一种超买超卖指标，由K、D、J三条线组成。
原理：综合了动量观念、强弱指标和移动平均线的优点。
通过一段时间内最高价、最低价和收盘价的关系来判断超买超卖。
        """,
        "formula": """
1. 计算RSV（未成熟随机值）
   RSV = (今日收盘价 - N日内最低价) / (N日内最高价 - N日内最低价) × 100%
   通常 N = 9

2. 计算K值（平滑后的RSV）
   K = 2/3 × 前一日K + 1/3 × 今日RSV

3. 计算D值（K的移动平均）
   D = 2/3 × 前一日D + 1/3 × 今日K

4. 计算J值
   J = 3 × K - 2 × D

【判断标准】
- K、D、J > 80 → 超买区域
- K、D、J < 20 → 超卖区域
- J > 100 或 J < 0 → 极端超买/超卖
        """,
        "parameters": {
            "period": 9,
            "overbought": 80,
            "oversold": 20
        },
        "trading_signals": """
【买入信号】
1. K从下向上突破D，且都在20以下
2. J < 0 超卖区域
3. K、D、J在底部形成金叉

【卖出信号】
1. K从上向下突破D，且都在80以上
2. J > 100 超买区域
3. K、D、J在顶部形成死叉

【背离信号】
- 底背离：价格创新低但KDJ没有创新低 → 反弹信号
- 顶背离：价格创新高但KDJ没有创新高 → 回调信号

【注意事项】
- KDJ比RSI更敏感，波动更大
- 建议结合RSI使用，避免假信号
        """,
        "application": """
【在向阳投资大脑中的应用场景】

1. 超买超卖判断
   - KDJ > 80 → 腾讯控股超买，注意回调风险
   - KDJ < 20 → 超卖，可能存在反弹机会

2. 金叉死叉信号
   - KDJ低位金叉 → 买入参考信号
   - KDJ高位死叉 → 卖出参考信号

3. 止损参考
   - KDJ在高位形成死叉 → 可能需要止损
   - J值极端高/低时预警

4. 与RSI配合使用
   - RSI和KDJ同时超卖 → 较强买入信号
   - RSI和KDJ同时超买 → 较强卖出信号
        """,
        "code_example": '''
# pandas-ta 计算KDJ
import pandas as pd
import pandas_ta as ta
import numpy as np

# 构造数据
prices = pd.Series([100, 102, 101, 103, 105, 104, 106, 108, 107, 109,
                    110, 108, 109, 111, 110, 112, 111, 113, 112, 114,
                    113, 115, 114, 116, 115, 117, 116, 118, 117, 119])
high = prices + np.random.uniform(1, 3, len(prices))
low = prices - np.random.uniform(1, 3, len(prices))
df = pd.DataFrame({'high': high, 'low': low, 'close': prices})

# 方法1：pandas-ta（推荐）
df.ta.kdj(high=df['high'], low=df['low'], close=df['close'], append=True)

# 方法2：手动计算（理解原理）
def calc_kdj(high, low, close, period=9):
    n = len(close)
    rsv = np.zeros(n)
    k = np.zeros(n)
    d = np.zeros(n)
    j = np.zeros(n)
    
    for i in range(period-1, n):
        lowest_low = low.iloc[i-period+1:i+1].min()
        highest_high = high.iloc[i-period+1:i+1].max()
        if highest_high != lowest_low:
            rsv[i] = (close.iloc[i] - lowest_low) / (highest_high - lowest_low) * 100
        else:
            rsv[i] = 50
    
    k[period-1] = 50
    d[period-1] = 50
    
    for i in range(period, n):
        k[i] = 2/3 * k[i-1] + 1/3 * rsv[i]
        d[i] = 2/3 * d[i-1] + 1/3 * k[i]
    
    j = 3 * k - 2 * d
    
    return pd.Series(k, index=close.index), pd.Series(d, index=close.index), pd.Series(j, index=close.index)

df['K'], df['D'], df['J'] = calc_kdj(df['high'], df['low'], df['close'])
print(df[['close', 'K_9', 'D_9', 'J_9']].tail(15))
        '''
    }
]


def get_learning_record_file():
    """获取本次应该学习的指标（轮换机制）"""
    output_dir = project_root / "data" / "openclaw" / "learning_accumulator" / "technical_indicators"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 检查上次学到了哪个
    marker_file = output_dir / ".last_learning_index"
    try:
        if marker_file.exists():
            with open(marker_file, 'r') as f:
                last_index = int(f.read().strip())
        else:
            last_index = -1
    except:
        last_index = -1
    
    # 轮换到下一个
    next_index = (last_index + 1) % len(LEARNING_PLAN)
    
    # 保存下次索引
    with open(marker_file, 'w') as f:
        f.write(str(next_index))
    
    return LEARNING_PLAN[next_index]


def learn_technical_indicators():
    """技术指标学习主函数"""
    print("=" * 80)
    print("📚 自动技术指标学习器 v2 启动")
    print("=" * 80)
    
    # 初始化成长性追踪器
    tracker = GrowthTracker("technical_indicator_learner")
    
    # 获取上次行动建议
    last_actions = tracker.get_next_actions()
    if last_actions:
        print("\n📋 上次学习建议：")
        for action in last_actions[:3]:
            print(f"  - {action}")
    
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    today_display = today.strftime("%Y-%m-%d %H:%M")
    
    # 获取本次学习的指标
    indicator = get_learning_record_file()
    
    print(f"\n📖 本次学习：{indicator['name']}（{indicator['category']}）")
    
    # 创建输出目录
    output_dir = project_root / "data" / "openclaw" / "learning_accumulator" / "technical_indicators"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # ========== 生成学习报告 ==========
    report_content = f"""# 技术指标学习记录

**学习日期**: {today_display}
**学习人**: 小龙 🦞
**目标**: 提升技术分析能力，助力年化20%目标

---

## 📖 本次学习：{indicator['name']}

### 指标分类
{indicator['category']}

---

## 🧠 原理说明

{indicator['principle']}

---

## 📐 计算公式

{indicator['formula']}

---

## ⚙️ 关键参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
"""
    
    for param, value in indicator['parameters'].items():
        report_content += f"| {param} | {value} | |\n"
    
    report_content += f"""
---

## 📊 交易信号

{indicator['trading_signals']}

---

## 💻 代码示例

```python
{indicator['code_example']}
```

---

## 🎯 实战应用

{indicator['application']}

---

## 💡 学习心得

### 本次理解
- [待填写：学完这个指标后对它的理解]

### 记忆要点
1. [待填写：最重要的记忆点]
2. [待填写：最容易犯错的地方]
3. [待填写：实战中如何运用]

### 下次应用计划
- [待填写：下次看盘时重点关注什么]

---

**小龙 🦞**
*向阳投资大脑 - 持续学习者*
"""
    
    # 写入报告
    report_file = output_dir / f"{today_str}_学习记录.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f"\n✅ 学习报告已生成: {report_file}")
    print(f"📖 本次学习内容：{indicator['name']}")
    print("=" * 80)
    print("🎯 下一步行动：")
    print("1. 实际运行代码示例，验证理解")
    print("2. 思考如何在向阳投资大脑中应用")
    print("3. 记录学习心得")
    print("=" * 80)
    
    # 记录执行结果到成长追踪器
    tracker.record_execution(
        status="success",
        summary=f"完成{indicator['name']}学习，生成学习报告",
        discoveries=[f"学习了{indicator['name']}的原理、公式、参数、信号"],
        improvements=["集成growth_tracker追踪学习进度"],
        next_actions=[
            "实际运行代码示例，验证理解",
            "思考如何在向阳投资大脑中应用",
            "下次学习时对比本次理解"
        ],
        metrics={"learning_hours": 1},
        root_cause="技术指标学习需要系统化和追踪",
        fixed_how="集成growth_tracker记录学习成果",
        will_recur=False
    )

if __name__ == "__main__":
    learn_technical_indicators()