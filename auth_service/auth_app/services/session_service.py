"""Session Token Service - Works with Redis for session management."""

import json
from collections.abc import Awaitable
from typing import Any, cast

from fastapi import Depends
from redis.asyncio import Redis
from redis.exceptions import RedisError

from auth_app.config import SESSION_PREFIX, SESSION_TTL_SECONDS
from shared.app.exceptions import ServiceUnavailableError
from shared.app.redis_client import get_redis_client
from shared.app.security import create_session_token


class SessionService:
    """Service for managing user sessions in Redis.

    Uses Redis commands: SETEX (set with expiry), GET, DEL.
    """

    def __init__(self, redis_client: Redis):
        self._redis = redis_client
        self.prefix = SESSION_PREFIX
        self.ttl = SESSION_TTL_SECONDS

    def _session_key(self, token: str) -> str:
        """Generate Redis key for session token."""
        return f"{self.prefix}{token}"

    def _user_sessions_key(self, user_id: int) -> str:
        """Generate Redis key for user's session set."""
        return f"{self.prefix}user:{user_id}"

    async def create_session(self, user_id: int, email: str, role: str) -> str:
        """Create a new session for user and return the opaque session token."""
        token = create_session_token()
        key = self._session_key(token)
        user_sessions_key = self._user_sessions_key(user_id)

        session_data = json.dumps(
            {
                "user_id": user_id,
                "email": email,
                "role": role,
            }
        )

        try:
            pipe = self._redis.pipeline()
            pipe.setex(key, self.ttl, session_data)
            pipe.sadd(user_sessions_key, token)
            pipe.expire(user_sessions_key, self.ttl)
            await pipe.execute()
        except RedisError as exc:
            raise ServiceUnavailableError(f"Session store unavailable: {exc}") from exc

        return token

    async def validate_token(self, token: str) -> dict | None:
        """Validate session token and return session data."""
        key = self._session_key(token)
        try:
            session_data = await self._redis.get(key)
        except RedisError as exc:
            raise ServiceUnavailableError(f"Session store unavailable: {exc}") from exc

        if session_data is None:
            return None

        return json.loads(session_data)

    async def delete_session(self, token: str) -> bool:
        """Delete a session (logout). Returns True if it existed."""
        key = self._session_key(token)
        try:
            session_data = await self._redis.get(key)
            if session_data is None:
                return False

            data = json.loads(session_data)
            user_id = data["user_id"]

            await self._redis.delete(key)
            await cast(Awaitable[int], self._redis.srem(self._user_sessions_key(user_id), token))
        except RedisError as exc:
            raise ServiceUnavailableError(f"Session store unavailable: {exc}") from exc

        return True

    async def delete_all_user_sessions(self, user_id: int) -> int:
        """Delete all sessions for a user (force logout everywhere)."""
        user_sessions_key = self._user_sessions_key(user_id)
        try:
            tokens = await cast(Awaitable[set[Any]], self._redis.smembers(user_sessions_key))
            if not tokens:
                return 0

            keys = [self._session_key(token) for token in tokens]
            await self._redis.delete(*keys)
            await self._redis.delete(user_sessions_key)
        except RedisError as exc:
            raise ServiceUnavailableError(f"Session store unavailable: {exc}") from exc

        return len(tokens)

    async def refresh_session(self, token: str) -> str | None:
        """Refresh session TTL (extend expiry). Returns the token if valid."""
        key = self._session_key(token)
        try:
            session_data = await self._redis.get(key)
            if session_data is None:
                return None

            await self._redis.expire(key, self.ttl)

            data = json.loads(session_data)
            user_sessions_key = self._user_sessions_key(data["user_id"])
            await self._redis.expire(user_sessions_key, self.ttl)
        except RedisError as exc:
            raise ServiceUnavailableError(f"Session store unavailable: {exc}") from exc

        return token


def get_session_service(
    redis_client: Redis = Depends(get_redis_client),
) -> SessionService:
    """FastAPI dependency for the session service."""
    return SessionService(redis_client)
