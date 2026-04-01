"""
文档解析器单元测试
"""
import os
import pytest
import asyncio
import tempfile

from app.services.parsers.document_parser import (
    DocumentParserFactory,
    TxtParser,
    MarkdownParser,
)


class TestTxtParser:
    """纯文本解析器测试"""

    def test_parse_utf8(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("这是一段测试文本。\n第二行内容。")
            f.flush()
            parser = TxtParser()
            content = asyncio.get_event_loop().run_until_complete(parser.parse(f.name))
            assert "测试文本" in content
            assert "第二行" in content
            os.unlink(f.name)

    def test_can_parse(self):
        assert TxtParser.can_parse("test.txt")
        assert not TxtParser.can_parse("test.docx")


class TestMarkdownParser:
    """Markdown 解析器测试"""

    def test_parse_markdown(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write("# 标题\n\n这是正文内容。\n\n- 列表项1\n- 列表项2")
            f.flush()
            parser = MarkdownParser()
            content = asyncio.get_event_loop().run_until_complete(parser.parse(f.name))
            assert "# 标题" in content
            assert "正文内容" in content
            os.unlink(f.name)


class TestDocumentParserFactory:
    """文档解析工厂测试"""

    def test_get_parser_txt(self):
        parser = DocumentParserFactory.get_parser("test.txt")
        assert isinstance(parser, TxtParser)

    def test_get_parser_md(self):
        parser = DocumentParserFactory.get_parser("test.md")
        assert isinstance(parser, MarkdownParser)

    def test_unsupported_format(self):
        with pytest.raises(ValueError, match="不支持的文件格式"):
            DocumentParserFactory.get_parser("test.xyz")

    def test_supported_formats(self):
        formats = DocumentParserFactory.supported_formats()
        assert ".txt" in formats
        assert ".md" in formats
        assert ".docx" in formats
        assert ".pdf" in formats
