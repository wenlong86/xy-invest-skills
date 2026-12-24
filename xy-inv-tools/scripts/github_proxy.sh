#!/bin/bash
#==============================================================================
# 向阳投资大脑 - GitHub代理配置脚本
#
# 功能：配置Git全局代理，当直连超时时自动切换到镜像
# 用法：bash scripts/network/setup_github_proxy.sh [enable|disable|status]
#
# 来源：SPECIAL_TASK_GITHUB_STABILITY.md
#==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# GitHub镜像列表（按优先级排序）
MIRRORS=(
    "https://gh-proxy.com/"
    "https://gh.llkk.cc/"
    "https://mirror.ghproxy.com/"
)

# 检测GitHub连通性
check_github() {
    local timeout=${1:-5}
    timeout $timeout curl -s --connect-timeout $timeout -o /dev/null https://github.com 2>/dev/null
    return $?
}

# 获取最佳镜像 (静默模式)
get_best_mirror() {
    for mirror in "${MIRRORS[@]}"; do
        if curl -s --connect-timeout 3 -o /dev/null "${mirror}https://github.com" 2>/dev/null; then
            echo "$mirror"
            return 0
        fi
    done
    return 1
}

# 启用直连模式
enable_direct() {
    echo -e "${BLUE}[1/2] 启用GitHub直连${NC}"
    
    # 移除所有镜像配置
    for mirror in "${MIRRORS[@]}"; do
        git config --global --unset url."${mirror}".insteadOf 2>/dev/null || true
    done
    # 设置直连
    git config --global --unset url."https://github.com/".insteadOf 2>/dev/null || true
    
    echo -e "${GREEN}✅ 已切换到GitHub直连模式${NC}"
    git config --global --get-all url.insteadof 2>/dev/null || echo "  (无代理配置)"
}

# 启用代理模式
enable_proxy() {
    local mirror=${1:-""}
    
    if [[ -z "$mirror" ]]; then
        mirror=$(get_best_mirror) || {
            echo -e "${RED}❌ 无法获取可用镜像${NC}"
            return 1
        }
    fi
    
    echo -e "${BLUE}[1/2] 配置GitHub镜像代理${NC}"
    echo "  使用镜像: $mirror"
    
    # 启用代理
    git config --global url."${mirror}".insteadOf "https://github.com/"
    git config --global url."${mirror}".insteadOf "https://gist.github.com/"
    
    echo -e "${GREEN}✅ 代理已配置${NC}"
    echo -e "${YELLOW}当前代理配置：${NC}"
    git config --global --get-all url.insteadof
}

# 显示状态
show_status() {
    echo -e "${BLUE}GitHub代理状态${NC}"
    echo "================================"
    
    # 检测直连
    echo -n "直连GitHub: "
    if check_github 5; then
        echo -e "${GREEN}可达${NC}"
    else
        echo -e "${RED}不可达${NC}"
    fi
    
    # 显示代理配置
    echo -e "\n${YELLOW}Git代理配置：${NC}"
    local proxies=$(git config --global --get-all url.insteadof 2>/dev/null || echo "  (无)")
    if [[ -z "$proxies" ]]; then
        echo "  (无代理，使用直连)"
    else
        echo "$proxies"
    fi
    
    # 测试镜像
    echo -e "\n${YELLOW}镜像测速：${NC}"
    for mirror in "${MIRRORS[@]}"; do
        echo -n "  $mirror "
        start=$(date +%s.%N)
        if curl -s --connect-timeout 3 -o /dev/null "${mirror}https://github.com" 2>/dev/null; then
            end=$(date +%s.%N)
            elapsed=$(echo "$end - $start" | bc)
            echo -e "${GREEN}可用 (${elapsed}s)${NC}"
        else
            echo -e "${RED}不可用${NC}"
        fi
    done
}

# 智能切换
smart_switch() {
    echo -e "${BLUE}🔍 智能切换GitHub代理${NC}"
    echo "================================"
    
    # 先检测直连
    echo -n "检测直连... "
    if check_github 5; then
        echo -e "${GREEN}可达${NC}"
        
        # 检测速度
        start=$(date +%s.%N)
        curl -s --connect-timeout 5 -o /dev/null https://github.com
        end=$(date +%s.%N)
        elapsed=$(echo "$end - $start" | bc)
        
        if (( $(echo "$elapsed < 2" | bc -l) )); then
            echo -e "${GREEN}速度良好 (${elapsed}s)，保持直连${NC}"
            enable_direct
        else
            echo -e "${YELLOW}速度较慢 (${elapsed}s)，尝试切换镜像${NC}"
            enable_proxy
        fi
    else
        echo -e "${RED}不可达，切换到镜像${NC}"
        enable_proxy
    fi
}

# 主函数
usage() {
    echo "用法: $0 [enable|disable|status|smart|help]"
    echo ""
    echo "命令："
    echo "  enable   - 启用代理模式（自动选择最佳镜像）"
    echo "  disable  - 禁用代理，使用直连"
    echo "  status   - 显示当前状态"
    echo "  smart    - 智能切换（根据网络状况自动选择）"
    echo "  help     - 显示帮助"
}

# 主逻辑
case "${1:-help}" in
    enable)
        enable_proxy
        ;;
    disable)
        enable_direct
        ;;
    status)
        show_status
        ;;
    smart)
        smart_switch
        ;;
    help|*)
        usage
        ;;
esac