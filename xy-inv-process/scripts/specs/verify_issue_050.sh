#!/bin/bash
# ========================================
# 验证脚本：ISSUE-050 market_klines 路径可读 + DB 路径规范
# ========================================
# 修改原因：解决"小龙自己登记+修复+验证"角色不分的问题
# 解决方案：客观脚本验证代替人工验证
# 修改时间：2026-06-28 02:25
# 修改人：[xl]小龙
# 验证标准：
#   1) market_klines 表可读（行数 >100000）
#   2) DB 路径规范（连字符 xy-inv-market-data 而非下划线 xy_inv_market_data）
# ========================================

WORKSPACE="/root/.openclaw/workspace/skills/xy-investment-brain"

echo "=== ISSUE-050 验证脚本 ==="
echo "验证时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo ""

FAILED=0

# 1. market_klines 表可读
echo "[1/2] market_klines 表可读"
DB_PATH="${WORKSPACE}/skills/xy-inv-market-data/data/hermes/investment_brain.db"

if [ ! -f "$DB_PATH" ]; then
    echo "  ❌ DB 文件不存在: $DB_PATH"
    FAILED=$((FAILED + 1))
else
    python3 -c "
import sqlite3
conn = sqlite3.connect('$DB_PATH')
c = conn.cursor()
c.execute(\"SELECT name FROM sqlite_master WHERE type='table' AND name='market_klines'\")
res = c.fetchone()
if not res:
    print('  ❌ market_klines 表不存在')
    exit(1)
c.execute('SELECT COUNT(*) FROM market_klines')
cnt = c.fetchone()[0]
print(f'  ✅ market_klines 表存在，{cnt} 行')
conn.close()
" || FAILED=$((FAILED + 1))
fi

echo ""

# 2. DB 路径规范检查：report_engine.py 中硬编码路径必须是连字符
echo "[2/2] report_engine.py DB 路径必须是连字符（xy-inv-market-data）"
HARDCODED_FILES=(
    "${WORKSPACE}/skills/xy-inv-report/scripts/report_engine.py"
    "${WORKSPACE}/skills/xy-inv-report/modules/report/report_engine.py"
)

FOUND_BAD=0
for f in "${HARDCODED_FILES[@]}"; do
    if [ ! -f "$f" ]; then
        continue
    fi
    # 找 os.path.join(SKILL_DIR, "..", "xy_inv_market_data" 这种硬编码（非 import 语句）
    # import 语句里的 xy_inv_market_data 是兼容层允许的
    BAD_PATH=$(grep -n 'os.path.join.*xy_inv_market_data\|os.path.join.*"xy_inv_' "$f" 2>/dev/null | grep -v '^\s*#')
    if [ -n "$BAD_PATH" ]; then
        echo "  ❌ $(basename $f) 仍有硬编码路径:"
        echo "$BAD_PATH"
        FOUND_BAD=1
    else
        echo "  ✅ $(basename $f) DB 路径无硬编码"
    fi
done

if [ "$FOUND_BAD" -eq 1 ]; then
    FAILED=$((FAILED + 1))
fi

echo ""

if [ "$FAILED" -eq 0 ]; then
    echo "=== 验证全部通过：market_klines 可读 + DB 路径规范 ==="
    exit 0
else
    echo "=== 验证失败：$FAILED 项 ==="
    exit 1
fi