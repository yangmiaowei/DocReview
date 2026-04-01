"""
字词纠错插件单元测试
"""
import pytest
import asyncio

from app.services.plugins.typo_plugin import TypoPlugin
from app.services.pipeline import ProofreadContext
from app.models.models import IssueCategory, IssueSeverity


@pytest.fixture
def plugin():
    p = TypoPlugin()
    asyncio.get_event_loop().run_until_complete(p.initialize())
    return p


@pytest.fixture
def make_context():
    def _make(text: str) -> ProofreadContext:
        return ProofreadContext(text=text)
    return _make


class TestTypoPlugin:
    """字词纠错插件测试"""

    def test_detect_common_typo(self, plugin, make_context):
        """测试常见错别字检测"""
        ctx = make_context("这件事以经发生了很久了。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        assert len(issues) >= 1
        typo_issue = next(
            (i for i in issues if i.original_text == "以经"), None
        )
        assert typo_issue is not None
        assert typo_issue.suggested_text == "已经"
        assert typo_issue.category == IssueCategory.TYPO
        assert typo_issue.severity == IssueSeverity.ERROR

    def test_detect_idiom_typo(self, plugin, make_context):
        """测试成语错别字检测"""
        ctx = make_context("他迫不急待地打开了礼物。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        assert len(issues) >= 1
        typo_issue = next(
            (i for i in issues if i.original_text == "迫不急待"), None
        )
        assert typo_issue is not None
        assert typo_issue.suggested_text == "迫不及待"

    def test_detect_repeat_char(self, plugin, make_context):
        """测试重复字检测"""
        ctx = make_context("这个问题非常重重重要。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        repeat_issues = [i for i in issues if i.rule_id == "typo_repeat_char"]
        assert len(repeat_issues) >= 1

    def test_no_false_positive_on_clean_text(self, plugin, make_context):
        """测试正确文本不应误报"""
        ctx = make_context("今天天气很好，适合出去散步。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        # 正确文本不应该有错别字报告
        typo_issues = [i for i in issues if i.category == IssueCategory.TYPO and i.confidence > 0.8]
        assert len(typo_issues) == 0

    def test_position_tracking(self, plugin, make_context):
        """测试问题位置追踪"""
        text = "这件事以经发生了。"
        ctx = make_context(text)
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        typo_issue = next(
            (i for i in issues if i.original_text == "以经"), None
        )
        assert typo_issue is not None
        assert typo_issue.position_start is not None
        assert text[typo_issue.position_start:typo_issue.position_end] == "以经"

    def test_multiple_typos(self, plugin, make_context):
        """测试多个错别字"""
        ctx = make_context("他以经走头无路了，感概万千。")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        originals = {i.original_text for i in issues}
        assert "以经" in originals
        assert "走头无路" in originals
        assert "感概" in originals

    def test_line_number(self, plugin, make_context):
        """测试行号计算"""
        ctx = make_context("第一行\n第二行\n以经第三行")
        issues = asyncio.get_event_loop().run_until_complete(plugin.proofread(ctx))

        typo_issue = next(
            (i for i in issues if i.original_text == "以经"), None
        )
        assert typo_issue is not None
        assert typo_issue.line_number == 3
