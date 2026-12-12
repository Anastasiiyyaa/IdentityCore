"""Auth Service - Business logic for authentication."""
from shared.app.schemas import LoginRequest, Token, UserResponse
from shared.app.exceptions import AuthenticationError
from app.services.session_service import get_session_service
from app.clients.account_client import get_account_client
from app.config import SESSION_TTL_SECONDS


class AuthService:
    """Authentication service handling login, logout, token management.

    Credentials are verified by calling account_service (the owner of the users
    database). Sessions are stored in Redis and returned to the client as opaque
    session tokens.
    """

    def __init__(self):
        self.session_service = get_session_service()
        self.account_client = get_account_client()

    async def authenticate(self, credentials: LoginRequest) -> Token:
        """Authenticate user via account_service and create a session."""
        user = await self.account_client.authenticate(
            credentials.email, credentials.password
        )
        if not user:
            raise AuthenticationError("Invalid email or password")

        if not user["is_active"]:
            raise AuthenticationError("Account is deactivated")

        session_token = await self.session_service.create_session(
            user_id=user["id"],
            email=user["email"],
            role=user["role"],
        )

        return Token(
            access_token=session_token,
            token_type="bearer",
            expires_in=SESSION_TTL_SECONDS,
        )

    async def logout(self, session_token: str) -> bool:
        """Logout user by deleting session."""
        return await self.session_service.delete_session(session_token)

    async def logout_all(self, user_id: int) -> int:
        """Logout user from all devices."""
        return await self.session_service.delete_all_user_sessions(user_id)

    async def validate_session(self, session_token: str) -> UserResponse | None:
        """Validate session token and return the current user profile."""
        session_data = await self.session_service.validate_token(session_token)
        if not session_data:
            return None

        user = await self.account_client.get_user(session_data["user_id"])
        if not user or not user["is_active"]:
            return None

        return UserResponse.model_validate(user)

    async def refresh_session(self, session_token: str) -> str | None:
        """Refresh session expiry."""
        return await self.session_service.refresh_session(session_token)


# Singleton instance
_auth_service: AuthService | None = None


def get_auth_service() -> AuthService:
    """Get auth service instance."""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service
