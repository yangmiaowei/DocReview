"""
语法检查插件单元测试
"""
import pytest
import asyncio

from app.services.plugins.grammar_plugin import GrammarPlugin
from app.services.pipeline import ProofreadContext
from app.models.models import IssueCategory


@pytest.fixture
def plugin():
    return GrammarPlugin()


@pytest.fixture
def make_context():
    def _make(text: str) -> ProofreadContext:
        return ProofreadContext(text=text)
    return _make


class TestGrammarPlugin:
    """语法检查插件测试"""

    def test_detect_double_negation(self, plugin, make_context):
        """测试双重否定检测"""
        ctx = make_context("我们要避免不再犯这样的错误。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        assert len(issues) >= 1
        assert any("避免不再" in i.original_text for i in issues)

    def test_detect_semantic_repetition(self, plugin, make_context):
        """测试语义重复检测"""
        ctx = make_context("他大约有三十岁左右。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        assert len(issues) >= 1
        assert any("大约" in i.original_text and "左右" in i.original_text for i in issues)

    def test_detect_collocation_error(self, plugin, make_context):
        """测试搭配不当检测"""
        ctx = make_context("我们要增加速度，提高产量。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        collocation = [i for i in issues if "增加速度" in i.original_text]
        assert len(collocation) >= 1
        assert collocation[0].suggested_text == "提高速度"

    def test_detect_redundant_word(self, plugin, make_context):
        """测试冗余词检测"""
        ctx = make_context("切忌不要在这里吸烟。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        assert len(issues) >= 1
        assert any("切忌不要" in i.original_text for i in issues)

    def test_correct_grammar_no_issue(self, plugin, make_context):
        """测试正确语法不误报"""
        ctx = make_context("我们要努力提高工作效率，认真完成每一项任务。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        high_confidence = [i for i in issues if i.confidence > 0.8]
        assert len(high_confidence) == 0
