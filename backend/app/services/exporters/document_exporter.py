"""
文档导出服务
支持导出修改后的文档，保持原格式
"""
import os
import tempfile
import uuid
from typing import TYPE_CHECKING

from app.core.logging import get_logger

if TYPE_CHECKING:
    from app.models.models import ProofreadIssue

logger = get_logger(__name__)


class DocumentExporter:
    """文档导出器"""

    async def export(
        self,
        file_path: str,
        original_content: str,
        issues: list["ProofreadIssue"],
    ) -> str:
        """
        导出修改后的文档
        Args:
            file_path: 原始文件路径
            original_content: 原始文本内容
            issues: 需要应用的问题列表（已按position降序排列）
        Returns:
            导出文件路径
        """
        ext = os.path.splitext(file_path)[1].lower()

        if ext == ".docx":
            return await self._export_docx(file_path, issues)
        elif ext in (".txt", ".md", ".markdown"):
            return await self._export_text(original_content, issues, ext)
        elif ext == ".pdf":
            raise ValueError("PDF 不支持原格式导出")
        else:
            raise ValueError(f"不支持的导出格式: {ext}")

    async def _export_text(
        self,
        content: str,
        issues: list["ProofreadIssue"],
        ext: str,
    ) -> str:
        """导出纯文本文件"""
        content_list = list(content)

        for issue in issues:
            if issue.position_start is None or issue.position_end is None:
                continue

            new_text = issue.edited_text or issue.suggested_text or ""
            start = issue.position_start
            end = issue.position_end

            if start < len(content_list) and end <= len(content_list):
                content_list[start:end] = list(new_text)
                logger.debug(f"替换位置 {start}-{end}: '{issue.original_text}' -> '{new_text}'")

        new_content = "".join(content_list)

        output_dir = tempfile.gettempdir()
        output_path = os.path.join(output_dir, f"{uuid.uuid4()}{ext}")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(new_content)

        logger.info(f"文本文件导出成功: {output_path}")
        return output_path

    async def _export_docx(
        self,
        file_path: str,
        issues: list["ProofreadIssue"],
    ) -> str:
        """导出 Word 文档"""
        try:
            from docx import Document
        except ImportError:
            raise RuntimeError("请安装 python-docx: pip install python-docx")

        doc = Document(file_path)

        for issue in issues:
            if issue.position_start is None or issue.position_end is None:
                continue

            new_text = issue.edited_text or issue.suggested_text or ""
            self._replace_in_docx(doc, issue.original_text, new_text)

        output_dir = tempfile.gettempdir()
        output_path = os.path.join(output_dir, f"{uuid.uuid4()}.docx")
        doc.save(output_path)

        logger.info(f"DOCX 文件导出成功: {output_path}")
        return output_path

    def _replace_in_docx(self, doc: "Document", old_text: str, new_text: str) -> bool:
        """
        在 Word 文档中替换文本
        Args:
            doc: Document 对象
            old_text: 原文本
            new_text: 新文本
        Returns:
            是否替换成功
        """
        replaced = False

        for paragraph in doc.paragraphs:
            if old_text in paragraph.text:
                for run in paragraph.runs:
                    if old_text in run.text:
                        run.text = run.text.replace(old_text, new_text)
                        replaced = True
                        break
                if not replaced:
                    full_text = paragraph.text
                    if old_text in full_text:
                        new_full_text = full_text.replace(old_text, new_text)
                        for run in paragraph.runs:
                            run.text = ""
                        if paragraph.runs:
                            paragraph.runs[0].text = new_full_text
                        else:
                            paragraph.add_run(new_full_text)
                        replaced = True

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        if old_text in paragraph.text:
                            for run in paragraph.runs:
                                if old_text in run.text:
                                    run.text = run.text.replace(old_text, new_text)
                                    replaced = True

        return replaced
