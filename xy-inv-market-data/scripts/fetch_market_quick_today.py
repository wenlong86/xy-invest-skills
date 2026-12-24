"""
快速拉取今日数据（增量模式 - 重写以避免全量按年循环）

📋 配套说明文档：docs/数据拉取完整使用指南.md#三增量拉取
   - 怎么拉的：调用 fetch_from_*_incremental 接口，一次请求拿35天数据
   - 怎么用：早报/午报/晚报前快速补齐当日数据
   - 点击查看：docs/数据拉取完整使用指南.md#三增量拉取

⚠️ 临时脚本：解决2026-06-17开盘时段增量拉取耗时长问题
   原 fetch_market_data_unified.py 默认走全量按年循环，单标的需要27次请求
   本脚本只走增量接口，单标的1次请求搞定
   验证修复有效后，可考虑合并到主脚本

修改时间：2026-06-17
修改人：[xl]小龙
"""
import sys
import json
from pathlib import Path
from datetime import datetime

# 让 skills/ 下的 xy_inv_tools 可被 import
# scripts/ → xy-inv-market-data/ → skills/
SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR))                      # scripts/ 找 fetch_market_data_unified
sys.path.insert(0, str(SKILL_DIR.parent))              # skills/ 找 skills.xy_inv_tools
sys.path.insert(0, str(SKILL_DIR.parent.parent))       # xy-investment-brain/ 找 skills 包

from fetch_market_data_unified import UnifiedMarketDataFetcher
from path_config import DATA_PATH


def main():
    print("="*70)
    print("🚀 快速拉取今日数据（仅增量接口，避开全量按年循环）")
    print(f"⏰ 当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)

    # 加载 symbols
    symbols_path = SKILL_DIR / "config" / "shared" / "symbols.json"
    if not symbols_path.exists():
        symbols_path = SKILL_DIR / "data" / "shared" / "symbols.json"
    with open(symbols_path) as f:
        symbols = json.load(f)

    meta_keys = {'_comment', '_owner', '_why_important', '_source'}
    filtered = {k: v for k, v in symbols.items()
                if k not in meta_keys and isinstance(v, dict)}
    print(f"✅ 加载标的: {len(filtered)} 个\n")

    fetcher = UnifiedMarketDataFetcher()
    success = 0
    failed = 0
    skipped = 0
    fail_list = []

    for i, (name, info) in enumerate(filtered.items(), 1):
        code = info.get('code', name)
        market = fetcher.identify_market(info)

        # 跳过VIX（专门处理）
        if market == 'vix':
            try:
                data = fetcher.fetch_vix_from_cboe()
                if data:
                    ok, ins, sk = fetcher.save_to_database(data, name, 'cboe')
                    if ok:
                        success += 1
                        print(f"[{i:3d}/{len(filtered)}] {name:12s} (VIX)    ✅ cboe 新增{ins}条")
                    else:
                        failed += 1
                else:
                    failed += 1
            except Exception as e:
                failed += 1
                print(f"[{i:3d}/{len(filtered)}] {name:12s} (VIX)    ❌ {e}")
            continue

        # 跳过美股（让原脚本处理）
        if market in ('us', 'us_index'):
            skipped += 1
            continue

        # 港股/美股/A股都用增量接口（一次请求35天）
        # 增量接口只跑 *_incremental 系列，避开全量按年循环
        try:
            if market == 'hk':
                data = fetcher.fetch_from_tencent_incremental(code, market)
                src = 'tencent_incremental'
            elif market in ('a_stock', 'a_etf'):
                # 优先tencent增量（最快最稳）
                data = fetcher.fetch_from_tencent_incremental(code, market)
                src = 'tencent_incremental'
                if not data:
                    # 兜底akshare
                    data = fetcher.fetch_from_akshare_incremental(code, market)
                    src = 'akshare_incremental'
            else:
                skipped += 1
                continue

            if data:
                ok, ins, sk = fetcher.save_to_database(data, name, src)
                if ok:
                    success += 1
                    latest = data[-1] if data else {}
                    print(f"[{i:3d}/{len(filtered)}] {name:12s} ({code})  ✅ {src} 新增{ins}条 最新={latest.get('date','')[:8]} 收{latest.get('close','-')}")
                else:
                    failed += 1
                    fail_list.append((name, code, "save_failed"))
            else:
                failed += 1
                fail_list.append((name, code, "no_data"))
                print(f"[{i:3d}/{len(filtered)}] {name:12s} ({code})  ❌ 无数据")
        except Exception as e:
            failed += 1
            fail_list.append((name, code, str(e)[:30]))
            print(f"[{i:3d}/{len(filtered)}] {name:12s} ({code})  ❌ {e}")

    print("\n" + "="*70)
    print(f"📊 汇总: 成功{success} / 失败{failed} / 跳过{skipped} / 总{len(filtered)}")
    if fail_list:
        print("\n❌ 失败列表:")
        for n, c, r in fail_list:
            print(f"   {n}({c}): {r}")
    print("="*70)


if __name__ == '__main__':
    main()
