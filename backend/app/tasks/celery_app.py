"""
Celery 应用配置
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "docreview",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.proofread_tasks", "app.tasks.heartbeat_monitor"],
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
    task_soft_time_limit=1200,
    task_time_limit=1800,
    result_expires=86400,
    beat_schedule={
        "check-timeout-tasks": {
            "task": "app.tasks.heartbeat_monitor.check_timeout_tasks_periodic",
            "schedule": 60.0,
        },
    },
)

celery_app.autodiscover_tasks(["app.tasks"])
