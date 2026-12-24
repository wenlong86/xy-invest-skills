#!/bin/bash
# verify_issue_064.sh - 自动验证脚本：growth_tracking 写入路径是否走 skill 子目录
# ISSUE-064 治本·客观验证代替人工验证（向阳 2026-06-27 20:30 缺陷生命周期·角色分离原则）
#
# 修复时间：2026-06-28 02:20
# 创建人：[xl]小龙
# 关联 ISSUE: ISSUE-064（growth_tracking 路径自违规）

set -e

WORKSPACE="/root/.openclaw/workspace"
SKILL_PATH="$WORKSPACE/skills/xy-investment-brain/skills/xy-inv-memory/data/openclaw/growth_tracking"
ROOT_PATH="$WORKSPACE/data/openclaw/growth_tracking"

violation_count=0

echo "=== verify_issue_064.sh · 检查 growth_tracking 路径合规性 ==="
echo ""

# 检查 1：根目录 data/openclaw/growth_tracking/ 不应有新写入
if [ -d "$ROOT_PATH" ]; then
    echo "❌ 违规：根目录 $ROOT_PATH 仍存在（应全部迁移到 skill 子目录）"
    ls -la "$ROOT_PATH" | head -10
    violation_count=$((violation_count + 1))
else
    echo "✅ 通过：根目录 $ROOT_PATH 已不存在"
fi

# 检查 2：skill 子目录应为权威路径
if [ -d "$SKILL_PATH" ]; then
    echo "✅ 通过：skill 子目录 $SKILL_PATH 存在"
    file_count=$(ls "$SKILL_PATH" 2>/dev/null | wc -l)
    echo "   含 $file_count 个文件"
else
    echo "❌ 违规：skill 子目录 $SKILL_PATH 不存在"
    violation_count=$((violation_count + 1))
fi

# 检查 3：本日 growth_tracking 写入路径
today=$(date +%Y-%m-%d)
skill_today="$SKILL_PATH/${today}.json"
root_today="$ROOT_PATH/${today}.json"

if [ -f "$root_today" ]; then
    echo "❌ 违规：今日 ${today}.json 写在根目录 $root_today"
    violation_count=$((violation_count + 1))
elif [ -f "$skill_today" ]; then
    echo "✅ 通过：今日 ${today}.json 在规范路径 $skill_today"
else
    echo "⚠️  警告：今日 ${today}.json 不存在（可能本轮未跑）"
fi

echo ""
echo "=== 验证结论 ==="
if [ $violation_count -gt 0 ]; then
    echo "❌ 发现 $violation_count 项违规 - 需修复后重新验证"
    exit 1
else
    echo "✅ ISSUE-064 已闭环 - 所有检查项通过"
    exit 0
fi
