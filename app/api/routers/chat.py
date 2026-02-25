"""问答 API 路由"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
from app.core.retriever import Retriever
from app.core.generator import Generator
from app.config import settings
from app.utils.logger import logger

router = APIRouter(prefix="/chat", tags=["问答"])

retriever = Retriever()
generator = Generator()


class ChatRequest(BaseModel):
    """问答请求"""
    question: str = Field(..., description="用户问题", min_length=1)
    top_k: Optional[int] = Field(default=3, ge=1, le=10, description="检索的文档数量")
    method: Optional[str] = Field(
        default="vector",
        description="检索方法: vector, keyword, hybrid"
    )


class Source(BaseModel):
    """来源信息"""
    text: str = Field(..., description="文档内容")
    source: str = Field(..., description="文档来源")
    score: Optional[float] = Field(None, description="相似度分数")


class ChatResponse(BaseModel):
    """问答响应"""
    answer: str = Field(..., description="生成的回答")
    sources: List[Source] = Field(default_factory=list, description="参考来源")
    method: str = Field(..., description="使用的检索方法")


@router.post("/query", response_model=ChatResponse)
async def query(request: ChatRequest):
    """
    问答接口

    - **question**: 用户问题
    - **top_k**: 检索的文档数量（1-10）
    - **method**: 检索方法（vector/keyword/hybrid）
    """
    try:
        logger.info(f"收到问题: {request.question[:50]}...")

        # 验证检索方法
        valid_methods = ["vector", "keyword", "hybrid"]
        if request.method not in valid_methods:
            request.method = "vector"
            logger.warning(f"无效的检索方法，使用默认值: vector")

        # 检索相关文档
        context_docs = retriever.retrieve(
            request.question,
            top_k=request.top_k,
            method=request.method
        )

        if not context_docs:
            logger.info("未检索到相关文档")
            return ChatResponse(
                answer="抱歉，知识库中没有找到相关信息。请尝试上传相关文档或换个问题。",
                sources=[],
                method=request.method
            )

        logger.info(f"检索到 {len(context_docs)} 个相关文档")

        # 生成回答
        answer = generator.generate(request.question, context_docs)

        # 格式化来源
        sources = [
            Source(
                text=doc["text"][:200] + "..." if len(doc["text"]) > 200 else doc["text"],
                source=doc.get("source", "未知来源"),
                score=doc.get("score", 0.0)
            )
            for doc in context_docs
        ]

        logger.info("回答生成成功")

        return ChatResponse(
            answer=answer,
            sources=sources,
            method=request.method
        )

    except ConnectionError as e:
        logger.error(f"连接错误: {e}")
        raise HTTPException(
            status_code=503,
            detail="Ollama 服务不可用，请检查 Ollama 是否启动"
        )
    except TimeoutError as e:
        logger.error(f"超时错误: {e}")
        raise HTTPException(status_code=504, detail="请求超时，请稍后重试")
    except Exception as e:
        logger.error(f"问答失败: {e}")
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态")
    services: dict = Field(..., description="各服务状态")


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    services = {}

    # 检查 Elasticsearch
    es_healthy = retriever.es_client.health_check()
    services["elasticsearch"] = "healthy" if es_healthy else "unhealthy"

    # 检查 Ollama
    ollama_healthy = generator._check_ollama_available()
    services["ollama"] = "healthy" if ollama_healthy else "unhealthy"

    # 检查模型
    model_available = generator._check_model_available()
    services["model"] = "available" if model_available else "not available"

    # 总体状态
    all_healthy = all([
        es_healthy,
        ollama_healthy,
        model_available
    ])

    return HealthResponse(
        status="healthy" if all_healthy else "degraded",
        services=services
    )
