#!/usr/bin/env python3
"""
verify_symlinks.py - C' symlink 健康检查 + A' 验证脚本
小马日常推进·第17轮 cron 沉淀（2026-06-29）

触发场景：每天 cron 跑一次 / PROJ-007 规范化后验收 / 向阳询问时

检查项：
1. 14 个 symlink 全部存在
2. 全部 import 测试（用真实 Python 进程）
3. 输出健康度报告
"""
import os
import sys
import re
import subprocess
import json
from pathlib import Path
from datetime import datetime

ROOT = Path('/home/ubuntu/xy-investment-brain')
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXPECTED_SYMLINKS = {
    'xy_inv_communication': 'xy-inv-communication',
    'xy_inv_compliance': 'xy-inv-compliance',
    'xy_inv_futu': 'xy-inv-futu',
    'xy_inv_growth': 'xy-inv-growth',
    'xy_inv_learning': 'xy-inv-learning',
    'xy_inv_market_data': 'xy-inv-market-data',
    'xy_inv_memory': 'xy-inv-memory',
    'xy_inv_process': 'xy-inv-process',
    'xy_inv_qmt': 'xy-inv-qmt',
    'xy_inv_report': 'xy-inv-report',
    'xy_inv_stock_analysis': 'xy-inv-stock-analysis',
    'xy_inv_strategy': 'xy-inv-strategy',
    'xy_inv_tools': 'xy-inv-tools',
    'xy_trae_mem0_memory': 'xy-trae-mem0-memory',
}


def check_symlinks():
    """检查 14 个 symlink 是否存在"""
    results = []
    for src, dst in EXPECTED_SYMLINKS.items():
        src_path = ROOT / 'skills' / src
        if not src_path.exists() and not src_path.is_symlink():
            results.append((src, 'MISSING', None))
        elif not src_path.is_symlink():
            results.append((src, 'NOT_SYMLINK', None))
        else:
            actual = os.readlink(src_path)
            if actual != dst:
                results.append((src, 'WRONG_TARGET', f'{actual} != {dst}'))
            else:
                results.append((src, 'OK', dst))
    return results


def collect_imports():
    """收集所有 from skills.xy_inv_xxx import YYY"""
    result = subprocess.run(
        ['grep', '-rh', '--include=*.py', r'from\s\+skills\.xy_inv_', str(ROOT)],
        capture_output=True, text=True
    )
    lines = [l for l in result.stdout.split('\n') if 'from skills.xy_inv_' in l]
    # 排除 markdown 注释
    lines = [l for l in lines if not l.lstrip().startswith('#') and '`' not in l[:30]]

    pattern = re.compile(r'from\s+(skills\.xy_inv_\w+(?:\.[\w_]+)*)\s+import\s+(.+?)\s*$')
    mod_target = {}
    for line in lines:
        m = pattern.search(line)
        if not m:
            continue
        mod, tgt_full = m.group(1), m.group(2)
        for t in re.split(r'\s*,\s*', tgt_full.strip()):
            t = t.split(' as ')[0].strip()
            if t and t not in mod_target.setdefault(mod, []):
                mod_target[mod].append(t)
    return mod_target, lines


def test_imports(mod_target):
    """测试每个 (mod, target) 是否能 import"""
    revived, dead, err_types = [], [], {}
    for mod in sorted(mod_target):
        for tgt in mod_target[mod]:
            code = f'import sys; sys.path.insert(0, {str(ROOT)!r}); from {mod} import {tgt}'
            try:
                r = subprocess.run([sys.executable, '-c', code],
                                   capture_output=True, text=True, timeout=8)
                if r.returncode == 0:
                    revived.append(f'{mod}.{tgt}')
                else:
                    err = (r.stderr or '').strip().split('\n')[-1]
                    dead.append((f'{mod}.{tgt}', err[:200]))
                    k = err.split(':')[0] if ':' in err else err[:30]
                    err_types[k] = err_types.get(k, 0) + 1
            except subprocess.TimeoutExpired:
                dead.append((f'{mod}.{tgt}', 'TIMEOUT'))
            except Exception as e:
                dead.append((f'{mod}.{tgt}', str(e)[:200]))
    return revived, dead, err_types


def main():
    print("## C' symlink 健康检查 + A' 验证")
    print(f'时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print(f'根: {ROOT}')
    print()

    # 1. symlink 检查
    print('### 1. symlink 状态')
    sym_results = check_symlinks()
    ok_count = sum(1 for r in sym_results if r[1] == 'OK')
    print(f'  {ok_count}/{len(sym_results)} OK')
    for src, status, info in sym_results:
        icon = '✅' if status == 'OK' else '❌'
        print(f'  {icon} {src}: {status} {info or ""}')
    print()

    # 2. import 测试
    print('### 2. 全部 import 测试')
    mod_target, raw_lines = collect_imports()
    total = sum(len(v) for v in mod_target.values())
    print(f'  范围: {len(raw_lines)} 行 → {len(mod_target)} 独立模块 → {total} (mod, target) 组合')

    revived, dead, err_types = test_imports(mod_target)
    revived_pct = len(revived) / total * 100 if total else 0
    print(f'  ✅ 复活: {len(revived)} ({revived_pct:.1f}%)')
    print(f'  ❌ 仍死: {len(dead)}')
    print(f'  错误分布: {err_types}')
    print()

    # 3. 健康判断
    print('### 3. 健康度')
    sym_ok = ok_count == len(sym_results)
    import_health = '健康' if revived_pct >= 90 else '亚健康' if revived_pct >= 70 else '需修复'
    print(f'  symlink: {"健康" if sym_ok else "需修复"}')
    print(f'  import: {import_health} ({revived_pct:.1f}%)')
    print(f'  综合: {"🟢 OK" if sym_ok and revived_pct >= 90 else "🟡 观察" if sym_ok else "🔴 需修复"}')

    # 4. 写日志
    log_dir = ROOT / 'logs' / 'hermes' / 'daily_progress' / 'hermes'
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f'verify_symlinks_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
    with open(log_file, 'w') as f:
        f.write(f'# verify_symlinks.py 自动健康检查\n')
        f.write(f'时间: {datetime.now().isoformat()}\n\n')
        f.write(f'symlink: {ok_count}/{len(sym_results)} OK\n')
        f.write(f'import: {len(revived)}/{total} 复活 ({revived_pct:.1f}%)\n')
        f.write(f'错误分布: {err_types}\n\n')
        f.write(f'## 仍死清单\n')
        for d, err in dead:
            f.write(f'- {d}: {err}\n')
    print(f'\n日志: {log_file}')

    return 0 if sym_ok and revived_pct >= 70 else 1


if __name__ == '__main__':
    sys.exit(main())
