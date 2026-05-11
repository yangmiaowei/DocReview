"""
标点规范插件规则服务
"""
from typing import Optional
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.punctuation import PunctuationRule

logger = get_logger(__name__)


class PunctuationRuleService:
    """标点规范规则服务"""

    def get_rules_by_type(self, rule_type: Optional[str] = None) -> list[PunctuationRule]:
        """获取规则列表"""
        with SessionLocal() as session:
            query = select(PunctuationRule).where(PunctuationRule.enabled == True)
            if rule_type:
                query = query.where(PunctuationRule.rule_type == rule_type)
            query = query.order_by(PunctuationRule.created_at)
            result = session.execute(query)
            return list(result.scalars().all())

    def get_en_cn_mapping(self) -> dict[str, str]:
        """获取中英文标点映射"""
        rules = self.get_rules_by_type("en_cn_mapping")
        return {r.pattern: r.replacement for r in rules if r.replacement}

    def create_rule(
        self,
        rule_type: str,
        pattern: str,
        replacement: Optional[str] = None,
        description: Optional[str] = None,
    ) -> PunctuationRule:
        """创建规则"""
        with SessionLocal() as session:
            rule = PunctuationRule(
                rule_type=rule_type,
                pattern=pattern,
                replacement=replacement,
                description=description,
            )
            session.add(rule)
            session.commit()
            session.refresh(rule)
            logger.info(f"创建punctuation规则: {rule_type} - {pattern}")
            return rule

    def update_rule(self, rule_id: str, **kwargs) -> Optional[PunctuationRule]:
        """更新规则"""
        with SessionLocal() as session:
            query = select(PunctuationRule).where(PunctuationRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return None
            for key, value in kwargs.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            session.commit()
            session.refresh(rule)
            logger.info(f"更新punctuation规则: {rule_id}")
            return rule

    def delete_rule(self, rule_id: str) -> bool:
        """删除规则"""
        with SessionLocal() as session:
            query = select(PunctuationRule).where(PunctuationRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return False
            session.delete(rule)
            session.commit()
            logger.info(f"删除punctuation规则: {rule_id}")
            return True


punctuation_rule_service = PunctuationRuleService()
