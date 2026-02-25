"""文档加载器"""
from pathlib import Path
from typing import List, Dict, Any
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
    UnstructuredFileLoader
)
from app.utils.logger import logger


class DocumentLoader:
    """文档加载器工厂类"""

    # 支持的文件类型和对应的加载器
    LOADERS = {
        '.pdf': PyPDFLoader,
        '.docx': Docx2txtLoader,
        '.doc': Docx2txtLoader,
        '.txt': TextLoader,
        '.md': UnstructuredMarkdownLoader,
    }

    @classmethod
    def supported_formats(cls) -> List[str]:
        """返回支持的文件格式"""
        return list(cls.LOADERS.keys())

    @classmethod
    def is_supported(cls, file_path: str) -> bool:
        """检查文件格式是否支持"""
        suffix = Path(file_path).suffix.lower()
        return suffix in cls.LOADERS

    @staticmethod
    def load_document(file_path: str) -> List[Any]:
        """
        根据文件类型加载文档

        Args:
            file_path: 文件路径

        Returns:
            文档列表

        Raises:
            ValueError: 文件格式不支持
            FileNotFoundError: 文件不存在
        """
        path = Path(file_path)

        # 检查文件是否存在
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        # 获取文件扩展名
        suffix = path.suffix.lower()

        # 获取对应的加载器
        loader_class = DocumentLoader.LOADERS.get(suffix)

        if not loader_class:
            # 尝试使用通用加载器
            logger.warning(f"未知文件格式 {suffix}，尝试使用通用加载器")
            loader = UnstructuredFileLoader(file_path)
        else:
            loader = loader_class(file_path)

        try:
            documents = loader.load()
            logger.info(f"成功加载文档: {file_path}, 包含 {len(documents)} 页")
            return documents
        except Exception as e:
            logger.error(f"加载文档失败 {file_path}: {e}")
            raise

    @staticmethod
    def load_directory(directory_path: str, recursive: bool = True) -> List[Any]:
        """
        加载目录中的所有支持格式的文档

        Args:
            directory_path: 目录路径
            recursive: 是否递归加载子目录

        Returns:
            所有文档的列表
        """
        path = Path(directory_path)
        if not path.exists() or not path.is_dir():
            raise ValueError(f"目录不存在或不是目录: {directory_path}")

        all_documents = []
        pattern = "**/*" if recursive else "*"

        for file_path in path.glob(pattern):
            if file_path.is_file() and DocumentLoader.is_supported(str(file_path)):
                try:
                    documents = DocumentLoader.load_document(str(file_path))
                    all_documents.extend(documents)
                except Exception as e:
                    logger.warning(f"加载文件 {file_path} 失败: {e}")
                    continue

        logger.info(f"从目录 {directory_path} 加载了 {len(all_documents)} 个文档")
        return all_documents
