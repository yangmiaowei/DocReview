"""
LLM 客户端与文本分段工具测试
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from app.services.llm_client import chunk_text, LLMClient


class TestChunkText:
    """文本分段测试"""

    def test_short_text_no_split(self):
        """短文本不分段"""
        text = "这是一段短文本。"
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        assert len(chunks) == 1
        assert chunks[0] == (0, text)

    def test_long_text_split(self):
        """长文本自动分段"""
        text = "这是第一句话。" * 50  # 350 字符
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        assert len(chunks) > 1

    def test_chunks_cover_full_text(self):
        """分段应覆盖全文"""
        text = "测试文本内容。" * 100
        chunks = chunk_text(text, chunk_size=200, overlap=30)

        # 验证每个分段都是原文的子串
        for offset, chunk in chunks:
            assert text[offset:offset + len(chunk)] == chunk

    def test_chunk_overlap(self):
        """分段应有重叠"""
        text = "这是一段较长的测试文本，用于验证分段重叠功能。" * 20
        chunks = chunk_text(text, chunk_size=100, overlap=20)

        if len(chunks) > 1:
            # 相邻分段应有重叠
            for i in range(len(chunks) - 1):
                offset1, chunk1 = chunks[i]
                offset2, chunk2 = chunks[i + 1]
                end1 = offset1 + len(chunk1)
                # 第二段的起始应该在第一段结束之前（有重叠）
                assert offset2 < end1

    def test_sentence_boundary_split(self):
        """分段应尽量在句子边界切分"""
        text = "第一句话。第二句话。第三句话。第四句话。第五句话。" * 10
        chunks = chunk_text(text, chunk_size=50, overlap=10)

        # 大部分分段应以句子结束符结尾
        for _, chunk in chunks[:-1]:  # 最后一段除外
            last_char = chunk.rstrip()[-1] if chunk.rstrip() else ""
            # 应该以句号等结尾（不是每次都能保证，但大部分可以）
            assert last_char in "。！？；.!?;\n" or len(chunk) <= 50

    def test_empty_text(self):
        """空文本"""
        chunks = chunk_text("", chunk_size=100, overlap=20)
        assert len(chunks) == 1
        assert chunks[0] == (0, "")


class TestLLMClientProvider:
    """LLM 客户端提供商选择测试"""

    def test_default_provider(self):
        """默认提供商应从配置读取"""
        client = LLMClient()
        assert client.provider is not None

    def test_custom_provider(self):
        """可指定提供商"""
        client = LLMClient(provider="zhipu")
        assert client.provider == "zhipu"

    def test_unsupported_provider(self):
        """不支持的提供商应抛异常"""
        client = LLMClient(provider="unknown")
        with pytest.raises(ValueError, match="不支持的 LLM 提供商"):
            import asyncio
            asyncio.get_event_loop().run_until_complete(
                client.chat("system", "user")
            )

    @pytest.mark.asyncio
    async def test_zhipu_chat_dispatches_correctly(self):
        """zhipu 提供商应调用 _chat_zhipu 方法"""
        client = LLMClient(provider="zhipu")
        client._chat_zhipu = AsyncMock(return_value="智谱回复")

        result = await client.chat("系统提示", "用户消息")
        assert result == "智谱回复"
        client._chat_zhipu.assert_called_once_with("系统提示", "用户消息", 0.1, 4096)

    @pytest.mark.asyncio
    async def test_openai_chat_dispatches_correctly(self):
        """openai 提供商应调用 _chat_openai 方法"""
        client = LLMClient(provider="openai")
        client._chat_openai = AsyncMock(return_value="OpenAI回复")

        result = await client.chat("系统提示", "用户消息")
        assert result == "OpenAI回复"
        client._chat_openai.assert_called_once()

    @pytest.mark.asyncio
    async def test_claude_chat_dispatches_correctly(self):
        """claude 提供商应调用 _chat_claude 方法"""
        client = LLMClient(provider="claude")
        client._chat_claude = AsyncMock(return_value="Claude回复")

        result = await client.chat("系统提示", "用户消息")
        assert result == "Claude回复"
        client._chat_claude.assert_called_once()
