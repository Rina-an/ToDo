import json
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)
_redis = None


async def publish_event(channel: str, payload: dict) -> None:
    """Publish lightweight task events to Redis when Redis is configured and reachable."""
    global _redis
    if not settings.redis_url:
        return
    try:
        if _redis is None:
            from redis.asyncio import Redis
            _redis = Redis.from_url(settings.redis_url, decode_responses=True)
        await _redis.publish(channel, json.dumps(payload, default=str))
    except Exception as exc:  # Redis is optional; core task operations must remain available.
        logger.warning("Redis event publish skipped: %s", exc)


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None
