"""Redis client configuration."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import redis.asyncio as redis
from redis.asyncio import Redis

from shared.app.config import get_settings

settings = get_settings()

# Global Redis client
_redis_client: Redis | None = None


def get_redis_client() -> Redis:
    """Get or create Redis client."""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


@asynccontextmanager
async def get_redis() -> AsyncIterator[Redis]:
    """Context manager for Redis connection."""
    client = get_redis_client()
    try:
        yield client
    finally:
        pass  # Connection pool handles cleanup
