#!/bin/bash
#==============================================================================
# 向阳投资大脑 - 一键网络配置脚本
#
# 功能：配置DNS、pip镜像、npm镜像、Git加速等
# 用法：bash scripts/network/setup_network.sh
#
# 来源：SPECIAL_TASK_3_NETWORK_STABILITY.md 发现6
#==============================================================================

set -e

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}向阳投资大脑 - 网络配置工具${NC}"
echo -e "${BLUE}========================================${NC}"

# 检查是否为root（DNS配置需要）
IS_ROOT=false
if [[ $EUID -eq 0 ]]; then
    IS_ROOT=true
fi

# 1. DNS配置
configure_dns() {
    echo ""
    echo -e "${YELLOW}[1/5] DNS配置${NC}"
    
    if [[ -f /etc/resolv.conf ]]; then
        echo "当前DNS配置："
        cat /etc/resolv.conf | grep nameserver
    fi
    
    if [[ "$IS_ROOT" == true ]]; then
        # 腾讯DNS(主) + 阿里DNS(备)
        echo "nameserver 119.29.29.29" > /etc/resolv.conf
        echo "nameserver 223.5.5.5" >> /etc/resolv.conf
        echo -e "${GREEN}✅ DNS已配置：腾讯DNS(主) + 阿里DNS(备)${NC}"
    else
        echo -e "${YELLOW}⚠️ 需要root权限修改DNS，跳过（当前用户：$(whoami)）${NC}"
        echo "  如需配置，请运行：sudo bash scripts/network/setup_network.sh"
    fi
}

# 2. pip镜像
configure_pip() {
    echo ""
    echo -e "${YELLOW}[2/5] PIP镜像配置${NC}"
    
    pip config set global.index-url http://mirrors.tencentyun.com/pypi/simple 2>/dev/null || true
    pip config set global.trusted-host mirrors.tencentyun.com 2>/dev/null || true
    
    echo "当前pip配置："
    pip config list 2>/dev/null || echo "无法读取pip配置"
    
    echo -e "${GREEN}✅ PIP镜像已配置（腾讯云）${NC}"
}

# 3. npm镜像
configure_npm() {
    echo ""
    echo -e "${YELLOW}[3/5] NPM镜像配置${NC}"
    
    npm config set registry https://mirrors.tencentyun.com/npm/ 2>/dev/null || true
    
    echo "当前npm配置："
    npm config get registry 2>/dev/null || echo "无法读取npm配置"
    
    echo -e "${GREEN}✅ NPM镜像已配置（腾讯云）${NC}"
}

# 4. Git配置
configure_git() {
    echo ""
    echo -e "${YELLOW}[4/5] Git配置${NC}"
    
    # 扩大缓冲区
    git config --global http.postBuffer 524288000 2>/dev/null || true
    
    # Git超时
    git config --global http.lowSpeedLimit 1000 2>/dev/null || true
    git config --global http.lowSpeedTime 60 2>/dev/null || true
    
    # 取消代理（如果有）
    git config --global --unset http.proxy 2>/dev/null || true
    git config --global --unset https.proxy 2>/dev/null || true
    
    echo "当前Git配置："
    git config --list 2>/dev/null | grep -E "http\.|postBuffer" || echo "无特殊配置"
    
    echo -e "${GREEN}✅ Git配置完成${NC}"
}

# 5. 环境变量（写入bashrc）
configure_env() {
    echo ""
    echo -e "${YELLOW}[5/5] 环境变量配置${NC}"
    
    local bashrc="$HOME/.bashrc"
    local env_marker="# 向阳投资大脑网络配置"
    
    # 检查是否已添加
    if grep -q "$env_marker" "$bashrc" 2>/dev/null; then
        echo -e "${GREEN}✅ 环境变量已配置（跳过）${NC}"
        return
    fi
    
    # 添加环境变量
    cat >> "$bashrc" << 'EOF'

# 向阳投资大脑网络配置
export REQUEST_TIMEOUT=15
export REQUEST_RETRIES=3
export PYTHONUNBUFFERED=1
EOF
    
    echo -e "${GREEN}✅ 环境变量已添加（请运行: source ~/.bashrc）${NC}"
}

# 健康检测
health_check() {
    echo ""
    echo -e "${YELLOW}[健康检测]${NC}"
    
    local test_url="https://pypi.org/simple/requests/"
    local http_code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout 10 "$test_url" 2>/dev/null || echo "000")
    
    if [[ "$http_code" == "200" ]]; then
        echo -e "${GREEN}✅ PyPI访问正常（HTTP $http_code）${NC}"
    else
        echo -e "${RED}❌ PyPI访问异常（HTTP $http_code）${NC}"
    fi
    
    test_url="https://github.com"
    http_code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout 10 "$test_url" 2>/dev/null || echo "000")
    if [[ "$http_code" == "200" ]]; then
        echo -e "${GREEN}✅ GitHub访问正常（HTTP $http_code）${NC}"
    else
        echo -e "${RED}❌ GitHub访问异常（HTTP $http_code）${NC}"
    fi
}

# 主流程
main() {
    configure_dns
    configure_pip
    configure_npm
    configure_git
    configure_env
    health_check
    
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${GREEN}✅ 网络配置完成！${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
    echo "建议测试命令："
    echo "  pip install requests"
    echo "  npm install axios"
    echo "  git clone https://github.com/..."
}

main "$@"