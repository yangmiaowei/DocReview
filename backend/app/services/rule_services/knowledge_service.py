"""
知识错误识别插件规则服务
"""
from typing import Optional
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.knowledge import KnowledgePrompt

logger = get_logger(__name__)


class KnowledgeRuleService:
    """知识错误规则服务"""

    def get_prompt(self) -> Optional[str]:
        """获取系统提示词"""
        with SessionLocal() as session:
            query = select(KnowledgePrompt).where(KnowledgePrompt.enabled == True)
            result = session.execute(query)
            prompt = result.scalar_one_or_none()
            return prompt.system_prompt if prompt else None

    def create_prompt(
        self,
        system_prompt: str,
        description: Optional[str] = None,
        version: Optional[str] = None,
    ) -> KnowledgePrompt:
        """创建或更新提示词"""
        with SessionLocal() as session:
            query = select(KnowledgePrompt)
            result = session.execute(query)
            prompt = result.scalar_one_or_none()

            if prompt:
                prompt.system_prompt = system_prompt
                prompt.description = description
                prompt.version = version
            else:
                prompt = KnowledgePrompt(
                    system_prompt=system_prompt,
                    description=description,
                    version=version,
                )
                session.add(prompt)
            session.commit()
            session.refresh(prompt)
            logger.info("创建/更新knowledge提示词")
            return prompt


knowledge_rule_service = KnowledgeRuleService()
