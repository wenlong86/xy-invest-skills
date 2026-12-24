# ⚠️ 已废弃 - 2026-05-31
#!/usr/bin/env python3
"""
腾讯财经分页K线抓取器
功能：从腾讯API抓取港股完整历史日K线（前复权），写入SQLite数据库
用法：python3 scripts/optimize_ma_strategy.py  # 自动触发
     或单独运行：python3 scripts/data/fetch_hk_history.py
"""
import sqlite3, json, time, urllib.request, math
from datetime import datetime
from pathlib import Path

# ── 配置 ──────────────────────────────────────────────
DB_PATH = 'data/hermes/investment_brain.db'
CACHE_PATH = 'futu_local/cache/hk_history_cache.json'
CODES = [
    'HK.00001','HK.00002','HK.00005','HK.00010','HK.00017',
    'HK.00291','HK.00658','HK.00772','HK.00788','HK.00939',
    'HK.00966','HK.01024','HK.01109','HK.01177','HK.01193',
]

# 腾讯格式转换
def to_tencent_code(code):
    if code.startswith('HK.'):
        num = code[3:].lstrip('0')
        return 'hk' + num.zfill(5)
    return code.lower()

def from_tencent_code(tc):
    """hk00001 → HK.00001"""
    num = tc[2:]
    return 'HK.' + num


def fetch_kline_page(code, days=320):
    """抓取单页K线（腾讯API限制单次最多320条）"""
    tc = to_tencent_code(code)
    url = (f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
           f'?_var=kline_dayhfq&param={tc},day,,,{days},qfq&r=0.5')
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0',
            'Referer': 'https://gu.qq.com'
        })
        resp = urllib.request.urlopen(req, timeout=15)
        raw = resp.read().decode('utf-8')
        json_str = raw.split('=', 1)[1].rstrip(';')
        data = json.loads(json_str)
        klines = data['data'][tc].get('day', [])
        return klines
    except Exception as e:
        print(f'  ❌ {code}: {e}')
        return None


def fetch_full_history(code, need_history=None):
    """
    分页抓取完整历史K线（腾讯API单次最多320条）
    策略：从今天往前逐页抓取，每次320条，直到没有新数据或达到目标
    """
    tc = to_tencent_code(code)
    all_klines = []
    end_date = ''  # 空=从最新开始

    for page in range(50):  # 最多50页，安全上限
        # 首帧无end_date用4逗号格式；后续页用3逗号+end_date
        if not end_date:
            url = (f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
                   f'?_var=kline_dayhfq&param={tc},day,,,{320},qfq&r=0.5')
        else:
            url = (f'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
                   f'?_var=kline_dayhfq&param={tc},day,{end_date},320,qfq&r=0.5')
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0',
                'Referer': 'https://gu.qq.com'
            })
            resp = urllib.request.urlopen(req, timeout=15)
            raw = resp.read().decode('utf-8')
            json_str = raw.split('=', 1)[1].rstrip(';')
            data = json.loads(json_str)

            inner = data['data']
            if isinstance(inner, dict):
                klines = inner.get(tc, {}).get('day', [])
            elif isinstance(inner, list):
                klines = inner
            else:
                break

            if not klines:
                break

            # 按日期升序排列（最旧在前）
            klines.sort(key=lambda b: b[0])
            all_klines.extend(klines)

            # 更新end_date为最旧日期，用于下一页
            end_date = klines[0][0]
            time.sleep(1.0)

            # 已拉到足够天数，或数据量很少停止
            if need_history and end_date < need_history:
                break
            if len(klines) < 5:  # 某页少于5条，认为已到头
                break
        except Exception as e:
            print(f'  ❌ {code} 第{page+1}页: {e}')
            break

    # 按日期升序（最旧在前）排列
    all_klines.sort(key=lambda b: b[0])
    return all_klines


def save_to_sqlite(code, klines):
    """写入SQLite数据库"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # 建表
    cur.execute('''
        CREATE TABLE IF NOT EXISTS market_klines (
            code TEXT, trade_date TEXT,
            open REAL, high REAL, low REAL, close REAL, volume REAL,
            ktype TEXT DEFAULT 'K_DAY',
            PRIMARY KEY (code, trade_date, ktype)
        )
    ''')

    rows = 0
    for bar in klines:
        try:
            dt, o, c, h, l, vol = bar[0], float(bar[1]), float(bar[2]), float(bar[3]), float(bar[4]), float(bar[5])
            cur.execute('''
                INSERT OR REPLACE INTO market_klines (code, trade_date, open, high, low, close, volume, ktype)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'K_DAY')
            ''', (code, dt, o, c, h, l, vol))
            rows += 1
        except:
            pass
    conn.commit()
    conn.close()
    return rows


def init_cache():
    """初始化缓存文件"""
    cache = {}
    if Path(CACHE_PATH).exists():
        with open(CACHE_PATH) as f:
            cache = json.load(f)
    return cache


def main():
    print("=" * 60)
    print("腾讯财经分页K线抓取器")
    print("=" * 60)

    cache = init_cache()
    results = {}

    for i, code in enumerate(CODES):
        tc = to_tencent_code(code)
        cached = cache.get(tc, [])
        if cached:
            print(f'[{i+1}/{len(CODES)}] {code}: 缓存{cached[-1][0]}~{cached[0][0]} 共{len(cached)}条 ✅')
            results[code] = {'source': 'cache', 'count': len(cached)}
            continue

        print(f'[{i+1}/{len(CODES)}] {code}: 抓取中...')
        klines = fetch_full_history(code)
        time.sleep(1.5)

        if klines:
            count = save_to_sqlite(code, klines)
            cache[tc] = klines
            print(f'  ✅ 写入DB {count}条，范围 {klines[-1][0]} ~ {klines[0][0]}')
            results[code] = {'source': 'fetched', 'count': len(klines)}
        else:
            print(f'  ❌ 抓取失败')
            results[code] = {'source': 'failed', 'count': 0}

    # 保存缓存
    with open(CACHE_PATH, 'w') as f:
        json.dump(cache, f, ensure_ascii=False)
    print(f'\n✅ 缓存已写入 {CACHE_PATH}')

    # 统计
    fetched = sum(1 for v in results.values() if v['source'] == 'fetched')
    cached  = sum(1 for v in results.values() if v['source'] == 'cache')
    failed  = sum(1 for v in results.values() if v['source'] == 'failed')
    print(f'\n汇总：抓取{fetched}只 / 缓存{cached}只 / 失败{failed}只')
    return results


if __name__ == '__main__':
    main()
