"""
文档解析模块
支持 .docx、.pdf、.txt、.md 格式的文档解析
"""
import os
from abc import ABC, abstractmethod
from typing import Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class BaseParser(ABC):
    """文档解析基类"""

    supported_extensions: list[str] = []

    @abstractmethod
    async def parse(self, file_path: str) -> str:
        """
        解析文档并返回纯文本内容
        Args:
            file_path: 文件路径
        Returns:
            纯文本内容
        """
        raise NotImplementedError

    @classmethod
    def can_parse(cls, file_path: str) -> bool:
        """判断是否支持该文件格式"""
        ext = os.path.splitext(file_path)[1].lower()
        return ext in cls.supported_extensions


class TxtParser(BaseParser):
    """纯文本文件解析器"""

    supported_extensions = [".txt"]

    async def parse(self, file_path: str) -> str:
        encodings = ["utf-8", "gbk", "gb2312", "gb18030", "latin-1"]
        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    content = f.read()
                logger.info(f"TXT 文件解析成功 ({encoding}): {file_path}")
                return content
            except (UnicodeDecodeError, UnicodeError):
                continue
        raise ValueError(f"无法识别文件编码: {file_path}")


class MarkdownParser(BaseParser):
    """Markdown 文件解析器"""

    supported_extensions = [".md", ".markdown"]

    async def parse(self, file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        # Markdown 保留原始文本（包含标记），校对时保持标记完整性
        logger.info(f"Markdown 文件解析成功: {file_path}")
        return content


class DocxParser(BaseParser):
    """Word 文档解析器"""

    supported_extensions = [".docx"]

    async def parse(self, file_path: str) -> str:
        try:
            from docx import Document
        except ImportError:
            raise RuntimeError("请安装 python-docx: pip install python-docx")

        doc = Document(file_path)
        paragraphs = []

        # 提取正文段落
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)

        # 提取表格内容
        for table in doc.tables:
            for row in table.rows:
                row_texts = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_texts.append(cell_text)
                if row_texts:
                    paragraphs.append(" | ".join(row_texts))

        content = "\n".join(paragraphs)
        logger.info(f"DOCX 文件解析成功: {file_path}, {len(content)} 字符")
        return content


class PdfParser(BaseParser):
    """PDF 文档解析器"""

    supported_extensions = [".pdf"]

    async def parse(self, file_path: str) -> str:
        try:
            import pdfplumber
        except ImportError:
            raise RuntimeError("请安装 pdfplumber: pip install pdfplumber")

        pages_text = []
        with pdfplumber.open(file_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if text:
                    pages_text.append(text.strip())

                # 提取表格
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        row_texts = [cell.strip() for cell in row if cell and cell.strip()]
                        if row_texts:
                            pages_text.append(" | ".join(row_texts))

        content = "\n".join(pages_text)
        logger.info(f"PDF 文件解析成功: {file_path}, {len(content)} 字符, {len(pages_text)} 页")
        return content


class DocumentParserFactory:
    """文档解析工厂"""

    _parsers: list[type[BaseParser]] = [
        TxtParser,
        MarkdownParser,
        DocxParser,
        PdfParser,
    ]

    @classmethod
    def get_parser(cls, file_path: str) -> BaseParser:
        """
        根据文件扩展名获取对应的解析器
        Args:
            file_path: 文件路径
        Returns:
            解析器实例
        Raises:
            ValueError: 不支持的文件格式
        """
        for parser_cls in cls._parsers:
            if parser_cls.can_parse(file_path):
                return parser_cls()

        ext = os.path.splitext(file_path)[1].lower()
        supported = []
        for p in cls._parsers:
            supported.extend(p.supported_extensions)
        raise ValueError(
            f"不支持的文件格式: {ext}，支持的格式: {', '.join(supported)}"
        )

    @classmethod
    async def parse(cls, file_path: str) -> str:
        """
        解析文档
        Args:
            file_path: 文件路径
        Returns:
            纯文本内容
        """
        parser = cls.get_parser(file_path)
        return await parser.parse(file_path)

    @classmethod
    def supported_formats(cls) -> list[str]:
        """获取支持的文件格式列表"""
        formats = []
        for parser_cls in cls._parsers:
            formats.extend(parser_cls.supported_extensions)
        return formats
