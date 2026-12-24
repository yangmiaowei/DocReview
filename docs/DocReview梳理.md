/Users/yangmw/WorkSpace/DocReview/backend/app/tasks/proofread_tasks.py



1. Celery 异步任务模型（分布式任务）

```
@celery_app.task(*bind*=True, *name*="proofread.execute")
```



2. asyncio + Celery 混用（重点难点）

```
def _run_async(coro):
    """在 Celery worker 中运行异步函数"""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()
```

