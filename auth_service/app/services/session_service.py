"""Session Token Service - Works with Redis for session management."""
from typing import Optional
from shared.app.redis_client import get_redis_client
from shared.app.config import get_settings
from auth_service.app.config import SESSION_PREFIX, SESSION_TTL_SECONDS
from shared.app.security import create_session_token


settings = get_settings()


class SessionService:
    """Service for managing user sessions in Redis.
    
    Uses Redis commands: SETEX (set with expiry), GET, DEL.
    """

    def __init__(self):
        self._redis = get_redis_client()
        self.prefix = SESSION_PREFIX
        self.ttl = SESSION_TTL_SECONDS

    def _session_key(self, token: str) -> str:
        """Generate Redis key for session token."""
        return f"{self.prefix}{token}"

    def _user_sessions_key(self, user_id: int) -> str:
        """Generate Redis key for user's session set."""
        return f"{self.prefix}user:{user_id}"

    async def create_session(self, user_id: int, email: str, role: str) -> str:
        """Create a new session for user.
        
        Args:
            user_id: User's ID
            email: User's email
            role: User's role
            
        Returns:
            Session token string
        """
        token = create_session_token()
        key = self._session_key(token)
        
        # Store session data as JSON string
        import json
        session_data = json.dumps({
            "user_id": user_id,
            "email": email,
            "role": role,
        })
        
        # SETEX - set with expiration (atomic operation)
        await self._redis.setex(key, self.ttl, session_data)
        
        # Track user's sessions for potential revocation
        user_sessions_key = self._user_sessions_key(user_id)
        await self._redis.sadd(user_sessions_key, token)
        await self._redis.expire(user_sessions_key, self.ttl)
        
        return token

    async def validate_token(self, token: str) -> Optional[dict]:
        """Validate session token and return session data.
        
        Args:
            token: Session token
            
        Returns:
            Session data dict or None if invalid/expired
        """
        key = self._session_key(token)
        session_data = await self._redis.get(key)
        
        if session_data is None:
            return None
        
        import json
        return json.loads(session_data)

    async def delete_session(self, token: str) -> bool:
        """Delete a session (logout).
        
        Args:
            token: Session token
            
        Returns:
            True if session was deleted, False if not found
        """
        key = self._session_key(token)
        # Get session data first to know user_id
        session_data = await self._redis.get(key)
        
        if session_data is None:
            return False
        
        import json
        data = json.loads(session_data)
        user_id = data["user_id"]
        
        # Delete session
        await self._redis.delete(key)
        
        # Remove from user's session set
        user_sessions_key = self._user_sessions_key(user_id)
        await self._redis.srem(user_sessions_key, token)
        
        return True

    async def delete_all_user_sessions(self, user_id: int) -> int:
        """Delete all sessions for a user (force logout everywhere).
        
        Args:
            user_id: User's ID
            
        Returns:
            Number of sessions deleted
        """
        user_sessions_key = self._user_sessions_key(user_id)
        tokens = await self._redis.smembers(user_sessions_key)
        
        if not tokens:
            return 0
        
        # Delete all session keys
        keys = [self._session_key(token) for token in tokens]
        if keys:
            await self._redis.delete(*keys)
        
        # Delete user sessions set
        await self._redis.delete(user_sessions_key)
        
        return len(tokens)

    async def refresh_session(self, token: str) -> Optional[str]:
        """Refresh session TTL (extend expiry).
        
        Args:
            token: Current session token
            
        Returns:
            New token if refreshed, None if session not found
        """
        key = self._session_key(token)
        session_data = await self._redis.get(key)
        
        if session_data is None:
            return None
        
        # Extend TTL
        await self._redis.expire(key, self.ttl)
        
        # Also extend user sessions set TTL
        import json
        data = json.loads(session_data)
        user_sessions_key = self._user_sessions_key(data["user_id"])
        await self._redis.expire(user_sessions_key, self.ttl)
        
        return token


# Singleton instance
_session_service: SessionService | None = None


def get_session_service() -> SessionService:
    """Get session service instance."""
    global _session_service
    if _session_service is None:
        _session_service = SessionService()
    return _session_service