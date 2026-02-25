"""核心模块测试"""
import pytest
from app.core.document_loader import DocumentLoader
from app.core.text_splitter import TextSplitter
from app.core.embedder import Embedder


def test_text_splitter():
    """测试文本分割器"""
    splitter = TextSplitter(chunk_size=100, chunk_overlap=20)

    text = "这是一个测试。" * 50
    chunks = splitter.split_text(text)

    assert len(chunks) > 0
    assert all(len(chunk) > 0 for chunk in chunks)


def test_document_loader_supported_formats():
    """测试文档加载器支持的格式"""
    formats = DocumentLoader.supported_formats()
    assert ".pdf" in formats
    assert ".txt" in formats
    assert ".md" in formats


def test_document_loader_is_supported():
    """测试文件格式检查"""
    assert DocumentLoader.is_supported("test.pdf") == True
    assert DocumentLoader.is_supported("test.txt") == True
    assert DocumentLoader.is_supported("test.docx") == True
    assert DocumentLoader.is_supported("test.xyz") == False


def test_embedder():
    """测试嵌入模型"""
    embedder = Embedder()

    text = "这是一个测试文本"
    embedding = embedder.embed_text(text)

    assert len(embedding) == 384  # paraphrase-multilingual-MiniLM-L12-v2 的维度
    assert all(isinstance(x, float) for x in embedding)


def test_embedder_batch():
    """测试批量嵌入"""
    embedder = Embedder()

    texts = ["测试文本1", "测试文本2", "测试文本3"]
    embeddings = embedder.embed_batch(texts)

    assert len(embeddings) == 3
    assert all(len(emb) == 384 for emb in embeddings)


def test_compute_similarity():
    """测试相似度计算"""
    embedder = Embedder()

    text1 = "人工智能是计算机科学的一个分支"
    text2 = "机器学习是人工智能的一个子领域"
    text3 = "今天天气很好"

    emb1 = embedder.embed_text(text1)
    emb2 = embedder.embed_text(text2)
    emb3 = embedder.embed_text(text3)

    sim_12 = embedder.compute_similarity(emb1, emb2)
    sim_13 = embedder.compute_similarity(emb1, emb3)

    # 相关文本的相似度应该更高
    assert sim_12 > sim_13
    assert 0 <= sim_12 <= 1
    assert 0 <= sim_13 <= 1


def test_text_splitter_with_metadata():
    """测试带元数据的文本分割"""
    splitter = TextSplitter(chunk_size=100, chunk_overlap=20)

    # 创建模拟文档对象
    class MockDoc:
        def __init__(self, page_content, metadata=None):
            self.page_content = page_content
            self.metadata = metadata or {}

    docs = [
        MockDoc("这是一个测试文档。" * 20, {"source": "test.txt", "page": 1})
    ]

    chunks_with_metadata = splitter.split_with_metadata(docs)

    assert len(chunks_with_metadata) > 0
    assert "text" in chunks_with_metadata[0]
    assert "metadata" in chunks_with_metadata[0]
    assert chunks_with_metadata[0]["metadata"]["source"] == "test.txt"
