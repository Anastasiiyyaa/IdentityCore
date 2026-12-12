"""Authentication/authorization dependencies for account_service.

Session tokens are validated by calling auth_service (the owner of the session
store). account_service never reads the session keyspace directly.
"""

from typing import Annotated

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from account_app.clients.auth_client import AuthClient, get_auth_client
from shared.app.exceptions import AuthorizationError, TokenError
from shared.app.models import UserRole
from shared.app.schemas import SessionData

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_session(
    auth_client: Annotated[AuthClient, Depends(get_auth_client)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)] = None,
    x_session_token: Annotated[str | None, Header(alias="X-Session-Token")] = None,
) -> SessionData:
    """Validate the bearer/X-Session-Token against auth_service introspection."""
    token: str | None = None
    if credentials and credentials.scheme.lower() == "bearer" and credentials.credentials:
        token = credentials.credentials
    elif x_session_token:
        token = x_session_token

    if not token:
        raise TokenError("Session token required")

    session_data = await auth_client.introspect(token)
    if not session_data:
        raise TokenError("Invalid or expired session")

    return SessionData.model_validate(session_data)


async def get_current_user_id(
    session: Annotated[SessionData, Depends(get_current_session)],
) -> int:
    """Return the current user's id."""
    return session.user_id


async def get_current_user_role(
    session: Annotated[SessionData, Depends(get_current_session)],
) -> UserRole:
    """Return the current user's role."""
    return session.role


def require_role(required_roles: list[UserRole]):
    """Dependency factory for role-based access control."""

    async def role_checker(
        role: Annotated[UserRole, Depends(get_current_user_role)],
    ) -> UserRole:
        if role not in required_roles:
            raise AuthorizationError(f"Required role: {[r.value for r in required_roles]}")
        return role

    return role_checker
