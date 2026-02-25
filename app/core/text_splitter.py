"""文本分割器"""
from langchain.text_splitter import RecursiveCharacterTextSplitter
from typing import List, Dict, Any
from app.config import settings
from app.utils.logger import logger


class TextSplitter:
    """文本分割器，将长文档分割成小块"""

    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None,
        separators: List[str] = None
    ):
        """
        初始化文本分割器

        Args:
            chunk_size: 每块的字符数
            chunk_overlap: 块之间的重叠字符数
            separators: 分隔符列表
        """
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

        # 默认分隔符：从大到小
        default_separators = [
            "\n\n",  # 段落
            "\n",    # 换行
            "。",    # 中文句号
            "！",    # 中文感叹号
            "？",    # 中文问号
            ".",     # 英文句号
            "!",     # 英文感叹号
            "?",     # 英文问号
            ";",     # 分号
            "；",    # 中文分号
            ",",     # 逗号
            "，",    # 中文逗号
            " ",     # 空格
            ""       # 字符
        ]

        self.separators = separators or default_separators

        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=self.separators,
            length_function=len
        )

    def split_text(self, text: str) -> List[str]:
        """
        分割单个文本

        Args:
            text: 要分割的文本

        Returns:
            分割后的文本块列表
        """
        if not text or not text.strip():
            return []

        try:
            chunks = self.splitter.split_text(text)
            logger.debug(f"文本分割为 {len(chunks)} 个块")
            return chunks
        except Exception as e:
            logger.error(f"文本分割失败: {e}")
            return []

    def split_documents(self, documents: List[Any]) -> List[str]:
        """
        分割多个文档

        Args:
            documents: 文档列表

        Returns:
            所有文本块的列表
        """
        all_chunks = []

        for doc in documents:
            text = doc.page_content if hasattr(doc, 'page_content') else str(doc)
            chunks = self.split_text(text)
            all_chunks.extend(chunks)

        logger.info(f"总共分割为 {len(all_chunks)} 个块")
        return all_chunks

    def split_with_metadata(
        self,
        documents: List[Any]
    ) -> List[Dict[str, Any]]:
        """
        分割文档并保留元数据

        Args:
            documents: 文档列表

        Returns:
            包含文本和元数据的字典列表
        """
        results = []

        for doc in documents:
            text = doc.page_content if hasattr(doc, 'page_content') else str(doc)
            chunks = self.split_text(text)

            metadata = getattr(doc, 'metadata', {})

            for i, chunk in enumerate(chunks):
                results.append({
                    "text": chunk,
                    "chunk_id": i,
                    "metadata": {
                        **metadata,
                        "chunk_index": i,
                        "total_chunks": len(chunks)
                    }
                })

        logger.info(f"总共分割为 {len(results)} 个带元数据的块")
        return results
