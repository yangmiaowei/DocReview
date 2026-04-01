"""
敏感词过滤插件单元测试
"""
import pytest
import asyncio

from app.services.plugins.sensitive_word_plugin import SensitiveWordPlugin, ACAutomaton
from app.services.pipeline import ProofreadContext
from app.models.models import IssueCategory


@pytest.fixture
def plugin():
    p = SensitiveWordPlugin()
    asyncio.get_event_loop().run_until_complete(p.initialize())
    return p


@pytest.fixture
def make_context():
    def _make(text: str) -> ProofreadContext:
        return ProofreadContext(text=text)
    return _make


class TestACAutomaton:
    """AC 自动机单元测试"""

    def test_basic_search(self):
        ac = ACAutomaton()
        ac.add_word("hello", "test")
        ac.add_word("world", "test")
        ac.build()

        results = ac.search("hello world")
        words = [w for _, w, _ in results]
        assert "hello" in words
        assert "world" in words

    def test_overlapping_patterns(self):
        ac = ACAutomaton()
        ac.add_word("他", "test")
        ac.add_word("他的", "test")
        ac.build()

        results = ac.search("他的名字")
        assert len(results) >= 1

    def test_no_match(self):
        ac = ACAutomaton()
        ac.add_word("abc", "test")
        ac.build()

        results = ac.search("xyz 123")
        assert len(results) == 0

    def test_multiple_occurrences(self):
        ac = ACAutomaton()
        ac.add_word("test", "category")
        ac.build()

        results = ac.search("test is a test")
        assert len(results) == 2


class TestSensitiveWordPlugin:
    """敏感词过滤插件测试"""

    def test_detect_advertising(self, plugin, make_context):
        """测试广告内容检测"""
        ctx = make_context("限时优惠，免费领取大礼包，加微信了解详情。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        assert len(issues) >= 2
        assert all(i.category == IssueCategory.SENSITIVE_WORD for i in issues)

    def test_detect_violence(self, plugin, make_context):
        """测试暴力内容检测"""
        ctx = make_context("这篇文章讲述了恐怖袭击的历史。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        violence = [i for i in issues if "暴力" in i.description or "恐怖" in i.description]
        assert len(violence) >= 1

    def test_clean_text_no_issue(self, plugin, make_context):
        """测试正常文本不误报"""
        ctx = make_context("今天天气很好，我们一起去公园散步吧。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        assert len(issues) == 0

    def test_position_accuracy(self, plugin, make_context):
        """测试位置准确性"""
        text = "前面的文字。免费领取这个活动。后面的文字。"
        ctx = make_context(text)
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        for issue in issues:
            if issue.position_start is not None and issue.position_end is not None:
                assert text[issue.position_start:issue.position_end] == issue.original_text
