"""
AI 知识错误识别插件
利用大模型检测知识性错误：不当搭配、语义错误、术语错误、
地名错误、时间顺序错误、成语误用等
使用独立提示词表，支持模块化配置
"""
import asyncio
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO
from app.services.llm_client import llm_client, chunk_text
from app.services.rule_services.knowledge_service import knowledge_rule_service

logger = get_logger(__name__)

DEFAULT_SYSTEM_PROMPT = """你是一位专业的中文文档校对专家，专注于知识性错误检测。

你需要检查文本中以下类型的知识性错误：
1. 事实错误：历史事件日期错误、科学常识错误、地理信息错误等
2. 人名/地名错误：错误的人名、地名、机构名称等
3. 数据错误：明显不合理的数字、统计数据等
4. 术语错误：专业术语使用不当或错误
5. 逻辑矛盾：上下文中存在的逻辑矛盾
6. 成语/典故误用：成语使用语境不当或含义理解错误

请以 JSON 格式返回检测结果，格式如下：
{
    "issues": [
        {
            "original_text": "原始文本片段",
            "suggested_text": "建议修改后的文本（如果有）",
            "description": "问题描述",
            "severity": "error/warning/info",
            "sub_type": "fact/name/data/terminology/logic/idiom",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

注意：
- 只报告确定的知识性错误，不要报告语法或标点问题
- 对于不确定的问题，使用较低的 confidence 值
- description 中要说明为什么是错误的，以及正确信息是什么"""


class KnowledgePlugin(BasePlugin):
    """AI 知识错误识别插件"""

    name = "knowledge"
    display_name = "知识错误识别"
    description = "利用大模型检测事实错误、人名地名错误、术语错误、成语误用等知识性错误"
    category = "ai"
    version = "3.0.0"

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.system_prompt: str = ""

    async def initialize(self) -> None:
        """从独立表加载提示词"""
        prompt = knowledge_rule_service.get_prompt()
        if prompt:
            self.system_prompt = prompt
        else:
            self.system_prompt = DEFAULT_SYSTEM_PROMPT
        logger.info("知识错误识别插件初始化完成")

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        chunks = chunk_text(text)

        for offset, chunk in chunks:
            try:
                result = await llm_client.chat_json(
                    system_prompt=self.system_prompt,
                    user_message=f"请检查以下文本中的知识性错误：\n\n{chunk}",
                    temperature=0.1,
                )

                for item in result.get("issues", []):
                    severity_map = {
                        "error": IssueSeverity.ERROR,
                        "warning": IssueSeverity.WARNING,
                        "info": IssueSeverity.INFO,
                    }

                    original = item.get("original_text", "")
                    pos = text.find(original, offset)
                    line_num = text[:pos].count("\n") + 1 if pos >= 0 else None

                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.KNOWLEDGE,
                            severity=severity_map.get(
                                item.get("severity", "warning"), IssueSeverity.WARNING
                            ),
                            original_text=original,
                            suggested_text=item.get("suggested_text"),
                            description=item.get("description", "知识性错误"),
                            position_start=pos if pos >= 0 else None,
                            position_end=pos + len(original) if pos >= 0 else None,
                            line_number=line_num,
                            context=text[max(0, pos - 20) : min(len(text), pos + len(original) + 20)]
                            if pos >= 0
                            else None,
                            rule_id=f"knowledge_{item.get('sub_type', 'general')}",
                            confidence=float(item.get("confidence", 0.7)),
                        )
                    )
            except Exception as e:
                logger.error(f"知识错误检测分段处理失败: {e}", exc_info=True)
                continue

        logger.info(f"知识错误检测完成，发现 {len(issues)} 个问题")
        return issues
