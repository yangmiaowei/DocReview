"""
SSE 实时进度推送 API
"""
import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, HTTPException
from starlette.requests import Request
from starlette.responses import StreamingResponse

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/sse", tags=["实时推送"])


@router.get(
    "/tasks/{task_id}/progress",
    summary="SSE 校对进度推送",
    description="通过 Server-Sent Events 实时推送校对任务进度",
)
async def task_progress_sse(task_id: UUID, request: Request):
    """SSE 推送校对任务进度"""

    async def event_stream():
        """SSE 事件流生成器"""
        import redis.asyncio as aioredis

        try:
            r = aioredis.from_url(settings.REDIS_URL)
            pubsub = r.pubsub()
            channel = f"proofread:progress:{task_id}"
            await pubsub.subscribe(channel)

            logger.info(f"SSE 连接建立: task_id={task_id}")

            # 发送初始连接确认
            yield f"data: {json.dumps({'type': 'connected', 'task_id': str(task_id)})}\n\n"

            while True:
                # 检查客户端是否断开
                if await request.is_disconnected():
                    break

                message = await pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=1.0
                )

                if message and message["type"] == "message":
                    data = json.loads(message["data"])
                    yield f"data: {json.dumps(data)}\n\n"

                    # 如果进度达到 100%，结束流
                    if data.get("progress", 0) >= 100:
                        yield f"data: {json.dumps({'type': 'completed', 'task_id': str(task_id)})}\n\n"
                        break
                else:
                    # 心跳
                    yield f": heartbeat\n\n"
                    await asyncio.sleep(1)

        except Exception as e:
            logger.error(f"SSE 流错误: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
        finally:
            try:
                await pubsub.unsubscribe(channel)
                await r.aclose()
            except Exception:
                pass
            logger.info(f"SSE 连接关闭: task_id={task_id}")

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
