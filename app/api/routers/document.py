"""文档管理 API 路由"""
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List
import uuid
from pathlib import Path
from app.core.document_loader import DocumentLoader
from app.core.text_splitter import TextSplitter
from app.core.embedder import Embedder
from app.db.es_client import ESClient
from app.utils.logger import logger

router = APIRouter(prefix="/documents", tags=["文档管理"])

text_splitter = TextSplitter()
embedder = Embedder()
es_client = ESClient()


class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    message: str
    filename: str
    chunks: int
    doc_id: str


class DocumentStatsResponse(BaseModel):
    """文档统计响应"""
    index: str
    document_count: int
    index_size: int


async def process_document(file_path: str, filename: str):
    """后台处理文档"""
    try:
        logger.info(f"开始处理文档: {filename}")

        # 加载文档
        documents = DocumentLoader.load_document(file_path)

        # 分割文本（保留元数据）
        chunks_with_metadata = text_splitter.split_with_metadata(documents)

        # 批量向量化
        texts = [chunk["text"] for chunk in chunks_with_metadata]
        embeddings = embedder.embed_batch(texts)

        # 批量存储到 ES
        bulk_docs = []
        for i, (chunk, embedding) in enumerate(zip(chunks_with_metadata, embeddings)):
            doc_id = f"{uuid.uuid4()}"
            bulk_docs.append({
                "doc_id": doc_id,
                "text": chunk["text"],
                "embedding": embedding,
                "source": filename,
                "metadata": {
                    **chunk["metadata"],
                    "chunk_index": i,
                    "total_chunks": len(chunks_with_metadata)
                }
            })

        es_client.add_documents_bulk(bulk_docs)

        logger.info(f"文档处理完成: {filename}, 共 {len(bulk_docs)} 个块")

    except Exception as e:
        logger.error(f"处理文档 {filename} 失败: {e}")


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """
    上传文档并索引

    支持 PDF, Word, TXT, Markdown 格式
    """
    try:
        # 检查文件类型
        if not DocumentLoader.is_supported(file.filename):
            supported = ", ".join(DocumentLoader.supported_formats())
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式。支持的格式: {supported}"
            )

        # 生成唯一文件名
        doc_id = str(uuid.uuid4())
        safe_filename = f"{doc_id}_{file.filename}"
        file_path = f"data/documents/{safe_filename}"

        # 保存文件
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        logger.info(f"文件已保存: {file_path}, 大小: {len(content)} bytes")

        # 后台处理
        background_tasks.add_task(process_document, file_path, file.filename)

        # 先加载文档获取大概的块数
        documents = DocumentLoader.load_document(file_path)
        estimated_chunks = len(text_splitter.split_documents(documents))

        return DocumentUploadResponse(
            message="文档上传成功，正在后台处理",
            filename=file.filename,
            chunks=estimated_chunks,
            doc_id=doc_id
        )

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"上传文档失败: {e}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.get("/stats", response_model=DocumentStatsResponse)
async def get_stats():
    """获取文档统计信息"""
    try:
        stats = es_client.get_index_stats()
        if not stats:
            return DocumentStatsResponse(
                index=settings.ES_INDEX,
                document_count=0,
                index_size=0
            )
        return DocumentStatsResponse(**stats)
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/clear")
async def clear_documents():
    """清空所有文档"""
    try:
        success = es_client.clear_index()
        if success:
            return {"message": "文档已清空"}
        else:
            raise HTTPException(status_code=500, detail="清空文档失败")
    except Exception as e:
        logger.error(f"清空文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/supported-formats")
async def get_supported_formats():
    """获取支持的文件格式"""
    return {
        "formats": DocumentLoader.supported_formats()
    }


from app.config import settings
