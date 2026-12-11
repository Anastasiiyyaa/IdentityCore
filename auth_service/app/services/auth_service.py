"""Auth Service - Business logic for authentication."""
from shared.app.schemas import LoginRequest, Token, UserResponse
from shared.app.models import User
from shared.app.security import verify_password, create_access_token
from shared.app.exceptions import AuthenticationError, ValidationError
from auth_service.app.services.session_service import get_session_service
from shared.app.database import get_db_context
from sqlalchemy import select


class AuthService:
    """Authentication service handling login, logout, token management."""

    def __init__(self):
        self.session_service = get_session_service()

    async def authenticate(self, credentials: LoginRequest) -> Token:
        """Authenticate user and create session + access token.
        
        Args:
            credentials: Login credentials (email, password)
            
        Returns:
            Token with access_token and session info
            
        Raises:
            AuthenticationError: If credentials are invalid
        """
        async with get_db_context() as db:
            # Find user by email
            result = await db.execute(
                select(User).where(User.email == credentials.email)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                raise AuthenticationError("Invalid email or password")
            
            if not user.is_active:
                raise AuthenticationError("Account is deactivated")
            
            # Verify password
            if not verify_password(credentials.password, user.hashed_password):
                raise AuthenticationError("Invalid email or password")
            
            # Create session in Redis
            session_token = await self.session_service.create_session(
                user_id=user.id,
                email=user.email,
                role=user.role.value,
            )
            
            # Create JWT access token
            access_token = create_access_token(
                user_id=user.id,
                email=user.email,
                role=user.role,
            )
            
            return Token(
                access_token=access_token,
                token_type="bearer",
                expires_in=1800,  # 30 minutes
            )

    async def logout(self, session_token: str) -> bool:
        """Logout user by deleting session.
        
        Args:
            session_token: Session token to invalidate
            
        Returns:
            True if session was deleted
        """
        return await self.session_service.delete_session(session_token)

    async def logout_all(self, user_id: int) -> int:
        """Logout user from all devices.
        
        Args:
            user_id: User's ID
            
        Returns:
            Number of sessions deleted
        """
        return await self.session_service.delete_all_user_sessions(user_id)

    async def validate_session(self, session_token: str) -> UserResponse | None:
        """Validate session token and return user info.
        
        Args:
            session_token: Session token
            
        Returns:
            UserResponse if valid, None otherwise
        """
        session_data = await self.session_service.validate_token(session_token)
        
        if not session_data:
            return None
        
        # Get fresh user data from DB
        async with get_db_context() as db:
            result = await db.execute(
                select(User).where(User.id == session_data["user_id"])
            )
            user = result.scalar_one_or_none()
            
            if not user or not user.is_active:
                return None
            
            return UserResponse.model_validate(user)

    async def refresh_session(self, session_token: str) -> str | None:
        """Refresh session expiry.
        
        Args:
            session_token: Current session token
            
        Returns:
            Refreshed token or None if invalid
        """
        return await self.session_service.refresh_session(session_token)


# Singleton instance
_auth_service: AuthService | None = None


def get_auth_service() -> AuthService:
    """Get auth service instance."""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service