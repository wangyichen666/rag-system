#!/bin/bash

# RAG 系统安装脚本
# 此脚本会检查并安装必要的软件和依赖

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查命令是否存在
check_command() {
    if command -v $1 &> /dev/null; then
        return 0
    else
        return 1
    fi
}

# 检查 Python 版本
check_python() {
    log_info "检查 Python 版本..."

    if check_command python3; then
        PYTHON_VERSION=$(python3 --version | awk '{print $2}')
        PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
        PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

        if [ $PYTHON_MAJOR -eq 3 ] && [ $PYTHON_MINOR -ge 9 ]; then
            log_success "Python 版本: $PYTHON_VERSION"
            return 0
        else
            log_error "Python 版本过低 (需要 3.9+), 当前: $PYTHON_VERSION"
            return 1
        fi
    else
        log_error "未找到 Python 3"
        return 1
    fi
}

# 检查并安装 Docker
check_docker() {
    log_info "检查 Docker..."

    if check_command docker; then
        DOCKER_VERSION=$(docker --version)
        log_success "Docker 已安装: $DOCKER_VERSION"

        # 检查 Docker 是否运行
        if docker info &> /dev/null; then
            log_success "Docker 正在运行"
            return 0
        else
            log_warning "Docker 已安装但未运行"
            log_info "请启动 Docker 后再试: sudo systemctl start docker"
            return 1
        fi
    else
        log_warning "Docker 未安装"
        log_info "正在安装 Docker..."

        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            log_info "请访问 https://www.docker.com/products/docker-desktop 下载并安装 Docker Desktop for Mac"
            return 1
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            # Linux
            curl -fsSL https://get.docker.com -o get-docker.sh
            sudo sh get-docker.sh
            sudo usermod -aG docker $USER
            log_success "Docker 安装完成，请注销并重新登录后运行脚本"
            rm get-docker.sh
            return 1
        else
            log_error "不支持的操作系统: $OSTYPE"
            return 1
        fi
    fi
}

# 检查并安装 Ollama
check_ollama() {
    log_info "检查 Ollama..."

    if check_command ollama; then
        OLLAMA_VERSION=$(ollama --version)
        log_success "Ollama 已安装: $OLLAMA_VERSION"

        # 检查服务是否运行
        if ollama list &> /dev/null; then
            log_success "Ollama 服务正在运行"
            return 0
        else
            log_warning "Ollama 已安装但服务未运行"
            log_info "正在启动 Ollama 服务..."

            if [[ "$OSTYPE" == "darwin"* ]]; then
                # macOS
                open -a Ollama
                sleep 5
            else
                # Linux
                ollama serve &
                sleep 5
            fi

            if ollama list &> /dev/null; then
                log_success "Ollama 服务启动成功"
            else
                log_error "Ollama 服务启动失败，请手动启动"
                return 1
            fi
        fi
    else
        log_warning "Ollama 未安装"
        log_info "正在安装 Ollama..."

        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            if check_command brew; then
                brew install ollama
            else
                # 使用安装脚本
                curl -fsSL https://ollama.com/install.sh | sh
            fi
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            # Linux
            curl -fsSL https://ollama.com/install.sh | sh
        else
            log_error "不支持的操作系统: $OSTYPE"
            return 1
        fi

        # 等待安装完成
        sleep 3

        # 验证安装
        if check_command ollama; then
            log_success "Ollama 安装成功"
            return 0
        else
            log_error "Ollama 安装失败"
            return 1
        fi
    fi
}

# 下载 Ollama 模型
download_ollama_model() {
    local MODEL="${1:-llama3}"
    log_info "检查 Ollama 模型: $MODEL"

    # 检查模型是否已下载
    if ollama list | grep -q "^$MODEL "; then
        log_success "模型 $MODEL 已下载"
        return 0
    else
        log_info "正在下载模型 $MODEL (这可能需要一些时间)..."
        ollama pull $MODEL
        log_success "模型 $MODEL 下载完成"
        return 0
    fi
}

# 创建虚拟环境
create_venv() {
    log_info "创建 Python 虚拟环境..."

    if [ -d "venv" ]; then
        log_warning "虚拟环境已存在"
        read -p "是否重新创建? (y/n): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf venv
            log_info "正在创建新的虚拟环境..."
            python3 -m venv venv
            log_success "虚拟环境创建成功"
        else
            log_info "使用现有虚拟环境"
        fi
    else
        python3 -m venv venv
        log_success "虚拟环境创建成功"
    fi
}

# 安装 Python 依赖
install_python_deps() {
    log_info "安装 Python 依赖..."

    # 激活虚拟环境
    if [[ "$OSTYPE" == "darwin"* ]]; then
        source venv/bin/activate
    else
        source venv/bin/activate
    fi

    # 升级 pip
    log_info "升级 pip..."
    pip install --upgrade pip

    # 安装依赖
    log_info "正在安装依赖包..."
    pip install -r requirements.txt

    log_success "Python 依赖安装完成"
}

# 创建配置文件
create_env_file() {
    if [ ! -f ".env" ]; then
        log_info "创建 .env 配置文件..."
        cp .env.example .env
        log_success "配置文件创建完成，请根据需要修改 .env 文件"
    else
        log_info ".env 配置文件已存在"
    fi
}

# 启动 Elasticsearch
start_elasticsearch() {
    log_info "检查 Elasticsearch 容器..."

    if docker ps | grep -q "rag_elasticsearch"; then
        log_success "Elasticsearch 容器已在运行"
        return 0
    elif docker ps -a | grep -q "rag_elasticsearch"; then
        log_info "启动已存在的 Elasticsearch 容器..."
        docker start rag_elasticsearch
        log_success "Elasticsearch 容器启动成功"
        return 0
    else
        log_info "启动 Elasticsearch (Docker Compose)..."
        docker-compose up -d

        # 等待 Elasticsearch 启动
        log_info "等待 Elasticsearch 启动..."
        for i in {1..30}; do
            if curl -s http://localhost:9200 &> /dev/null; then
                log_success "Elasticsearch 启动成功"
                return 0
            fi
            sleep 2
            echo -n "."
        done

        log_error "Elasticsearch 启动超时"
        return 1
    fi
}

# 运行测试
run_test() {
    log_info "运行系统测试..."

    # 激活虚拟环境
    source venv/bin/activate

    # 测试 Elasticsearch 连接
    log_info "测试 Elasticsearch 连接..."
    if curl -s http://localhost:9200 &> /dev/null; then
        log_success "Elasticsearch 连接正常"
    else
        log_error "Elasticsearch 连接失败"
        return 1
    fi

    # 测试 Ollama
    log_info "测试 Ollama..."
    if ollama list &> /dev/null; then
        log_success "Ollama 连接正常"
    else
        log_error "Ollama 连接失败"
        return 1
    fi

    log_success "所有测试通过！"
}

# 显示使用说明
show_usage() {
    echo ""
    echo "========================================"
    echo "         RAG 系统安装完成！"
    echo "========================================"
    echo ""
    echo "启动服务："
    echo "  1. 激活虚拟环境："
    echo "     source venv/bin/activate"
    echo ""
    echo "  2. 启动 API 服务："
    echo "     python -m app.main"
    echo ""
    echo "  3. 访问 API 文档："
    echo "     http://localhost:8000/docs"
    echo ""
    echo "管理 Elasticsearch："
    echo "  启动: docker-compose up -d"
    echo "  停止: docker-compose down"
    echo ""
    echo "管理 Ollama："
    echo "  查看模型: ollama list"
    echo "  下载模型: ollama pull <model_name>"
    echo ""
    echo "========================================"
}

# 主函数
main() {
    echo ""
    echo "========================================"
    echo "       RAG 系统自动安装脚本"
    echo "========================================"
    echo ""

    # 检查 Python
    if ! check_python; then
        log_error "Python 环境检查失败"
        exit 1
    fi

    # 检查 Docker
    if ! check_docker; then
        log_error "Docker 环境检查失败，请安装 Docker 后重试"
        exit 1
    fi

    # 检查 Ollama
    check_ollama

    # 下载模型
    if check_command ollama; then
        download_ollama_model "llama3"
    fi

    # 创建虚拟环境
    create_venv

    # 安装 Python 依赖
    install_python_deps

    # 创建配置文件
    create_env_file

    # 启动 Elasticsearch
    start_elasticsearch

    # 运行测试
    run_test

    # 显示使用说明
    show_usage
}

# 运行主函数
main
