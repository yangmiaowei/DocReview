"""
Celery 应用配置
"""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "docreview",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.proofread_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=1200,  # 20 分钟软超时
    task_time_limit=1800,  # 30 分钟硬超时
    result_expires=86400,  # 结果保留 24 小时
)

celery_app.autodiscover_tasks(["app.tasks"])
