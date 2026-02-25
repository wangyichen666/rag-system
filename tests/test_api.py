"""API 测试"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    """测试根路径"""
    response = client.get("/")
    assert response.status_code == 200
    assert "RAG 系统已启动" in response.json()["message"]


def test_health():
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_supported_formats():
    """测试获取支持的文件格式"""
    response = client.get("/api/documents/supported-formats")
    assert response.status_code == 200
    formats = response.json()["formats"]
    assert ".pdf" in formats
    assert ".txt" in formats
    assert ".md" in formats


def test_chat_health():
    """测试聊天健康检查"""
    response = client.get("/api/chat/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "services" in data
    assert "elasticsearch" in data["services"]
    assert "ollama" in data["services"]


def test_query_without_docs():
    """测试没有文档时的查询"""
    response = client.post(
        "/api/chat/query",
        json={
            "question": "测试问题",
            "top_k": 3,
            "method": "vector"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "sources" in data
