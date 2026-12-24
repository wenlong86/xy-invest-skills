#!/bin/bash
# ========================================
# 验证脚本：ISSUE-062 report_engine 不再硬编码 ~/xy-investment-brain/reports
# ========================================
# 修改原因：小龙修复了 report_engine.py 硬编码路径（导致根目录 reports/ 重建）
# 解决方案：grep 检查所有硬编码 + 反向验证根目录 reports/ 不存在
# 修改时间：2026-06-28 02:25
# 修改人：[xl]小龙
# 验证标准：
#   1) report_engine.py 两处无 ~/xy-investment-brain/reports 硬编码
#   2) 根目录 reports/ 不存在（不复发）
# ========================================

WORKSPACE="/root/.openclaw/workspace/skills/xy-investment-brain"
ROOT_REPORTS="${WORKSPACE}/reports"

echo "=== ISSUE-062 验证脚本 ==="
echo "验证时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo ""

FAILED=0

# 1. report_engine.py 两处无硬编码
echo "[1/2] report_engine.py 两处无硬编码 ~/xy-investment-brain/reports"
HARDCODED_FILES=(
    "${WORKSPACE}/skills/xy-inv-report/scripts/report_engine.py"
    "${WORKSPACE}/skills/xy-inv-report/modules/report/report_engine.py"
)

FOUND_HARDCODED=0
for f in "${HARDCODED_FILES[@]}"; do
    if [ ! -f "$f" ]; then
        echo "  ⚠️ 文件不存在: $f"
        continue
    fi
    # 排除注释行（五要素注释里提到是允许的）
    HARDCODED=$(grep -n 'xy-investment-brain/reports' "$f" 2>/dev/null | grep -v '^\s*#' | grep -v '修改原因' | grep -v '问题现象' | grep -v '解决方案')
    if [ -n "$HARDCODED" ]; then
        echo "  ❌ 仍有硬编码 in $(basename $f):"
        echo "$HARDCODED"
        FOUND_HARDCODED=1
    else
        echo "  ✅ $(basename $f) 已无硬编码"
    fi
done

if [ "$FOUND_HARDCODED" -eq 1 ]; then
    FAILED=$((FAILED + 1))
fi

echo ""

# 2. 根目录 reports/ 不存在
echo "[2/2] 根目录 reports/ 不存在"
if [ -d "$ROOT_REPORTS" ]; then
    echo "  ❌ 根目录 reports/ 存在（违规复发）"
    FAILED=$((FAILED + 1))
else
    echo "  ✅ 根目录 reports/ 不存在"
fi

echo ""

if [ "$FAILED" -eq 0 ]; then
    echo "=== 验证全部通过：硬编码已修 + 根目录 reports/ 不复发 ==="
    exit 0
else
    echo "=== 验证失败：$FAILED 项 ==="
    exit 1
fi