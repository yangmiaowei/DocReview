"""
政治差错检测插件规则服务
"""
from typing import Optional
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.political import PoliticalRule, PoliticalPrompt
from app.models.models import IssueSeverity
from app.core.normalizers import normalize_severity

logger = get_logger(__name__)


class PoliticalRuleService:
    """政治差错规则服务"""

    def get_rules_by_type(self, rule_type: Optional[str] = None) -> list[PoliticalRule]:
        """获取规则列表"""
        with SessionLocal() as session:
            query = select(PoliticalRule).where(PoliticalRule.enabled == True)
            if rule_type:
                query = query.where(PoliticalRule.rule_type == rule_type)
            query = query.order_by(PoliticalRule.created_at)
            result = session.execute(query)
            return list(result.scalars().all())

    def get_political_rules(self) -> list[tuple[str, Optional[str], str, IssueSeverity, float]]:
        """获取政治表述规则"""
        rules = self.get_rules_by_type("political_rule")
        result = []
        for r in rules:
            severity = normalize_severity(r.severity)
            result.append((r.pattern, r.replacement, r.description or "", severity, r.confidence))
        return result

    def get_institution_names(self) -> dict[str, str]:
        """获取机构名称规则"""
        rules = self.get_rules_by_type("institution_name")
        return {r.pattern: r.replacement for r in rules if r.replacement}

    def get_prompt(self) -> Optional[str]:
        """获取系统提示词"""
        with SessionLocal() as session:
            query = select(PoliticalPrompt).where(PoliticalPrompt.enabled == True)
            result = session.execute(query)
            prompt = result.scalar_one_or_none()
            return prompt.system_prompt if prompt else None

    def create_rule(
        self,
        rule_type: str,
        pattern: str,
        replacement: Optional[str] = None,
        description: Optional[str] = None,
        severity: str = "warning",
        confidence: float = 0.8,
    ) -> PoliticalRule:
        """创建规则"""
        with SessionLocal() as session:
            rule = PoliticalRule(
                rule_type=rule_type,
                pattern=pattern,
                replacement=replacement,
                description=description,
                severity=severity,
                confidence=confidence,
            )
            session.add(rule)
            session.commit()
            session.refresh(rule)
            logger.info(f"创建political规则: {rule_type} - {pattern}")
            return rule

    def update_rule(self, rule_id: str, **kwargs) -> Optional[PoliticalRule]:
        """更新规则"""
        with SessionLocal() as session:
            query = select(PoliticalRule).where(PoliticalRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return None
            for key, value in kwargs.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            session.commit()
            session.refresh(rule)
            logger.info(f"更新political规则: {rule_id}")
            return rule

    def delete_rule(self, rule_id: str) -> bool:
        """删除规则"""
        with SessionLocal() as session:
            query = select(PoliticalRule).where(PoliticalRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return False
            session.delete(rule)
            session.commit()
            logger.info(f"删除political规则: {rule_id}")
            return True

    def create_prompt(
        self,
        system_prompt: str,
        description: Optional[str] = None,
        version: Optional[str] = None,
    ) -> PoliticalPrompt:
        """创建或更新提示词"""
        with SessionLocal() as session:
            query = select(PoliticalPrompt)
            result = session.execute(query)
            prompt = result.scalar_one_or_none()

            if prompt:
                prompt.system_prompt = system_prompt
                prompt.description = description
                prompt.version = version
            else:
                prompt = PoliticalPrompt(
                    system_prompt=system_prompt,
                    description=description,
                    version=version,
                )
                session.add(prompt)
            session.commit()
            session.refresh(prompt)
            logger.info("创建/更新political提示词")
            return prompt


political_rule_service = PoliticalRuleService()
