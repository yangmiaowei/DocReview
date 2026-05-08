"""
API 路由注册
"""
from fastapi import APIRouter

from app.api.endpoints import documents, tasks, plugins, sse, rules

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(documents.router)
api_router.include_router(tasks.router)
api_router.include_router(plugins.router)
api_router.include_router(sse.router)
api_router.include_router(rules.router)
