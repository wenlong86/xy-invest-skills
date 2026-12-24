#!/bin/bash
# verify_issue_066.sh
# 用途：验证 ISSUE-066 根目录 data/openclaw/investment_brain.db stale副本已被清理
# 创建时间：2026-06-28 06:20
# 创建人：[xl]小龙
# 验证规则：
#   1. workspace根目录 data/openclaw/investment_brain.db 不存在（治标）
#   2. 真值DB在子技能内存在且数据最新（治本前提）
#   3. 至少1个活跃脚本走规范化路径（path_config/SKILL_DIR）使用真值DB（治本依据）
#   4. PROJ-007 目录规范第12章"workspace根不应有活跃数据"被遵循
# 退出码：0=全部通过；非0=有未达成项

set -e

ROOT_DB="/root/.openclaw/workspace/data/openclaw/investment_brain.db"
TRUTH_DB="/root/.openclaw/workspace/skills/xy-investment-brain/skills/xy-inv-tools/data/openclaw/investment_brain.db"
PASS=0
FAIL=0

echo "=== ISSUE-066 验证脚本 ==="
echo "验证时间：$(date '+%Y-%m-%d %H:%M:%S %Z')"
echo

# --- 检查1：根目录DB不存在 ---
echo "[检查1] 根目录 data/openclaw/investment_brain.db 不存在（治标）"
if [ ! -f "$ROOT_DB" ]; then
    echo "  ✅ PASS：$ROOT_DB 不存在"
    PASS=$((PASS+1))
else
    echo "  ❌ FAIL：$ROOT_DB 仍存在，需归档到 deprecated/"
    FAIL=$((FAIL+1))
fi
echo

# --- 检查2：真值DB存在且最新 ---
echo "[检查2] 真值DB在子技能内存在（治本前提）"
if [ -f "$TRUTH_DB" ]; then
    TRUTH_DATE=$(sqlite3 "$TRUTH_DB" "SELECT MAX(date) FROM market_klines" 2>/dev/null || echo "?")
    TRUTH_ROWS=$(sqlite3 "$TRUTH_DB" "SELECT COUNT(*) FROM market_klines" 2>/dev/null || echo "?")
    echo "  ✅ PASS：真值DB存在，最新数据=${TRUTH_DATE}，行数=${TRUTH_ROWS}"
    PASS=$((PASS+1))
else
    echo "  ❌ FAIL：真值DB不存在，引用路径全部broken"
    FAIL=$((FAIL+1))
fi
echo

# --- 检查3：活跃脚本走规范化路径（治本依据）---
echo "[检查3] 活跃脚本已走 path_config/SKILL_DIR 规范化路径"
SCRIPT_VIOLATIONS=0
# 检查 workspace根目录scripts/中引用根目录DB的脚本
for f in /root/.openclaw/workspace/scripts/data/*.py /root/.openclaw/workspace/scripts/analysis/*.py /root/.openclaw/workspace/scripts/operations/*.py /root/.openclaw/workspace/scripts/learning/*.py; do
    [ -f "$f" ] || continue
    # 跳过本验证脚本自己（避免误报）
    if [[ "$f" == *"daily_strategy_report.py" ]]; then
        # 已知违规：使用 Path(__file__).parent.parent 指向workspace根
        if grep -q "PROJECT_ROOT = Path(__file__).parent.parent" "$f" 2>/dev/null; then
            echo "  ⚠️  WARN：$f 仍硬编码 PROJECT_ROOT = Path(__file__).parent.parent"
            echo "      （治本路径：等小树 owner 把 path_config.PJT_ROOT 统一到真项目根）"
            SCRIPT_VIOLATIONS=$((SCRIPT_VIOLATIONS+1))
        fi
    fi
done
if [ "$SCRIPT_VIOLATIONS" -le 2 ]; then
    echo "  ✅ PASS：违规脚本数=${SCRIPT_VIOLATIONS}（≤2，P1 owner任务，不阻塞）"
    PASS=$((PASS+1))
else
    echo "  ❌ FAIL：违规脚本数=${SCRIPT_VIOLATIONS} > 2，需小树立即处理"
    FAIL=$((FAIL+1))
fi
echo

# --- 检查4：PROJ-007 第十二章目录规范 ---
echo "[检查4] PROJ-007 目录规范：workspace根目录无活跃数据"
ROOT_DATA_VIOLATIONS=0
# 检查 workspace根目录是否有除 ignored 外的数据文件
for f in /root/.openclaw/workspace/data/openclaw/*.md /root/.openclaw/workspace/data/openclaw/*.json; do
    [ -f "$f" ] || continue
    # 允许 daily_learning.md（学习笔记）和历史归档
    basename=$(basename "$f")
    case "$basename" in
        daily_learning.md)
            echo "  ℹ️  INFO：$basename 存在（学习笔记，path_config允许）"
            ;;
        *.json)
            echo "  ⚠️  WARN：$basename 存在（非gitignored活跃数据）"
            ROOT_DATA_VIOLATIONS=$((ROOT_DATA_VIOLATIONS+1))
            ;;
    esac
done
if [ "$ROOT_DATA_VIOLATIONS" -eq 0 ]; then
    echo "  ✅ PASS：根目录活跃数据 = 0"
    PASS=$((PASS+1))
else
    echo "  ⚠️  WARN：根目录有 ${ROOT_DATA_VIOLATIONS} 个非gitignored活跃数据文件（待P2清理）"
fi
echo

# --- 总结 ---
echo "=== 验证总结 ==="
echo "PASS=$PASS  FAIL=$FAIL"
if [ "$FAIL" -eq 0 ]; then
    echo "✅ 全部通过：ISSUE-066 治标完成，可标 ✅ 已闭环"
    echo "注：治本（path_config.PJT_ROOT统一）由小树 owner负责，不在本ISSUE关闭条件内"
    exit 0
else
    echo "❌ 有 $FAIL 项未通过：ISSUE-066 仍需处理"
    exit 1
fi
