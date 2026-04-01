"""
标点规范插件单元测试
"""
import pytest
import asyncio

from app.services.plugins.punctuation_plugin import PunctuationPlugin
from app.services.pipeline import ProofreadContext
from app.models.models import IssueCategory


@pytest.fixture
def plugin():
    return PunctuationPlugin()


@pytest.fixture
def make_context():
    def _make(text: str) -> ProofreadContext:
        return ProofreadContext(text=text)
    return _make


class TestPunctuationPlugin:
    """标点规范插件测试"""

    def test_detect_repeated_punctuation(self, plugin, make_context):
        """测试重复标点检测"""
        ctx = make_context("这是什么？？太好了！！")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        repeated = [i for i in issues if i.rule_id == "punct_repeated"]
        assert len(repeated) >= 2

    def test_detect_mixed_cn_en_punctuation(self, plugin, make_context):
        """测试中英文标点混用检测"""
        ctx = make_context("我今天很开心,因为天气好.")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        mixed = [i for i in issues if i.rule_id == "punct_mixed_en_cn"]
        assert len(mixed) >= 1

    def test_no_false_positive_in_english_context(self, plugin, make_context):
        """测试英文语境中不误报"""
        ctx = make_context("Please visit http://example.com for more info.")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        mixed = [i for i in issues if i.rule_id == "punct_mixed_en_cn"]
        assert len(mixed) == 0

    def test_detect_wrong_ellipsis(self, plugin, make_context):
        """测试省略号不规范"""
        ctx = make_context("他说话断断续续的...不知道在说什么。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        ellipsis_issues = [i for i in issues if i.rule_id == "punct_ellipsis"]
        assert len(ellipsis_issues) >= 1

    def test_detect_book_title_comma(self, plugin, make_context):
        """测试书名号内顿号"""
        ctx = make_context("他读了《红楼梦、水浒传》两本书。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        book_issues = [i for i in issues if i.rule_id == "punct_book_title_comma"]
        assert len(book_issues) >= 1

    def test_correct_punctuation_no_issue(self, plugin, make_context):
        """测试正确标点不误报"""
        ctx = make_context("今天天气很好，我们去公园散步吧。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        # 只检查高置信度的问题
        high_confidence = [i for i in issues if i.confidence > 0.8]
        assert len(high_confidence) == 0
