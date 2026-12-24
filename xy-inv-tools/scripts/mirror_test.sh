#!/bin/bash
#==============================================================================
# 向阳投资大脑 - 镜像站可用性测试脚本
#
# 功能：测试各镜像站的响应速度和可用性，输出最优推荐
# 用法：bash scripts/network/mirror_test.sh
#
# 来源：SPECIAL_TASK_3_NETWORK_STABILITY.md 发现2
#==============================================================================

set -e

# 配置
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
MAX_LATENCY_MS=5000  # 超过5秒认为不可用
MIN_SUCCESS_RATE=60  # 最低成功率要求

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}镜像站可用性测试${NC}"
echo -e "${BLUE}========================================${NC}"

# 测试函数
test_mirror() {
    local name=$1
    local url=$2
    local test_count=${3:-3}
    local timeout=${4:-5}
    
    local successes=0
    local total_ms=0
    local min_ms=99999
    local max_ms=0
    
    for i in $(seq 1 $test_count); do
        local start=$(date +%s%3N)
        local http_code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout $timeout "$url" 2>/dev/null || echo "000")
        local end=$(date +%s%3N)
        local latency=$((end - start))
        
        if [[ "$http_code" == "200" || "$http_code" == "301" || "$http_code" == "302" ]]; then
            ((successes++))
            total_ms=$((total_ms + latency))
            [[ $latency -lt $min_ms ]] && min_ms=$latency
            [[ $latency -gt $max_ms ]] && max_ms=$latency
        fi
    done
    
    local success_rate=$((successes * 100 / test_count))
    local avg_ms=0
    [[ $successes -gt 0 ]] && avg_ms=$((total_ms / successes))
    
    printf "%-25s | %3d%% | %5dms avg | %4d~%4dms\n" "$name" "$success_rate" "$avg_ms" "$min_ms" "$max_ms"
}

# 测试类别
test_category() {
    local category=$1
    echo ""
    echo -e "${YELLOW}[$category]${NC}"
    echo "-------------------------------------------"
    printf "%-25s | %6s | %11s | %9s\n" "镜像站" "成功率" "平均延迟" "范围"
    echo "-------------------------------------------"
}

# 1. PyPI镜像
test_category "PyPI镜像"
test_mirror "腾讯云" "https://mirrors.tencentyun.com/pypi/simple/requests/"
test_mirror "清华" "https://pypi.tuna.tsinghua.edu.cn/simple/requests/"
test_mirror "阿里云" "https://mirrors.aliyun.com/pypi/simple/requests/"
test_mirror "官方PyPI" "https://pypi.org/simple/requests/"

# 2. NPM镜像
test_category "NPM镜像"
test_mirror "腾讯云" "https://mirrors.tencentyun.com/npm/"
test_mirror "淘宝" "https://registry.npmmirror.com/"
test_mirror "官方NPM" "https://registry.npmjs.org/"

# 3. GitHub镜像
test_category "GitHub镜像"
test_mirror "GitHub直连" "https://github.com"
test_mirror "ghproxy" "https://ghproxy.com/https://github.com"
test_mirror "fastgit" "https://hub.fastgit.xyz/"
test_mirror "nuaa镜像" "https://hub.nuaa.cf/"

# 4. Docker镜像
test_category "Docker镜像"
test_mirror "腾讯云Docker" "https://mirrors.tencentyun.com/docker-engine"
test_mirror "中科大Docker" "https://docker.mirrors.ustc.edu.cn"
test_mirror "Docker Hub" "https://hub.docker.com"

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}测试完成，建议优先使用绿色行${NC}"
echo -e "${BLUE}========================================${NC}"