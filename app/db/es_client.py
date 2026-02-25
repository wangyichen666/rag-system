"""Elasticsearch 客户端"""
from elasticsearch import Elasticsearch, NotFoundError
from typing import List, Dict, Any, Optional
from app.config import settings
from app.utils.logger import logger


class ESClient:
    """Elasticsearch 客户端封装"""

    def __init__(self):
        self.client = Elasticsearch([settings.ES_HOST])
        self.index = settings.ES_INDEX
        self._create_index()

    def _create_index(self):
        """创建索引（如果不存在）"""
        try:
            if not self.client.indices.exists(index=self.index):
                self.client.indices.create(
                    index=self.index,
                    body={
                        "settings": {
                            "number_of_shards": 1,
                            "number_of_replicas": 0
                        },
                        "mappings": {
                            "properties": {
                                "text": {
                                    "type": "text",
                                    "analyzer": "standard"
                                },
                                "embedding": {
                                    "type": "dense_vector",
                                    "dims": settings.ES_VECTOR_DIM,
                                    "index": True,
                                    "similarity": "cosine"
                                },
                                "source": {
                                    "type": "keyword"
                                },
                                "chunk_id": {
                                    "type": "keyword"
                                },
                                "metadata": {
                                    "type": "object",
                                    "dynamic": True
                                }
                            }
                        }
                    }
                )
                logger.info(f"索引 {self.index} 创建成功")
        except Exception as e:
            logger.error(f"创建索引失败: {e}")
            raise

    def add_document(
        self,
        doc_id: str,
        text: str,
        embedding: List[float],
        source: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加单个文档"""
        try:
            body = {
                "text": text,
                "embedding": embedding,
                "source": source,
                "metadata": metadata or {}
            }
            self.client.index(index=self.index, id=doc_id, body=body)
            logger.debug(f"文档 {doc_id} 添加成功")
            return True
        except Exception as e:
            logger.error(f"添加文档 {doc_id} 失败: {e}")
            return False

    def add_documents_bulk(
        self,
        documents: List[Dict[str, Any]]
    ) -> bool:
        """批量添加文档"""
        try:
            from elasticsearch.helpers import bulk

            actions = []
            for doc in documents:
                action = {
                    "_index": self.index,
                    "_id": doc["doc_id"],
                    "_source": {
                        "text": doc["text"],
                        "embedding": doc["embedding"],
                        "source": doc.get("source", ""),
                        "metadata": doc.get("metadata", {})
                    }
                }
                actions.append(action)

            success, failed = bulk(self.client, actions)
            logger.info(f"批量添加文档成功: {success}, 失败: {failed}")
            return failed == 0
        except Exception as e:
            logger.error(f"批量添加文档失败: {e}")
            return False

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 3,
        min_score: float = 0.0
    ) -> List[Dict[str, Any]]:
        """向量检索"""
        try:
            response = self.client.search(
                index=self.index,
                body={
                    "knn": {
                        "field": "embedding",
                        "query_vector": query_embedding,
                        "k": top_k,
                        "num_candidates": 100
                    },
                    "min_score": min_score,
                    "_source": ["text", "source", "metadata"]
                },
                size=top_k
            )

            results = []
            for hit in response["hits"]["hits"]:
                results.append({
                    "text": hit["_source"]["text"],
                    "source": hit["_source"].get("source", ""),
                    "metadata": hit["_source"].get("metadata", {}),
                    "score": hit["_score"]
                })

            logger.debug(f"检索到 {len(results)} 个文档")
            return results
        except Exception as e:
            logger.error(f"检索失败: {e}")
            return []

    def keyword_search(
        self,
        query: str,
        top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """关键词检索"""
        try:
            response = self.client.search(
                index=self.index,
                body={
                    "query": {
                        "multi_match": {
                            "query": query,
                            "fields": ["text", "source"]
                        }
                    },
                    "_source": ["text", "source", "metadata"]
                },
                size=top_k
            )

            results = []
            for hit in response["hits"]["hits"]:
                results.append({
                    "text": hit["_source"]["text"],
                    "source": hit["_source"].get("source", ""),
                    "metadata": hit["_source"].get("metadata", {}),
                    "score": hit["_score"]
                })

            return results
        except Exception as e:
            logger.error(f"关键词检索失败: {e}")
            return []

    def get_index_stats(self) -> Dict[str, Any]:
        """获取索引统计信息"""
        try:
            stats = self.client.indices.stats(index=self.index)
            count = self.client.count(index=self.index)

            return {
                "index": self.index,
                "document_count": count["count"],
                "index_size": stats["indices"][self.index]["total"]["store"]["size_in_bytes"]
            }
        except Exception as e:
            logger.error(f"获取索引统计失败: {e}")
            return {}

    def clear_index(self) -> bool:
        """清空索引"""
        try:
            self.client.indices.delete(index=self.index, ignore=[400, 404])
            self._create_index()
            logger.info(f"索引 {self.index} 已清空")
            return True
        except Exception as e:
            logger.error(f"清空索引失败: {e}")
            return False

    def health_check(self) -> bool:
        """健康检查"""
        try:
            health = self.client.cluster.health()
            return health.get("status") in ["yellow", "green"]
        except Exception as e:
            logger.error(f"健康检查失败: {e}")
            return False
