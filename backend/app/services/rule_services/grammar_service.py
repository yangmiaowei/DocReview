"""
语法检查插件规则服务
"""
from typing import Optional
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.grammar import GrammarRule

logger = get_logger(__name__)


class GrammarRuleService:
    """语法检查规则服务"""

    def get_rules_by_type(self, rule_type: Optional[str] = None) -> list[GrammarRule]:
        """获取规则列表"""
        with SessionLocal() as session:
            query = select(GrammarRule).where(GrammarRule.enabled == True)
            if rule_type:
                query = query.where(GrammarRule.rule_type == rule_type)
            query = query.order_by(GrammarRule.created_at)
            result = session.execute(query)
            return list(result.scalars().all())

    def get_word_order_rules(self) -> list[tuple[str, Optional[str], str, float]]:
        """获取语序规则"""
        rules = self.get_rules_by_type("word_order")
        return [(r.pattern, r.replacement, r.description or "", r.confidence) for r in rules]

    def get_incomplete_patterns(self) -> list[tuple[str, Optional[str], str, float]]:
        """获取成分残缺规则"""
        rules = self.get_rules_by_type("incomplete")
        return [(r.pattern, r.replacement, r.description or "", r.confidence) for r in rules]

    def get_collocation_errors(self) -> list[tuple[str, Optional[str], Optional[str], float]]:
        """获取搭配不当规则"""
        rules = self.get_rules_by_type("collocation")
        return [(r.pattern, r.replacement, r.description, r.confidence) for r in rules]

    def create_rule(
        self,
        rule_type: str,
        pattern: str,
        replacement: Optional[str] = None,
        description: Optional[str] = None,
        confidence: float = 0.8,
    ) -> GrammarRule:
        """创建规则"""
        with SessionLocal() as session:
            rule = GrammarRule(
                rule_type=rule_type,
                pattern=pattern,
                replacement=replacement,
                description=description,
                confidence=confidence,
            )
            session.add(rule)
            session.commit()
            session.refresh(rule)
            logger.info(f"创建grammar规则: {rule_type} - {pattern}")
            return rule

    def update_rule(self, rule_id: str, **kwargs) -> Optional[GrammarRule]:
        """更新规则"""
        with SessionLocal() as session:
            query = select(GrammarRule).where(GrammarRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return None
            for key, value in kwargs.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            session.commit()
            session.refresh(rule)
            logger.info(f"更新grammar规则: {rule_id}")
            return rule

    def delete_rule(self, rule_id: str) -> bool:
        """删除规则"""
        with SessionLocal() as session:
            query = select(GrammarRule).where(GrammarRule.id == rule_id)
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return False
            session.delete(rule)
            session.commit()
            logger.info(f"删除grammar规则: {rule_id}")
            return True


grammar_rule_service = GrammarRuleService()
