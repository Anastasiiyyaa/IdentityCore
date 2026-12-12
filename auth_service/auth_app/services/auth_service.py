"""Auth Service - Business logic for authentication."""

from fastapi import Depends

from auth_app.clients.account_client import AccountClient, get_account_client
from auth_app.config import SESSION_TTL_SECONDS
from auth_app.services.session_service import SessionService, get_session_service
from shared.app.exceptions import AuthenticationError
from shared.app.schemas import LoginRequest, Token, UserResponse


class AuthService:
    """Authentication service handling login, logout, token management.

    Credentials are verified by calling account_service (the owner of the users
    database). Sessions are stored in Redis and returned to the client as opaque
    session tokens.
    """

    def __init__(self, session_service: SessionService, account_client: AccountClient):
        self.session_service = session_service
        self.account_client = account_client

    async def authenticate(self, credentials: LoginRequest) -> Token:
        """Authenticate user via account_service and create a session."""
        user = await self.account_client.authenticate(credentials.email, credentials.password)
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


def get_auth_service(
    session_service: SessionService = Depends(get_session_service),
    account_client: AccountClient = Depends(get_account_client),
) -> AuthService:
    """FastAPI dependency for the auth service."""
    return AuthService(session_service, account_client)
