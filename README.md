# RAG 系统

基于 Elasticsearch 和本地 LLM (Ollama) 的检索增强生成 (RAG) 系统。

## 功能特性

- 📄 支持多种文档格式（PDF, Word, TXT, Markdown）
- 🔍 智能向量检索
- 💬 本地 LLM 问答生成（使用 Ollama）
- 📊 引用来源展示
- 🎯 支持多种检索方法（向量、关键词、混合）
- 🚀 FastAPI 高性能接口

## 系统架构

```
用户 ──▶ FastAPI API ──▶ Elasticsearch (向量检索)
                          │
                          ▼
                    本地 LLM (Ollama)
```

## 技术栈

- **Web 框架**: FastAPI
- **向量数据库**: Elasticsearch 8+
- **本地 LLM**: Ollama (Llama3 / Qwen2)
- **嵌入模型**: sentence-transformers
- **语言**: Python 3.9+

## 快速开始

### 自动安装

```bash
# 克隆或进入项目目录
cd rag-system

# 运行自动安装脚本
chmod +x setup.sh
./setup.sh
```

安装脚本会自动：
- 检查 Python 版本
- 安装/检查 Docker
- 安装/检查 Ollama
- 下载 Llama3 模型
- 创建 Python 虚拟环境
- 安装所有依赖
- 启动 Elasticsearch

### 手动安装

如果需要手动安装，请按以下步骤：

#### 1. 安装 Docker

**macOS**:
- 访问 https://www.docker.com/products/docker-desktop
- 下载并安装 Docker Desktop

**Linux**:
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
```

#### 2. 安装 Ollama

**macOS**:
```bash
brew install ollama
```

**Linux**:
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

#### 3. 下载 LLM 模型

```bash
ollama pull llama3  # 或 qwen2, mistral 等
```

#### 4. 安装 Python 依赖

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 5. 配置环境变量

```bash
cp .env.example .env
# 根据需要编辑 .env 文件
```

#### 6. 启动 Elasticsearch

```bash
docker-compose up -d
```

## 启动服务

```bash
# 使用启动脚本
chmod +x start.sh
./start.sh

# 或手动启动
source venv/bin/activate
python -m app.main
```

服务将在 http://localhost:8000 启动

## API 文档

启动服务后，访问以下地址查看交互式 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API 使用示例

### 1. 健康检查

```bash
curl http://localhost:8000/health
```

### 2. 上传文档

```bash
curl -X POST "http://localhost:8000/api/documents/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@your_document.pdf"
```

### 3. 问答

```bash
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "你的问题",
    "top_k": 3,
    "method": "vector"
  }'
```

### 4. 获取文档统计

```bash
curl http://localhost:8000/api/documents/stats
```

### 5. 清空所有文档

```bash
curl -X DELETE http://localhost:8000/api/documents/clear
```

## 配置说明

编辑 `.env` 文件可以调整以下配置：

```env
# Elasticsearch 配置
ES_HOST=http://localhost:9200
ES_INDEX=rag_documents
ES_VECTOR_DIM=384

# Ollama 配置
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3

# 嵌入模型配置
EMBEDDING_MODEL=paraphrase-multilingual-MiniLM-L12-v2
EMBEDDING_DEVICE=cpu

# 文档处理配置
CHUNK_SIZE=500
CHUNK_OVERLAP=50
TOP_K=3
```

## 支持的文件格式

- PDF (`.pdf`)
- Word (`.docx`, `.doc`)
- 纯文本 (`.txt`)
- Markdown (`.md`)

## 检索方法

系统支持三种检索方法：

1. **vector** (向量检索): 使用向量相似度检索
2. **keyword** (关键词检索): 使用全文搜索
3. **hybrid** (混合检索): 结合向量和关键词检索

## 项目结构

```
rag-system/
├── app/
│   ├── api/           # API 路由
│   ├── core/          # 核心模块（加载、分割、向量化、检索、生成）
│   ├── db/            # 数据库客户端
│   ├── utils/         # 工具函数
│   └── main.py        # 主程序
├── data/              # 数据目录
├── logs/              # 日志目录
├── tests/             # 测试文件
├── requirements.txt   # Python 依赖
├── docker-compose.yml # Docker 编排
├── setup.sh          # 自动安装脚本
├── start.sh          # 启动脚本
└── .env              # 配置文件
```

## 常见问题

### Q: Ollama 连接失败？

**A**: 检查 Ollama 是否正在运行：

```bash
# macOS
open -a Ollama

# Linux
ollama serve
```

### Q: Elasticsearch 连接失败？

**A**: 检查 Docker 和 Elasticsearch 容器状态：

```bash
docker ps
docker-compose logs
```

### Q: 模型下载速度慢？

**A**: 可以使用国内镜像或手动下载模型后放置到 Ollama 模型目录

### Q: 内存不足？

**A**:
1. 使用更小的模型（如 `llama3:8b` 而不是 `llama3:70b`）
2. 减小 `CHUNK_SIZE` 配置
3. 增加系统内存

## 开发

### 运行测试

```bash
source venv/bin/activate
pytest tests/
```

### 日志

日志文件位于 `logs/app.log`

## 许可证

MIT License

## 更新日志

### v1.0.0 (2025-02-25)
- 初始版本发布
- 支持基本的文档上传和问答功能
- 集成 Elasticsearch 和 Ollama
