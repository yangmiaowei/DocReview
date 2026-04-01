"""
插件管理 API
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import get_logger
from app.models.models import PluginConfig
from app.schemas.schemas import (
    PluginConfigResponse,
    PluginConfigUpdateRequest,
    PluginListResponse,
)
from app.services.pipeline import pipeline_engine

logger = get_logger(__name__)
router = APIRouter(prefix="/plugins", tags=["插件管理"])


@router.get(
    "",
    response_model=PluginListResponse,
    summary="获取插件列表",
    description="获取所有已注册的校对插件及其配置",
)
async def list_plugins():
    """获取所有注册的校对插件"""
    plugins = pipeline_engine.list_plugins()
    return PluginListResponse(
        plugins=[
            PluginConfigResponse(
                plugin_name=p["name"],
                display_name=p["display_name"],
                enabled=p["enabled"],
                priority=p["priority"],
                description=p["description"],
            )
            for p in plugins
        ]
    )


@router.get(
    "/{plugin_name}",
    response_model=PluginConfigResponse,
    summary="获取插件详情",
)
async def get_plugin(plugin_name: str):
    """获取单个插件详情"""
    plugin = pipeline_engine.get_plugin(plugin_name)
    if not plugin:
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_name}")

    plugins = pipeline_engine.list_plugins()
    plugin_info = next((p for p in plugins if p["name"] == plugin_name), None)

    return PluginConfigResponse(
        plugin_name=plugin.name,
        display_name=plugin.display_name,
        enabled=plugin.enabled,
        priority=plugin_info["priority"] if plugin_info else 0,
        description=plugin.description,
        config=plugin.config,
    )


@router.put(
    "/{plugin_name}",
    response_model=PluginConfigResponse,
    summary="更新插件配置",
    description="启用/禁用插件或更新插件优先级和配置",
)
async def update_plugin(
    plugin_name: str,
    request: PluginConfigUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """更新插件配置"""
    plugin = pipeline_engine.get_plugin(plugin_name)
    if not plugin:
        raise HTTPException(status_code=404, detail=f"插件不存在: {plugin_name}")

    # 更新运行时状态
    if request.enabled is not None:
        plugin.enabled = request.enabled

    if request.config is not None:
        plugin.config.update(request.config)

    # 持久化到数据库
    stmt = select(PluginConfig).where(PluginConfig.plugin_name == plugin_name)
    result = await db.execute(stmt)
    db_config = result.scalar_one_or_none()

    if not db_config:
        db_config = PluginConfig(
            plugin_name=plugin.name,
            display_name=plugin.display_name,
            enabled=plugin.enabled,
            priority=request.priority or 0,
            config=plugin.config,
            description=plugin.description,
        )
        db.add(db_config)
    else:
        if request.enabled is not None:
            db_config.enabled = request.enabled
        if request.priority is not None:
            db_config.priority = request.priority
        if request.config is not None:
            db_config.config = {**(db_config.config or {}), **request.config}

    await db.flush()

    logger.info(f"插件配置更新: {plugin_name}")

    plugins = pipeline_engine.list_plugins()
    plugin_info = next((p for p in plugins if p["name"] == plugin_name), None)

    return PluginConfigResponse(
        plugin_name=plugin.name,
        display_name=plugin.display_name,
        enabled=plugin.enabled,
        priority=plugin_info["priority"] if plugin_info else 0,
        description=plugin.description,
        config=plugin.config,
    )
