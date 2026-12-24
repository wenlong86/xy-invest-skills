#!/bin/bash
# ========================================
# 验证脚本：ISSUE-053 submodule 内无 xy_inv_xxx 违规（兼容层在 workspace 根）
# ========================================
# 修改原因：小树删除 submodule 内 11 个软链（58995d1），但实际上 Python import
#          需要兼容层。本轮小龙补充了 workspace 根的兼容层。
# 解决方案：submodule 内无违规 = 真闭环；workspace 根可以有兼容软链（指向 submodule 内连字符子技能）
# 修改时间：2026-06-28 02:25
# 修改人：[xl]小龙
# 验证标准：
#   - submodule skills/ 下无 xy_inv_xxx（PROJ-007 规范）
#   - workspace 根 skills/ 下 xy_inv_xxx 都是软链接（指向 submodule 内的 xy-inv-xxx）
# ========================================

WORKSPACE="/root/.openclaw/workspace/skills/xy-investment-brain"
WORKSPACE_ROOT="/root/.openclaw/workspace"

echo "=== ISSUE-053 验证脚本（兼容层判定）==="
echo "验证时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo ""

FAILED=0

# 1. submodule 内部 skills/ 下无 xy_inv_xxx（PROJ-007 规范）
echo "[1/3] submodule 内部 skills/ 下无 xy_inv_xxx（PROJ-007 规范）"
SUBMODULE_VIOLATIONS=$(find "$WORKSPACE/skills" -maxdepth 1 -name "xy_inv_*" 2>/dev/null)
if [ -n "$SUBMODULE_VIOLATIONS" ]; then
    echo "❌ submodule 内仍有 xy_inv_xxx 违规:"
    echo "$SUBMODULE_VIOLATIONS"
    FAILED=$((FAILED + 1))
else
    echo "✅ submodule skills/ 下无 xy_inv_xxx 违规"
fi

echo ""

# 2. workspace 根 skills/ 下 xy_inv_xxx 都是软链接指向合规子技能
echo "[2/3] workspace 根 skills/ 下 xy_inv_xxx 都是软链接"
ROOT_XY_INV=$(find "$WORKSPACE_ROOT/skills" -maxdepth 1 -name "xy_inv_*" 2>/dev/null)
if [ -z "$ROOT_XY_INV" ]; then
    echo "❌ workspace 根 skills/ 下无任何 xy_inv_xxx（兼容层缺失，所有 import 将失败）"
    FAILED=$((FAILED + 1))
else
    echo "  兼容层清单："
    NON_SYMLINKS=""
    for f in $ROOT_XY_INV; do
        if [ -L "$f" ]; then
            TARGET=$(readlink "$f")
            if [[ "$TARGET" == *"xy-inv-"* ]]; then
                echo "  ✅ $(basename $f) -> $TARGET"
            else
                echo "  ⚠️ $(basename $f) -> $TARGET （非合规目标）"
                NON_SYMLINKS="$NON_SYMLINKS $f"
            fi
        else
            echo "  ❌ $(basename $f) 不是软链接（违规）"
            NON_SYMLINKS="$NON_SYMLINKS $f"
        fi
    done
    
    if [ -n "$NON_SYMLINKS" ]; then
        echo "  ❌ 部分兼容层不是合规软链接"
        FAILED=$((FAILED + 1))
    fi
fi

echo ""

# 3. 合规子技能目录完整
echo "[3/3] 11 个合规子技能目录完整"
MISSING=""
for skill in communication compliance growth learning market-data memory process report stock-analysis strategy tools; do
    if [ ! -e "${WORKSPACE}/skills/xy-inv-${skill}" ]; then
        echo "  ❌ xy-inv-${skill} 缺失"
        MISSING="$MISSING xy-inv-${skill}"
    fi
done

if [ -z "$MISSING" ]; then
    echo "✅ 11 个合规子技能目录完整"
else
    echo "❌ 缺失：$MISSING"
    FAILED=$((FAILED + 1))
fi

echo ""

if [ "$FAILED" -eq 0 ]; then
    echo "=== 验证全部通过：submodule 干净 + workspace 根兼容层完整 ==="
    exit 0
else
    echo "=== 验证失败：$FAILED 项 ==="
    exit 1
fi