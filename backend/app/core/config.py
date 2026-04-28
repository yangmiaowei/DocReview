"""
DocReview - 通用文档校对智能体
应用配置模块
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用全局配置"""

    # 应用基础配置
    APP_NAME: str = "DocReview"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = Field(default=False, description="调试模式")
    ENV: str = Field(default="production", description="运行环境")

    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4

    # 数据库配置
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://docreview:docreview@localhost:5432/docreview",
        description="PostgreSQL 连接字符串",
    )
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10

    # Redis 配置
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis 连接字符串",
    )
    REDIS_CACHE_DB: int = 1
    REDIS_CELERY_DB: int = 2

    # Celery 配置
    CELERY_BROKER_URL: str = Field(
        default="redis://localhost:6379/2",
        description="Celery Broker 连接字符串",
    )
    CELERY_RESULT_BACKEND: str = Field(
        default="redis://localhost:6379/3",
        description="Celery Result Backend 连接字符串",
    )

    # 大模型配置
    LLM_PROVIDER: str = Field(
        default="zhipu", description="大模型提供商: openai / claude / zhipu"
    )
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_API_BASE: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    CLAUDE_API_KEY: Optional[str] = None
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    ZHIPU_API_KEY: Optional[str] = None
    ZHIPU_MODEL: str = "glm-4-plus"

    # 文档处理配置
    MAX_DOCUMENT_SIZE_MB: int = 50
    MAX_DOCUMENT_CHARS: int = 50000
    CHUNK_SIZE: int = 2000
    CHUNK_OVERLAP: int = 200
    UPLOAD_DIR: str = "./uploads"

    # 校对管道配置
    PIPELINE_TIMEOUT: int = 1200  # 单文档校对超时时间(秒)（目前未在管道引擎中强制使用）
    PIPELINE_MAX_CONCURRENT: int = 10  # 最大并发校对任务数
    PIPELINE_PLUGIN_TIMEOUT: int = 300  # 单插件超时时间(秒)
    PIPELINE_PLUGIN_MAX_CONCURRENT: int = 4  # 单文档内插件并发数上限

    # CORS 配置
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json / text
    LOG_FILE: Optional[str] = None

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
