"""
固定搭配插件规则服务
"""
from typing import Optional
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.collocation import CollocationRule, CollocationPrompt

logger = get_logger(__name__)


class CollocationRuleService:
    """固定搭配规则服务"""

    def get_rules_by_type(self, rule_type: Optional[str] = None) -> list[CollocationRule]:
        """获取规则列表"""
        with SessionLocal() as session:
            query = select(CollocationRule).where(CollocationRule.enabled == True)
            if rule_type:
                query = query.where(CollocationRule.rule_type == rule_type)
            query = query.order_by(CollocationRule.created_at)
            result = session.execute(query)
            return list(result.scalars().all())

    def get_collocation_errors(self) -> dict[str, tuple[str, str]]:
        """获取搭配错误规则"""
        rules = self.get_rules_by_type("collocation_error")
        return {r.pattern: (r.replacement, r.description or "") for r in rules if r.replacement}

    def get_prompt(self) -> Optional[str]:
        """获取系统提示词"""
        with SessionLocal() as session:
            query = select(CollocationPrompt).where(CollocationPrompt.enabled == True)
            result = session.execute(query)
            prompt = result.scalar_one_or_none()
            return prompt.system_prompt if prompt else None

    def create_rule(
        self,
        rule_type: str,
        pattern: str,
        replacement: Optional[str] = None,
        description: Optional[str] = None,
        confidence: float = 0.9,
    ) -> CollocationRule:
        """创建规则"""
        with SessionLocal() as session:
            rule = CollocationRule(
                rule_type=rule_type,
                pattern=pattern,
                replacement=replacement,
                description=description,
                confidence=confidence,
            )
            session.add(rule)
            session.commit()
            session.refresh(rule)
            logger.info(f"创建collocation规则: {rule_type} - {pattern}")
            return rule

    def update_rule(self, rule_id: str, **kwargs) -> Optional[CollocationRule]:
        """更新规则"""
        with SessionLocal() as session:
            query = select(CollocationRule).where(CollocationRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return None
            for key, value in kwargs.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            session.commit()
            session.refresh(rule)
            logger.info(f"更新collocation规则: {rule_id}")
            return rule

    def delete_rule(self, rule_id: str) -> bool:
        """删除规则"""
        with SessionLocal() as session:
            query = select(CollocationRule).where(CollocationRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return False
            session.delete(rule)
            session.commit()
            logger.info(f"删除collocation规则: {rule_id}")
            return True

    def create_prompt(
        self,
        system_prompt: str,
        description: Optional[str] = None,
        version: Optional[str] = None,
    ) -> CollocationPrompt:
        """创建或更新提示词"""
        with SessionLocal() as session:
            query = select(CollocationPrompt)
            result = session.execute(query)
            prompt = result.scalar_one_or_none()

            if prompt:
                prompt.system_prompt = system_prompt
                prompt.description = description
                prompt.version = version
            else:
                prompt = CollocationPrompt(
                    system_prompt=system_prompt,
                    description=description,
                    version=version,
                )
                session.add(prompt)
            session.commit()
            session.refresh(prompt)
            logger.info("创建/更新collocation提示词")
            return prompt


collocation_rule_service = CollocationRuleService()
