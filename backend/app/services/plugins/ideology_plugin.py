"""
意识形态风险提示插件
检测涉及主权争议、宗教敏感、民族问题等意识形态风险
使用独立提示词表，支持模块化配置
"""
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO
from app.services.llm_client import llm_client, chunk_text
from app.services.rule_services.ideology_service import ideology_rule_service

logger = get_logger(__name__)

DEFAULT_SYSTEM_PROMPT = """你是一位专业的中文文稿审核专家，专注于意识形态风险识别。

你需要识别文本中以下类型的意识形态风险：
1. 主权争议：涉及领土、领海、领空主权争议的不当表述
2. 宗教敏感：涉及宗教信仰、宗教活动的不当或敏感表述
3. 民族问题：涉及民族关系、少数民族政策的不当表述
4. 历史虚无主义：否定历史事实、歪曲历史的表述
5. 意识形态渗透：可能涉及西方意识形态渗透的内容
6. 社会敏感：涉及社会稳定、群体事件等敏感话题

请以 JSON 格式返回检测结果：
{
    "issues": [
        {
            "original_text": "风险文本片段",
            "description": "风险说明",
            "severity": "error/warning/info",
            "sub_type": "sovereignty/religion/ethnicity/history/infiltration/social",
            "risk_level": "high/medium/low",
            "suggestion": "处理建议",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

重要提醒：
- 意识形态问题需要谨慎判断，避免过度报警
- 区分客观描述和立场表达
- 对于学术讨论中的引用应适当放宽
- 标注风险等级方便人工复核"""


class IdeologyPlugin(BasePlugin):
    """意识形态风险提示插件"""

    name = "ideology"
    display_name = "意识形态风险提示"
    description = "检测涉及主权争议、宗教敏感、民族问题等意识形态风险内容"
    category = "ai"
    version = "3.0.0"

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.system_prompt: str = ""

    async def initialize(self) -> None:
        """从独立表加载提示词"""
        prompt = ideology_rule_service.get_prompt()
        if prompt:
            self.system_prompt = prompt
        else:
            self.system_prompt = DEFAULT_SYSTEM_PROMPT
        logger.info("意识形态风险提示插件初始化完成")

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        chunks = chunk_text(text)

        for offset, chunk in chunks:
            try:
                result = await llm_client.chat_json(
                    system_prompt=self.system_prompt,
                    user_message=f"请识别以下文本中的意识形态风险：\n\n{chunk}",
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

                    risk_level = item.get("risk_level", "medium")
                    suggestion = item.get("suggestion", "")
                    desc = item.get("description", "意识形态风险")
                    if suggestion:
                        desc += f"。处理建议：{suggestion}"
                    desc += f"（风险等级：{risk_level}）"

                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.IDEOLOGY,
                            severity=severity_map.get(
                                item.get("severity", "warning"), IssueSeverity.WARNING
                            ),
                            original_text=original,
                            suggested_text=None,
                            description=desc,
                            position_start=pos if pos >= 0 else None,
                            position_end=pos + len(original) if pos >= 0 else None,
                            line_number=line_num,
                            context=text[
                                max(0, pos - 20) : min(len(text), pos + len(original) + 20)
                            ]
                            if pos >= 0
                            else None,
                            rule_id=f"ideology_{item.get('sub_type', 'general')}",
                            confidence=float(item.get("confidence", 0.6)),
                        )
                    )
            except Exception as e:
                logger.error(f"意识形态风险检测分段失败: {e}", exc_info=True)
                continue

        logger.info(f"意识形态风险检测完成，发现 {len(issues)} 个问题")
        return issues
