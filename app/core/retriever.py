"""检索模块"""
from typing import List, Dict, Any, Optional
from app.core.embedder import Embedder
from app.db.es_client import ESClient
from app.config import settings
from app.utils.logger import logger


class Retriever:
    """文档检索模块"""

    def __init__(self):
        """初始化检索器"""
        self.embedder = Embedder()
        self.es_client = ESClient()
        self.top_k = settings.TOP_K

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        method: str = "vector"
    ) -> List[Dict[str, Any]]:
        """
        检索相关文档

        Args:
            query: 查询文本
            top_k: 返回的文档数量
            method: 检索方法 ("vector", "keyword", "hybrid")

        Returns:
            相关文档列表
        """
        if not query or not query.strip():
            logger.warning("查询为空")
            return []

        k = top_k or self.top_k

        try:
            if method == "vector":
                return self._vector_retrieve(query, k)
            elif method == "keyword":
                return self._keyword_retrieve(query, k)
            elif method == "hybrid":
                return self._hybrid_retrieve(query, k)
            else:
                logger.warning(f"未知的检索方法: {method}, 使用向量检索")
                return self._vector_retrieve(query, k)
        except Exception as e:
            logger.error(f"检索失败: {e}")
            return []

    def _vector_retrieve(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """向量检索"""
        query_embedding = self.embedder.embed_text(query)
        results = self.es_client.search(query_embedding, top_k)
        logger.debug(f"向量检索返回 {len(results)} 个结果")
        return results

    def _keyword_retrieve(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """关键词检索"""
        results = self.es_client.keyword_search(query, top_k)
        logger.debug(f"关键词检索返回 {len(results)} 个结果")
        return results

    def _hybrid_retrieve(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """
        混合检索：结合向量和关键词检索

        简单的混合策略：各取一半结果，按分数排序
        """
        # 分别进行向量检索和关键词检索
        vector_results = self._vector_retrieve(query, top_k)
        keyword_results = self._keyword_retrieve(query, top_k)

        # 合并结果，去重
        seen = set()
        merged = []

        for result in vector_results + keyword_results:
            # 使用文本作为唯一标识
            text_hash = hash(result["text"])
            if text_hash not in seen:
                seen.add(text_hash)
                merged.append(result)

        # 按分数排序
        merged.sort(key=lambda x: x.get("score", 0), reverse=True)

        return merged[:top_k]

    def retrieve_with_scores(
        self,
        query: str,
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        检索并返回相似度分数

        Args:
            query: 查询文本
            top_k: 返回的文档数量

        Returns:
            包含分数的相关文档列表
        """
        results = self.retrieve(query, top_k)

        # 标准化分数到 0-1 范围
        if results:
            max_score = max(r.get("score", 0) for r in results)
            min_score = min(r.get("score", 0) for r in results)

            if max_score > min_score:
                for result in results:
                    score = result.get("score", 0)
                    result["normalized_score"] = (score - min_score) / (max_score - min_score)
            else:
                for result in results:
                    result["normalized_score"] = 1.0

        return results
