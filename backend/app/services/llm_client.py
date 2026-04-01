"""
大模型校对基础模块
提供 LLM 调用封装，支持 OpenAI/Claude/智谱(Zhipu) API 可配置切换
支持长文档自动分段处理
"""
import json
import asyncio
from typing import Any, Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMClient:
    """大模型客户端，支持 OpenAI、Claude 和智谱(Zhipu)"""

    def __init__(self, provider: Optional[str] = None):
        self.provider = provider or settings.LLM_PROVIDER
        self._client = None

    async def _get_openai_client(self):
        """获取 OpenAI 客户端"""
        try:
            from openai import AsyncOpenAI
            if not self._client:
                kwargs = {"api_key": settings.OPENAI_API_KEY}
                if settings.OPENAI_API_BASE:
                    kwargs["base_url"] = settings.OPENAI_API_BASE
                self._client = AsyncOpenAI(**kwargs)
            return self._client
        except ImportError:
            raise RuntimeError("请安装 openai 包: pip install openai")

    async def _get_claude_client(self):
        """获取 Claude 客户端"""
        try:
            from anthropic import AsyncAnthropic
            if not self._client:
                self._client = AsyncAnthropic(api_key=settings.CLAUDE_API_KEY)
            return self._client
        except ImportError:
            raise RuntimeError("请安装 anthropic 包: pip install anthropic")

    async def _get_zhipu_client(self):
        """获取智谱 AI 客户端（使用 zhipuai SDK）"""
        try:
            from zhipuai import ZhipuAI
            if not self._client:
                self._client = ZhipuAI(api_key=settings.ZHIPU_API_KEY)
            return self._client
        except ImportError:
            raise RuntimeError("请安装 zhipuai 包: pip install zhipuai")

    async def chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> str:
        """
        发送聊天请求
        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            temperature: 温度
            max_tokens: 最大 token 数
        Returns:
            模型回复文本
        """
        if self.provider == "openai":
            return await self._chat_openai(system_prompt, user_message, temperature, max_tokens)
        elif self.provider == "claude":
            return await self._chat_claude(system_prompt, user_message, temperature, max_tokens)
        elif self.provider == "zhipu":
            return await self._chat_zhipu(system_prompt, user_message, temperature, max_tokens)
        else:
            raise ValueError(f"不支持的 LLM 提供商: {self.provider}")

    async def _chat_openai(
        self, system_prompt: str, user_message: str, temperature: float, max_tokens: int
    ) -> str:
        client = await self._get_openai_client()
        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content or ""

    async def _chat_claude(
        self, system_prompt: str, user_message: str, temperature: float, max_tokens: int
    ) -> str:
        client = await self._get_claude_client()
        response = await client.messages.create(
            model=settings.CLAUDE_MODEL,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.content[0].text if response.content else ""

    async def _chat_zhipu(
        self, system_prompt: str, user_message: str, temperature: float, max_tokens: int
    ) -> str:
        """调用智谱 AI (GLM) 模型，zhipuai SDK 为同步接口，通过 asyncio.to_thread 包装"""
        client = await self._get_zhipu_client()

        def _sync_call():
            response = client.chat.completions.create(
                model=settings.ZHIPU_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""

        return await asyncio.to_thread(_sync_call)

    async def chat_json(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """
        发送聊天请求并解析 JSON 响应
        """
        response_text = await self.chat(system_prompt, user_message, temperature, max_tokens)
        try:
            # 尝试提取 JSON
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0].strip()
            else:
                json_str = response_text.strip()
            return json.loads(json_str)
        except (json.JSONDecodeError, IndexError) as e:
            logger.error(f"LLM 响应 JSON 解析失败: {e}, 原始响应: {response_text[:500]}")
            return {"issues": [], "error": "JSON解析失败"}


def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> list[tuple[int, str]]:
    """
    将长文本分段
    Args:
        text: 原始文本
        chunk_size: 每段字符数
        overlap: 重叠字符数
    Returns:
        list of (offset, chunk_text) 元组
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP

    if len(text) <= chunk_size:
        return [(0, text)]

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))

        # 尽量在句子边界切分
        if end < len(text):
            # 向后找句子结束符
            for delim in ["。", "！", "？", "；", "\n", ".", "!", "?", ";"]:
                last_delim = text[start:end].rfind(delim)
                if last_delim > chunk_size * 0.5:  # 至少包含一半内容
                    end = start + last_delim + 1
                    break

        chunks.append((start, text[start:end]))

        # 下一段起始位置（含重叠）
        start = end - overlap if end < len(text) else end

    return chunks


# 全局 LLM 客户端
llm_client = LLMClient()
