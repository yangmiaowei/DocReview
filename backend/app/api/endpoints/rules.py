"""
规则管理 API
管理各插件独立规则表
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import get_logger
from app.models.plugins.typo import TypoRule
from app.models.plugins.political import PoliticalRule, PoliticalPrompt
from app.models.plugins.grammar import GrammarRule
from app.models.plugins.punctuation import PunctuationRule
from app.models.plugins.collocation import CollocationRule, CollocationPrompt
from app.models.plugins.ideology import IdeologyPrompt
from app.models.plugins.knowledge import KnowledgePrompt
from app.models.plugins.sensitive_word import SensitiveWord
from app.schemas.schemas import (
    PluginRuleCreate,
    PluginRuleUpdate,
    PluginRuleResponse,
    PluginRuleListResponse,
    SensitiveWordCreate,
    SensitiveWordResponse,
    SensitiveWordListResponse,
    PluginPromptCreate,
    PluginPromptResponse,
)

logger = get_logger(__name__)
router = APIRouter(prefix="/rules", tags=["规则管理"])

PLUGIN_MODEL_MAP = {
    "typo": (TypoRule, None),
    "political": (PoliticalRule, PoliticalPrompt),
    "grammar": (GrammarRule, None),
    "punctuation": (PunctuationRule, None),
    "collocation": (CollocationRule, CollocationPrompt),
    "ideology": (None, IdeologyPrompt),
    "knowledge": (None, KnowledgePrompt),
}


@router.get(
    "/{plugin_name}",
    response_model=PluginRuleListResponse,
    summary="获取插件规则列表",
)
async def list_plugin_rules(
    plugin_name: str,
    rule_type: Optional[str] = Query(None, description="规则类型筛选"),
    enabled: Optional[bool] = Query(None, description="启用状态筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取指定插件的规则列表"""
    if plugin_name not in PLUGIN_MODEL_MAP:
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_name}")
    
    RuleModel, _ = PLUGIN_MODEL_MAP[plugin_name]
    if RuleModel is None:
        raise HTTPException(status_code=400, detail=f"插件 {plugin_name} 无规则表")
    
    query = select(RuleModel)
    count_query = select(func.count(RuleModel.id))

    if rule_type:
        query = query.where(RuleModel.rule_type == rule_type)
        count_query = count_query.where(RuleModel.rule_type == rule_type)
    if enabled is not None:
        query = query.where(RuleModel.enabled == enabled)
        count_query = count_query.where(RuleModel.enabled == enabled)

    total = (await db.execute(count_query)).scalar()

    query = query.order_by(RuleModel.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    rules = result.scalars().all()

    return PluginRuleListResponse(
        total=total,
        rules=[PluginRuleResponse.model_validate(r) for r in rules],
    )


@router.post(
    "/{plugin_name}",
    response_model=PluginRuleResponse,
    summary="创建插件规则",
)
async def create_plugin_rule(
    plugin_name: str,
    request: PluginRuleCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建插件规则"""
    if plugin_name not in PLUGIN_MODEL_MAP:
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_name}")
    
    RuleModel, _ = PLUGIN_MODEL_MAP[plugin_name]
    if RuleModel is None:
        raise HTTPException(status_code=400, detail=f"插件 {plugin_name} 无规则表")
    
    rule = RuleModel(
        rule_type=request.rule_type,
        pattern=request.pattern,
        replacement=request.replacement,
        description=request.description,
        severity=getattr(request, 'severity', 'warning'),
        confidence=getattr(request, 'confidence', 0.8),
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)

    logger.info(f"创建规则: {plugin_name}.{request.rule_type}")
    return PluginRuleResponse.model_validate(rule)


@router.delete(
    "/{plugin_name}/{rule_id}",
    summary="删除插件规则",
)
async def delete_plugin_rule(
    plugin_name: str,
    rule_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除插件规则"""
    if plugin_name not in PLUGIN_MODEL_MAP:
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_name}")
    
    RuleModel, _ = PLUGIN_MODEL_MAP[plugin_name]
    if RuleModel is None:
        raise HTTPException(status_code=400, detail=f"插件 {plugin_name} 无规则表")
    
    query = select(RuleModel).where(RuleModel.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")

    await db.delete(rule)
    await db.commit()

    logger.info(f"删除规则: {plugin_name}.{rule_id}")
    return {"message": "删除成功"}


@router.get(
    "/{plugin_name}/prompt",
    response_model=PluginPromptResponse,
    summary="获取插件提示词",
)
async def get_plugin_prompt(
    plugin_name: str,
    db: AsyncSession = Depends(get_db),
):
    """获取指定插件的系统提示词"""
    if plugin_name not in PLUGIN_MODEL_MAP:
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_name}")
    
    _, PromptModel = PLUGIN_MODEL_MAP[plugin_name]
    if PromptModel is None:
        raise HTTPException(status_code=400, detail=f"插件 {plugin_name} 无提示词表")
    
    query = select(PromptModel).where(PromptModel.enabled == True)
    result = await db.execute(query)
    prompt = result.scalar_one_or_none()

    if not prompt:
        raise HTTPException(status_code=404, detail=f"插件 {plugin_name} 的提示词不存在")

    return PluginPromptResponse.model_validate(prompt)


@router.post(
    "/{plugin_name}/prompt",
    response_model=PluginPromptResponse,
    summary="创建/更新插件提示词",
)
async def create_or_update_plugin_prompt(
    plugin_name: str,
    request: PluginPromptCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建或更新插件提示词"""
    if plugin_name not in PLUGIN_MODEL_MAP:
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_name}")
    
    _, PromptModel = PLUGIN_MODEL_MAP[plugin_name]
    if PromptModel is None:
        raise HTTPException(status_code=400, detail=f"插件 {plugin_name} 无提示词表")
    
    query = select(PromptModel)
    result = await db.execute(query)
    prompt = result.scalar_one_or_none()

    if prompt:
        prompt.system_prompt = request.system_prompt
        prompt.description = request.description
        prompt.version = request.version
    else:
        prompt = PromptModel(
            system_prompt=request.system_prompt,
            description=request.description,
            version=request.version,
        )
        db.add(prompt)

    await db.commit()
    await db.refresh(prompt)

    logger.info(f"创建/更新提示词: {plugin_name}")
    return PluginPromptResponse.model_validate(prompt)


# ==================== 敏感词管理 ====================

@router.get(
    "/sensitive-words",
    response_model=SensitiveWordListResponse,
    summary="获取敏感词列表",
)
async def list_sensitive_words(
    category: Optional[str] = Query(None, description="类别筛选"),
    enabled: Optional[bool] = Query(None, description="启用状态筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取敏感词列表"""
    query = select(SensitiveWord)
    count_query = select(func.count(SensitiveWord.id))

    if category:
        query = query.where(SensitiveWord.category == category)
        count_query = count_query.where(SensitiveWord.category == category)
    if enabled is not None:
        query = query.where(SensitiveWord.enabled == enabled)
        count_query = count_query.where(SensitiveWord.enabled == enabled)

    total = (await db.execute(count_query)).scalar()

    query = query.order_by(SensitiveWord.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    words = result.scalars().all()

    return SensitiveWordListResponse(
        total=total,
        words=[SensitiveWordResponse.model_validate(w) for w in words],
    )


@router.post(
    "/sensitive-words",
    response_model=SensitiveWordResponse,
    summary="创建敏感词",
)
async def create_sensitive_word(
    request: SensitiveWordCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建敏感词"""
    word = SensitiveWord(
        word=request.word,
        category=request.category,
        severity=request.severity,
        source=request.source,
    )
    db.add(word)
    await db.commit()
    await db.refresh(word)

    logger.info(f"创建敏感词: {request.word} ({request.category})")
    return SensitiveWordResponse.model_validate(word)


@router.delete(
    "/sensitive-words/{word_id}",
    summary="删除敏感词",
)
async def delete_sensitive_word(
    word_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除敏感词"""
    query = select(SensitiveWord).where(SensitiveWord.id == word_id)
    result = await db.execute(query)
    word = result.scalar_one_or_none()

    if not word:
        raise HTTPException(status_code=404, detail="敏感词不存在")

    await db.delete(word)
    await db.commit()

    logger.info(f"删除敏感词: {word_id}")
    return {"message": "删除成功"}


@router.post(
    "/sensitive-words/batch",
    summary="批量创建敏感词",
)
async def batch_create_sensitive_words(
    words: list[SensitiveWordCreate],
    db: AsyncSession = Depends(get_db),
):
    """批量创建敏感词"""
    for w in words:
        word = SensitiveWord(
            word=w.word,
            category=w.category,
            severity=w.severity,
            source=w.source,
        )
        db.add(word)

    await db.commit()
    logger.info(f"批量创建敏感词: {len(words)}条")
    return {"message": f"成功创建 {len(words)} 条敏感词"}
