#!/usr/bin/env python3
"""
RAG 系统快速测试脚本
用于测试各个模块是否正常工作
"""

import sys
import requests
from pathlib import Path

# 颜色定义
GREEN = "\033[0;32m"
RED = "\033[0;31m"
YELLOW = "\033[1;33m"
BLUE = "\033[0;34m"
NC = "\033[0m"

BASE_URL = "http://localhost:8000"


def log_info(msg):
    print(f"{BLUE}[INFO]{NC} {msg}")


def log_success(msg):
    print(f"{GREEN}[SUCCESS]{NC} {msg}")


def log_error(msg):
    print(f"{RED}[ERROR]{NC} {msg}")


def log_warning(msg):
    print(f"{YELLOW}[WARNING]{NC} {msg}")


def test_health():
    """测试健康检查"""
    log_info("测试健康检查...")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            log_success("✓ API 服务正常运行")
            return True
        else:
            log_error(f"✗ API 服务异常: {response.status_code}")
            return False
    except Exception as e:
        log_error(f"✗ 无法连接到 API: {e}")
        return False


def test_services_health():
    """测试各服务健康状态"""
    log_info("测试服务健康状态...")
    try:
        response = requests.get(f"{BASE_URL}/api/chat/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            services = data.get("services", {})

            # Elasticsearch
            es_status = services.get("elasticsearch", "unknown")
            if es_status == "healthy":
                log_success("✓ Elasticsearch 正常")
            else:
                log_warning(f"✗ Elasticsearch 状态: {es_status}")

            # Ollama
            ollama_status = services.get("ollama", "unknown")
            if ollama_status == "healthy":
                log_success("✓ Ollama 正常")
            else:
                log_warning(f"✗ Ollama 状态: {ollama_status}")

            # 模型
            model_status = services.get("model", "unknown")
            if model_status == "available":
                log_success(f"✓ 模型可用: {model_status}")
            else:
                log_warning(f"✗ 模型状态: {model_status}")

            return True
        else:
            log_error(f"✗ 服务健康检查失败: {response.status_code}")
            return False
    except Exception as e:
        log_error(f"✗ 服务健康检查异常: {e}")
        return False


def test_upload_document():
    """测试文档上传"""
    log_info("测试文档上传...")

    # 查找示例文档
    sample_doc = Path("data/documents/sample.txt")
    if not sample_doc.exists():
        log_error(f"✗ 示例文档不存在: {sample_doc}")
        return False

    try:
        with open(sample_doc, "rb") as f:
            files = {"file": ("sample.txt", f, "text/plain")}
            response = requests.post(f"{BASE_URL}/api/documents/upload", files=files, timeout=30)

        if response.status_code == 200:
            data = response.json()
            log_success(f"✓ 文档上传成功 (预估 {data.get('chunks', 0)} 个块)")
            return True
        else:
            log_error(f"✗ 文档上传失败: {response.status_code}")
            return False
    except Exception as e:
        log_error(f"✗ 文档上传异常: {e}")
        return False


def test_query():
    """测试问答功能"""
    log_info("测试问答功能...")

    questions = [
        "什么是 RAG 系统？",
        "RAG 的主要优势是什么？",
        "本系统使用的技术栈有哪些？"
    ]

    try:
        for question in questions:
            log_info(f"  问题: {question}")
            response = requests.post(
                f"{BASE_URL}/api/chat/query",
                json={"question": question, "top_k": 3, "method": "vector"},
                timeout=120
            )

            if response.status_code == 200:
                data = response.json()
                answer = data.get("answer", "")
                sources = data.get("sources", [])

                log_success(f"  ✓ 回答: {answer[:100]}...")
                if sources:
                    log_success(f"    来源数: {len(sources)}")
            else:
                log_error(f"  ✗ 问答失败: {response.status_code}")
                return False

            print()  # 空行分隔

        return True
    except Exception as e:
        log_error(f"✗ 问答异常: {e}")
        return False


def main():
    """主函数"""
    print()
    print("=" * 50)
    print("       RAG 系统快速测试")
    print("=" * 50)
    print()

    # 测试链
    tests = [
        ("健康检查", test_health),
        ("服务状态", test_services_health),
        ("文档上传", test_upload_document),
        ("问答功能", test_query),
    ]

    results = []

    for name, test_func in tests:
        print()
        result = test_func()
        results.append((name, result))

    # 汇总结果
    print()
    print("=" * 50)
    print("       测试结果汇总")
    print("=" * 50)
    print()

    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        color = GREEN if result else RED
        print(f"{color}{name:15s}{status}{NC}")

    print()
    total = len(results)
    passed = sum(1 for _, r in results if r)

    print(f"总计: {passed}/{total} 测试通过")

    if passed == total:
        print()
        log_success("🎉 所有测试通过！系统运行正常！")
        print()
        print("访问 API 文档: http://localhost:8000/docs")
        return 0
    else:
        print()
        log_warning("部分测试失败，请检查配置和日志")
        print()
        print("查看日志: cat logs/app.log")
        return 1


if __name__ == "__main__":
    sys.exit(main())
