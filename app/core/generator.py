"""生成模块 - 本地 LLM"""
import requests
import time
from typing import List, Dict, Any, Optional
from app.config import settings
from app.utils.logger import logger


class Generator:
    """本地 LLM 生成模块，使用 Ollama"""

    def __init__(self):
        """初始化生成器"""
        self.host = settings.OLLAMA_HOST
        self.model = settings.OLLAMA_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT
        self.max_retries = 3

        logger.info(f"初始化生成器: {self.model}")

    def _check_ollama_available(self) -> bool:
        """检查 Ollama 是否可用"""
        try:
            response = requests.get(
                f"{self.host}/api/tags",
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama 不可用: {e}")
            return False

    def _check_model_available(self) -> bool:
        """检查模型是否已下载"""
        try:
            response = requests.get(
                f"{self.host}/api/tags",
                timeout=5
            )
            if response.status_code == 200:
                models = response.json().get("models", [])
                return any(model.get("name") == self.model for model in models)
            return False
        except Exception as e:
            logger.error(f"检查模型失败: {e}")
            return False

    def _build_prompt(self, question: str, context_docs: List[Dict[str, Any]]) -> str:
        """
        构建 Prompt

        Args:
            question: 用户问题
            context_docs: 检索到的上下文文档

        Returns:
            构建好的 Prompt
        """
        # 构建上下文
        if context_docs:
            context_parts = []
            for i, doc in enumerate(context_docs, 1):
                source = doc.get("source", "未知来源")
                text = doc.get("text", "")
                context_parts.append(f"[来源 {i}: {source}]\n{text}")

            context = "\n\n".join(context_parts)

            prompt = f"""你是一个专业的助手。请根据以下参考内容回答用户的问题。

参考内容：
{context}

用户问题：{question}

回答要求：
1. 请基于参考内容回答，不要编造信息
2. 如果参考内容中没有相关信息，请明确说明
3. 回答要准确、清晰、有条理
4. 引用参考内容时，注明来源

回答："""
        else:
            prompt = f"""你是一个专业的助手。请回答以下问题。

用户问题：{question}

注意：由于知识库中没有相关信息，请基于你的知识回答，但请说明这可能不在参考内容中。

回答："""

        return prompt

    def generate(
        self,
        question: str,
        context_docs: List[Dict[str, Any]],
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        生成回答

        Args:
            question: 用户问题
            context_docs: 检索到的上下文文档
            temperature: 温度参数（0-1）
            max_tokens: 最大生成 token 数

        Returns:
            生成的回答
        """
        # 检查 Ollama 可用性
        if not self._check_ollama_available():
            raise ConnectionError("Ollama 服务不可用，请检查服务是否启动")

        # 构建 Prompt
        prompt = self._build_prompt(question, context_docs)

        logger.info(f"生成回答，问题: {question[:50]}...")

        # 重试机制
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    f"{self.host}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": temperature,
                            "num_predict": max_tokens
                        }
                    },
                    timeout=self.timeout
                )

                if response.status_code == 200:
                    result = response.json()
                    answer = result.get("response", "").strip()
                    logger.info("生成回答成功")
                    return answer
                else:
                    logger.error(f"LLM 生成失败 (attempt {attempt + 1}): {response.text}")
                    if attempt < self.max_retries - 1:
                        time.sleep(2)
                        continue
                    raise Exception(f"LLM 生成失败: {response.text}")

            except requests.Timeout:
                logger.error(f"LLM 生成超时 (attempt {attempt + 1})")
                if attempt < self.max_retries - 1:
                    time.sleep(2)
                    continue
                raise TimeoutError("LLM 生成超时")
            except Exception as e:
                logger.error(f"LLM 生成失败 (attempt {attempt + 1}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2)
                    continue
                raise

        return "抱歉，生成回答时出现错误。"

    def generate_stream(
        self,
        question: str,
        context_docs: List[Dict[str, Any]],
        temperature: float = 0.7
    ):
        """
        流式生成回答

        Args:
            question: 用户问题
            context_docs: 检索到的上下文文档
            temperature: 温度参数

        Yields:
            生成的文本片段
        """
        # 检查 Ollama 可用性
        if not self._check_ollama_available():
            raise ConnectionError("Ollama 服务不可用")

        # 构建 Prompt
        prompt = self._build_prompt(question, context_docs)

        logger.info(f"流式生成回答，问题: {question[:50]}...")

        try:
            response = requests.post(
                f"{self.host}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": True,
                    "options": {
                        "temperature": temperature
                    }
                },
                timeout=self.timeout,
                stream=True
            )

            for line in response.iter_lines():
                if line:
                    import json
                    try:
                        data = json.loads(line)
                        chunk = data.get("response", "")
                        if chunk:
                            yield chunk
                    except json.JSONDecodeError:
                        continue

                    # 检查是否完成
                    if data.get("done"):
                        break

        except Exception as e:
            logger.error(f"流式生成失败: {e}")
            raise
