"""
规则管理 API
管理插件规则、敏感词和系统提示词
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import get_logger
from app.models.models import PluginRule, PluginPrompt, SensitiveWord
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
from app.services.rule_service import rule_service

logger = get_logger(__name__)
router = APIRouter(prefix="/rules", tags=["规则管理"])


# ==================== 插件规则 ====================

@router.get(
    "",
    response_model=PluginRuleListResponse,
    summary="获取规则列表",
)
async def list_rules(
    plugin_name: Optional[str] = Query(None, description="插件名称筛选"),
    rule_type: Optional[str] = Query(None, description="规则类型筛选"),
    enabled: Optional[bool] = Query(None, description="启用状态筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(50, ge=1, le=200, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取插件规则列表"""
    query = select(PluginRule)
    count_query = select(func.count(PluginRule.id))

    if plugin_name:
        query = query.where(PluginRule.plugin_name == plugin_name)
        count_query = count_query.where(PluginRule.plugin_name == plugin_name)
    if rule_type:
        query = query.where(PluginRule.rule_type == rule_type)
        count_query = count_query.where(PluginRule.rule_type == rule_type)
    if enabled is not None:
        query = query.where(PluginRule.enabled == enabled)
        count_query = count_query.where(PluginRule.enabled == enabled)

    total = (await db.execute(count_query)).scalar()

    query = query.order_by(PluginRule.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    rules = result.scalars().all()

    return PluginRuleListResponse(
        total=total,
        rules=[PluginRuleResponse.model_validate(r) for r in rules],
    )


@router.post(
    "",
    response_model=PluginRuleResponse,
    summary="创建规则",
)
async def create_rule(
    request: PluginRuleCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建插件规则"""
    rule = PluginRule(
        plugin_name=request.plugin_name,
        rule_type=request.rule_type,
        pattern=request.pattern,
        replacement=request.replacement,
        description=request.description,
        severity=request.severity,
        confidence=request.confidence,
        category=request.category,
        metadata=request.metadata,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)

    logger.info(f"创建规则: {request.plugin_name}.{request.rule_type}")
    return PluginRuleResponse.model_validate(rule)


@router.get(
    "/{rule_id}",
    response_model=PluginRuleResponse,
    summary="获取规则详情",
)
async def get_rule(
    rule_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取单个规则详情"""
    query = select(PluginRule).where(PluginRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")

    return PluginRuleResponse.model_validate(rule)


@router.put(
    "/{rule_id}",
    response_model=PluginRuleResponse,
    summary="更新规则",
)
async def update_rule(
    rule_id: UUID,
    request: PluginRuleUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新插件规则"""
    query = select(PluginRule).where(PluginRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")

    update_data = request.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(rule, key, value)

    await db.commit()
    await db.refresh(rule)

    logger.info(f"更新规则: {rule_id}")
    return PluginRuleResponse.model_validate(rule)


@router.delete(
    "/{rule_id}",
    summary="删除规则",
)
async def delete_rule(
    rule_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """删除插件规则"""
    query = select(PluginRule).where(PluginRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")

    await db.delete(rule)
    await db.commit()

    logger.info(f"删除规则: {rule_id}")
    return {"message": "删除成功"}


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
    word_id: UUID,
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


# ==================== 提示词管理 ====================

@router.get(
    "/prompts",
    response_model=list[PluginPromptResponse],
    summary="获取提示词列表",
)
async def list_prompts(
    db: AsyncSession = Depends(get_db),
):
    """获取所有插件提示词"""
    query = select(PluginPrompt).order_by(PluginPrompt.plugin_name)
    result = await db.execute(query)
    prompts = result.scalars().all()

    return [PluginPromptResponse.model_validate(p) for p in prompts]


@router.get(
    "/prompts/{plugin_name}",
    response_model=PluginPromptResponse,
    summary="获取插件提示词",
)
async def get_prompt(
    plugin_name: str,
    db: AsyncSession = Depends(get_db),
):
    """获取指定插件的系统提示词"""
    query = select(PluginPrompt).where(PluginPrompt.plugin_name == plugin_name)
    result = await db.execute(query)
    prompt = result.scalar_one_or_none()

    if not prompt:
        raise HTTPException(status_code=404, detail=f"插件 {plugin_name} 的提示词不存在")

    return PluginPromptResponse.model_validate(prompt)


@router.post(
    "/prompts",
    response_model=PluginPromptResponse,
    summary="创建/更新提示词",
)
async def create_or_update_prompt(
    request: PluginPromptCreate,
    db: AsyncSession = Depends(get_db),
):
    """创建或更新插件提示词"""
    query = select(PluginPrompt).where(PluginPrompt.plugin_name == request.plugin_name)
    result = await db.execute(query)
    prompt = result.scalar_one_or_none()

    if prompt:
        prompt.system_prompt = request.system_prompt
        prompt.description = request.description
        prompt.version = request.version
    else:
        prompt = PluginPrompt(
            plugin_name=request.plugin_name,
            system_prompt=request.system_prompt,
            description=request.description,
            version=request.version,
        )
        db.add(prompt)

    await db.commit()
    await db.refresh(prompt)

    logger.info(f"创建/更新提示词: {request.plugin_name}")
    return PluginPromptResponse.model_validate(prompt)


@router.delete(
    "/prompts/{plugin_name}",
    summary="删除提示词",
)
async def delete_prompt(
    plugin_name: str,
    db: AsyncSession = Depends(get_db),
):
    """删除插件提示词"""
    query = select(PluginPrompt).where(PluginPrompt.plugin_name == plugin_name)
    result = await db.execute(query)
    prompt = result.scalar_one_or_none()

    if not prompt:
        raise HTTPException(status_code=404, detail="提示词不存在")

    await db.delete(prompt)
    await db.commit()

    logger.info(f"删除提示词: {plugin_name}")
    return {"message": "删除成功"}
