#!/bin/bash

# RAG 系统停止脚本

echo "停止 RAG 系统..."

# 停止 Elasticsearch
echo "停止 Elasticsearch..."
docker-compose down

echo "RAG 系统已停止"
