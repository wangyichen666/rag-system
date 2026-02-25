"""文本向量化模块"""
import os
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
from app.config import settings
from app.utils.logger import logger


class Embedder:
    """文本向量化，使用 sentence-transformers"""

    def __init__(
        self,
        model_name: str = None,
        device: str = None
    ):
        """
        初始化嵌入模型

        Args:
            model_name: 模型名称
            device: 设备类型 ("cpu" 或 "cuda")
        """
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.device = device or settings.EMBEDDING_DEVICE

        # 设置环境变量，避免输出过多日志
        os.environ["TOKENIZERS_PARALLELISM"] = "false"

        logger.info(f"加载嵌入模型: {self.model_name}, 设备: {self.device}")

        try:
            self.model = SentenceTransformer(
                self.model_name,
                device=self.device
            )
            logger.info("嵌入模型加载成功")
        except Exception as e:
            logger.error(f"加载嵌入模型失败: {e}")
            raise

    @property
    def embedding_dim(self) -> int:
        """返回向量维度"""
        return self.model.get_sentence_embedding_dimension()

    def embed_text(self, text: str) -> List[float]:
        """
        将单个文本转换为向量

        Args:
            text: 输入文本

        Returns:
            向量列表
        """
        if not text or not text.strip():
            logger.warning("尝试向量化空文本")
            return [0.0] * self.embedding_dim

        try:
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True
            )
            return embedding.tolist()
        except Exception as e:
            logger.error(f"向量化失败: {e}")
            return [0.0] * self.embedding_dim

    def embed_batch(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        批量向量化文本

        Args:
            texts: 文本列表
            batch_size: 批量大小

        Returns:
            向量列表的列表
        """
        if not texts:
            return []

        # 过滤空文本
        valid_texts = [t for t in texts if t and t.strip()]

        if not valid_texts:
            return [[0.0] * self.embedding_dim] * len(texts)

        try:
            embeddings = self.model.encode(
                valid_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=len(valid_texts) > 10,
                normalize_embeddings=True
            )

            # 处理被过滤的文本
            result = []
            valid_idx = 0
            for text in texts:
                if text and text.strip():
                    result.append(embeddings[valid_idx].tolist())
                    valid_idx += 1
                else:
                    result.append([0.0] * self.embedding_dim)

            logger.debug(f"批量向量化 {len(texts)} 个文本")
            return result
        except Exception as e:
            logger.error(f"批量向量化失败: {e}")
            return [[0.0] * self.embedding_dim] * len(texts)

    def compute_similarity(
        self,
        embedding1: List[float],
        embedding2: List[float]
    ) -> float:
        """
        计算两个向量的余弦相似度

        Args:
            embedding1: 向量1
            embedding2: 向量2

        Returns:
            相似度分数 (0-1)
        """
        try:
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)

            # 余弦相似度
            similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
            return float(similarity)
        except Exception as e:
            logger.error(f"计算相似度失败: {e}")
            return 0.0
