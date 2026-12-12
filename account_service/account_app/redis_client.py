"""Redis client owned by account_service.

Uses a dedicated logical database (ACCOUNT_REDIS_URL) so that account_service
never touches the session keyspace owned by auth_service.
"""

import redis.asyncio as redis
from redis.asyncio import Redis

from shared.app.config import get_settings

settings = get_settings()

_account_redis: Redis | None = None


def get_account_redis_client() -> Redis:
    """Get or create the account_service Redis client."""
    global _account_redis
    if _account_redis is None:
        _account_redis = redis.from_url(
            settings.account_redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _account_redis


async def close_account_redis() -> None:
    """Close account_service Redis connection."""
    global _account_redis
    if _account_redis is not None:
        await _account_redis.aclose()
        _account_redis = None
