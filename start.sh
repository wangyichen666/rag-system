#!/bin/bash

# RAG 系统启动脚本

set -e

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}       启动 RAG 系统${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "虚拟环境不存在，请先运行 ./setup.sh 安装"
    exit 1
fi

# 激活虚拟环境
source venv/bin/activate

# 检查配置文件
if [ ! -f ".env" ]; then
    echo "配置文件 .env 不存在，从 .env.example 创建..."
    cp .env.example .env
fi

# 检查 Elasticsearch
echo "检查 Elasticsearch..."
if ! curl -s http://localhost:9200 &> /dev/null; then
    echo "Elasticsearch 未运行，正在启动..."
    docker-compose up -d

    # 等待启动
    echo "等待 Elasticsearch 启动..."
    for i in {1..30}; do
        if curl -s http://localhost:9200 &> /dev/null; then
            echo -e "${GREEN}Elasticsearch 启动成功${NC}"
            break
        fi
        sleep 2
        echo -n "."
    done
    echo ""
else
    echo -e "${GREEN}Elasticsearch 正在运行${NC}"
fi

# 检查 Ollama
echo "检查 Ollama..."
if ! ollama list &> /dev/null; then
    echo "Ollama 未运行，请手动启动 Ollama"
    echo "macOS: open -a Ollama"
    echo "Linux: ollama serve"
    exit 1
else
    echo -e "${GREEN}Ollama 正在运行${NC}"
fi

# 启动 API 服务
echo ""
echo -e "${GREEN}启动 API 服务...${NC}"
echo "API 文档: http://localhost:8000/docs"
echo ""

python -m app.main
