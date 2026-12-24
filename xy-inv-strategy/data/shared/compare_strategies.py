#!/usr/bin/env python3
"""
三个策略回测结果对比分析
===========================
读取三个策略的 summary.json，输出横向对比表格

用法:
  python3 strategy_rules/compare_strategies.py
"""

import json, os, glob
import pandas as pd

STRATEGIES = {
    'ma_trend_cross_no_stop':        '无止损版',
    'ma_trend_cross_wide_stop_15pct': '宽止损15%',
    'ma_trend_cross_atr_filter':     'ATR过滤版',
}

RESULTS_DIR = 'strategy_rules'

def load_summary(strategy_key):
    path = os.path.join(RESULTS_DIR, strategy_key, 'results', 'summary.json')
    if not os.path.exists(path):
        return None
    with open(path) as f:
        data = json.load(f)
    return data.get('results_summary', [])

def summarize(results):
    if not results:
        return None
    df = pd.DataFrame(results)
    profitable = (df['total_return_pct'] > 0).sum()
    total = len(df)
    avg_return = df['total_return_pct'].mean()
    avg_win_rate = df['win_rate'].mean()
    avg_drawdown = df['max_drawdown_pct'].abs().mean()
    total_trades = df['total_trades'].sum()
    return {
        '标的数': total,
        '盈利标的': profitable,
        '亏损标的': total - profitable,
        '盈利比例': f"{profitable}/{total}",
        '平均收益率': f"{avg_return:+.1f}%",
        '平均胜率': f"{avg_win_rate:.1f}%",
        '平均最大回撤': f"{avg_drawdown:.1f}%",
        '总交易次数': total_trades,
    }

def main():
    print("=" * 80)
    print("三个MA(20,60)策略变体回测对比 | 港/A/美 75只自选股")
    print("=" * 80)

    rows = []
    for key, name in STRATEGIES.items():
        results = load_summary(key)
        if not results:
            print(f"\n⚠️  {name}: 暂无结果数据（{key}/results/summary.json 不存在）")
            continue
        s = summarize(results)
        if s:
            s['策略'] = name
            rows.append(s)
            print(f"\n✅ {name}")
            for k, v in s.items():
                if k != '策略':
                    print(f"   {k}: {v}")

    if rows:
        df = pd.DataFrame(rows)
        print("\n" + "=" * 80)
        print("横向对比汇总")
        print("=" * 80)
        # 宽列输出
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', 200)
        print(df.to_string(index=False))

        # 汇总到CSV
        out_path = os.path.join(RESULTS_DIR, 'strategy_comparison.csv')
        df.to_csv(out_path, index=False)
        print(f"\n📁 对比表已保存: {out_path}")

if __name__ == '__main__':
    main()
