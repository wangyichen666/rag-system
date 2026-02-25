"""RAG 系统 FastAPI 主程序"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.config import settings
from app.utils import setup_logger, setup_directories
from app.db import ESClient
from app.api.routers import document, chat
import uvicorn

# 设置日志和目录
logger = setup_logger()
setup_directories()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("正在启动 RAG 系统...")

    # 检查 Elasticsearch 连接
    try:
        es_client = ESClient()
        if es_client.health_check():
            logger.info("Elasticsearch 连接成功")
        else:
            logger.warning("Elasticsearch 连接异常")
    except Exception as e:
        logger.error(f"Elasticsearch 连接失败: {e}")

    logger.info("RAG 系统启动完成")
    yield

    # 关闭时执行
    logger.info("RAG 系统正在关闭...")


# 创建 FastAPI 应用
app = FastAPI(
    title="RAG 系统",
    description="基于 Elasticsearch 和本地 LLM 的检索增强生成系统",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(",") if settings.CORS_ORIGINS != "*" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(document.router)
app.include_router(chat.router)


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "RAG 系统已启动",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/chat/health"
    }


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "RAG API"
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD,
        log_level=settings.LOG_LEVEL.lower()
    )
