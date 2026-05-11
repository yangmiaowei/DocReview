"""
字词纠错插件规则服务
"""
from typing import Optional
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.typo import TypoRule

logger = get_logger(__name__)


class TypoRuleService:
    """字词纠错规则服务"""

    def get_rules_by_type(self, rule_type: Optional[str] = None) -> list[TypoRule]:
        """获取规则列表"""
        with SessionLocal() as session:
            query = select(TypoRule).where(TypoRule.enabled == True)
            if rule_type:
                query = query.where(TypoRule.rule_type == rule_type)
            query = query.order_by(TypoRule.created_at)
            result = session.execute(query)
            return list(result.scalars().all())

    def get_typo_dict(self) -> dict[str, str]:
        """获取错别字词典"""
        rules = self.get_rules_by_type("typo_dict")
        return {r.pattern: r.replacement for r in rules if r.replacement}

    def get_de_patterns(self) -> list[tuple[str, str, str]]:
        """获取的地得规则"""
        rules = self.get_rules_by_type("de_pattern")
        return [(r.pattern, r.replacement, r.description or "") for r in rules if r.replacement]

    def get_repeat_whitelist(self) -> str:
        """获取重复字符白名单"""
        rules = self.get_rules_by_type("repeat_whitelist")
        return "".join(r.pattern for r in rules)

    def create_rule(
        self,
        rule_type: str,
        pattern: str,
        replacement: Optional[str] = None,
        description: Optional[str] = None,
        severity: str = "warning",
        confidence: float = 0.8,
    ) -> TypoRule:
        """创建规则"""
        with SessionLocal() as session:
            rule = TypoRule(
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
            logger.info(f"创建typo规则: {rule_type} - {pattern}")
            return rule

    def update_rule(self, rule_id: str, **kwargs) -> Optional[TypoRule]:
        """更新规则"""
        with SessionLocal() as session:
            query = select(TypoRule).where(TypoRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return None
            for key, value in kwargs.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            session.commit()
            session.refresh(rule)
            logger.info(f"更新typo规则: {rule_id}")
            return rule

    def delete_rule(self, rule_id: str) -> bool:
        """删除规则"""
        with SessionLocal() as session:
            query = select(TypoRule).where(TypoRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return False
            session.delete(rule)
            session.commit()
            logger.info(f"删除typo规则: {rule_id}")
            return True


typo_rule_service = TypoRuleService()
