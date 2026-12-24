#!/bin/bash
#==============================================================================
# 向阳投资大脑 - 网络健康检测脚本
# 
# 功能：检测各类数据源连通性，记录日志，异常告警
# 用法：bash scripts/network/health_check.sh
#
# 来源：SPECIAL_TASK_3_NETWORK_STABILITY.md 发现10
#==============================================================================

# 不使用set -e，手动控制退出码

# 配置
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
LOG_DIR="$PROJECT_DIR/data/hermes/logs"
mkdir -p "$LOG_DIR"

LOG_FILE="$LOG_DIR/health_check_$(date +%Y%m%d).log"
MAX_LATENCY_MS=3000  # 超过3秒认为慢

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log() {
    local level=$1
    local msg=$2
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] [$level] $msg" >> "$LOG_FILE"
    case $level in
        ERROR)   echo -e "${RED}[$level] $msg${NC}" ;;
        WARN)    echo -e "${YELLOW}[$level] $msg${NC}" ;;
        SUCCESS) echo -e "${GREEN}[$level] $msg${NC}" ;;
        *)       echo "[$level] $msg" ;;
    esac
}

# 单个URL检测
check_url() {
    local name=$1
    local url=$2
    local timeout=${3:-5}
    local start=$(date +%s%3N)
    local http_code=""
    
    http_code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout $timeout "$url" 2>/dev/null || echo "000")
    local end=$(date +%s%3N)
    local latency=$((end - start))
    
    if [[ "$http_code" == "200" ]]; then
        if [[ $latency -gt $MAX_LATENCY_MS ]]; then
            log "WARN" "$name (${url}) - HTTP 200 but slow: ${latency}ms"
            return 1
        else
            log "SUCCESS" "$name (${url}) - OK: ${latency}ms"
            return 0
        fi
    else
        log "ERROR" "$name (${url}) - HTTP $http_code"
        return 1
    fi
}

# 检测数据源类别
check_category() {
    local category=$1
    local status=0
    
    log "INFO" "========== 检测 $category =========="
    
    case $category in
        "金融API")
            check_url "东方财富行情" "https://push2.eastmoney.com" 5
            ((status += $?))
            check_url "腾讯行情API" "https://qt.gtimg.cn/q=sh600519" 5
            ((status += $?))
            check_url "东方财富数据API" "https://datacenter.eastmoney.com" 5
            ((status += $?))
            ;;
        "包管理")
            check_url "PyPI腾讯镜像" "https://mirrors.tencentyun.com/pypi" 5
            ((status += $?))
            check_url "NPM腾讯镜像" "https://mirrors.tencentyun.com/npm" 5
            ((status += $?))
            ;;
        "代码托管")
            check_url "GitHub" "https://github.com" 8
            ((status += $?))
            ;;
        "DNS")
            # 使用host命令，timeout控制
            local dns_result=$(timeout 5 host github.com 2>/dev/null | head -1 || echo "FAIL")
            if [[ "$dns_result" != "FAIL" && -n "$dns_result" ]]; then
                log "SUCCESS" "DNS解析: $dns_result"
            else
                log "ERROR" "DNS解析 github.com 失败"
                ((status += 1))
            fi
            ;;
        *)
            log "ERROR" "未知类别: $category"
            ((status += 1))
            ;;
    esac
    
    return $status
}

# 主流程
main() {
    log "INFO" "========== 网络健康检测开始 =========="
    log "INFO" "日志文件: $LOG_FILE"
    
    local total_status=0
    
    check_category "DNS"
    status=$?
    [[ $status -ne 0 ]] && ((total_status += status)) || true
    
    # 2. 代码托管（GitHub等）
    check_category "代码托管"
    status=$?
    [[ $status -ne 0 ]] && ((total_status += status)) || true
    
    # 3. 包管理镜像
    check_category "包管理"
    status=$?
    [[ $status -ne 0 ]] && ((total_status += status)) || true
    
    # 4. 金融API
    check_category "金融API"
    status=$?
    [[ $status -ne 0 ]] && ((total_status += status)) || true
    
    # 总结
    log "INFO" "========== 检测完成 =========="
    if [[ $total_status -eq 0 ]]; then
        log "SUCCESS" "所有检测通过 (状态码: $total_status)"
    else
        log "ERROR" "检测到 $total_status 个问题，请检查日志"
    fi
    
    return $total_status
}

# 如果直接运行此脚本
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi