#!/bin/bash
# ========================================
# 验证脚本：ISSUE-038 根目录 reports/ 不复发
# ========================================
# 修改原因：解决"小龙自己登记+修复+验证"角色不分的问题
# 解决方案：客观脚本验证代替人工验证
# 修改时间：2026-06-27 20:30
# 修改人：[xl]小龙
# 验证标准：根目录 reports/ 不存在 或 不含违规报告
# ========================================

WORKSPACE="/root/.openclaw/workspace/skills/xy-investment-brain"
ROOT_REPORTS="${WORKSPACE}/reports"

echo "=== ISSUE-038 验证脚本 ==="
echo "验证时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo "验证项：根目录 reports/ 不复发"
echo ""

if [ -d "$ROOT_REPORTS" ]; then
    echo "❌ 验证失败：根目录 reports/ 存在"
    echo ""
    echo "违规文件清单："
    find "$ROOT_REPORTS" -type f 2>/dev/null | head -10
    exit 1
else
    echo "✅ 验证通过：根目录 reports/ 不存在"
    echo ""
    echo "正向检查（子技能目录）："
    if [ -d "${WORKSPACE}/skills/xy-inv-report/data/openclaw/reports" ]; then
        report_count=$(find "${WORKSPACE}/skills/xy-inv-report/data/openclaw/reports" -type f | wc -l)
        echo "  - 子技能 reports/ 存在，含 ${report_count} 个文件"
    else
        echo "  ⚠️ 子技能 reports/ 不存在（可能写入失败）"
    fi
    exit 0
fi