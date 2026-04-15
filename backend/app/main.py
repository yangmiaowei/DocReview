"""
DocReview - 通用文档校对智能体
FastAPI 应用入口
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db, close_db
from app.core.logging import setup_logging, get_logger
from app.api.router import api_router
from app.services.plugin_registry import register_all_plugins, load_plugin_configs_from_db
from app.schemas.schemas import HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    setup_logging()
    logger = get_logger(__name__)
    logger.info(f"DocReview v{settings.APP_VERSION} 启动中...")

    await init_db()
    logger.info("数据库初始化完成")

    register_all_plugins()
    logger.info("校对插件注册完成")

    from app.core.database import async_session_factory
    async with async_session_factory() as session:
        await load_plugin_configs_from_db(session)
    logger.info("插件配置加载完成")

    from app.services.pipeline import pipeline_engine
    await pipeline_engine.initialize()
    logger.info("校对管道初始化完成")

    logger.info(f"DocReview v{settings.APP_VERSION} 启动完成")
    yield

    # 关闭
    logger.info("DocReview 关闭中...")
    from app.services.pipeline import pipeline_engine
    await pipeline_engine.cleanup()
    await close_db()
    logger.info("DocReview 已关闭")


app = FastAPI(
    title="DocReview - 通用文档校对智能体",
    description=(
        "结合传统 NLP 校对能力和大模型内容理解能力的通用文档校对系统。\n\n"
        "## 校对能力\n"
        "- **传统校对**：字词纠错、语法检查、语序调整、标点规范、敏感词过滤\n"
        "- **AI 校对**：知识错误识别、固定搭配纠正、政治差错检测、意识形态风险提示\n\n"
        "## 支持格式\n"
        "- .docx / .pdf / .txt / .md"
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(api_router)


@app.get("/health", response_model=HealthResponse, tags=["系统"])
async def health_check():
    """健康检查"""
    db_status = "ok"
    redis_status = "ok"
    celery_status = "ok"

    # 检查数据库
    try:
        from app.core.database import engine
        async with engine.connect() as conn:
            await conn.execute(
                __import__("sqlalchemy").text("SELECT 1")
            )
    except Exception:
        db_status = "error"

    # 检查 Redis
    try:
        import redis
        r = redis.from_url(settings.REDIS_URL)
        r.ping()
        r.close()
    except Exception:
        redis_status = "error"

    # 检查 Celery
    try:
        from app.tasks.celery_app import celery_app
        inspect = celery_app.control.inspect()
        if not inspect.ping():
            celery_status = "unavailable"
    except Exception:
        celery_status = "unavailable"

    return HealthResponse(
        status="ok" if all(s == "ok" for s in [db_status, redis_status]) else "degraded",
        version=settings.APP_VERSION,
        database=db_status,
        redis=redis_status,
        celery=celery_status,
    )


@app.get("/", tags=["系统"])
async def root():
    """API 根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }
