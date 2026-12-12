"""Auth Controller - API Routes for authentication.

The controller orchestrates account_service (credential verification, profile
lookups) and the Session Token Service (Redis). Clients receive an opaque
session token and use it as a Bearer token.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth_app.services.auth_service import get_auth_service
from shared.app.exceptions import AuthenticationError, TokenError
from shared.app.internal_auth import require_internal_token
from shared.app.schemas import (
    LoginRequest,
    MessageResponse,
    SessionData,
    Token,
    UserResponse,
)

router = APIRouter(tags=["Authentication"])

internal_router = APIRouter(
    prefix="/internal",
    tags=["Internal"],
    dependencies=[Depends(require_internal_token)],
)

bearer_scheme = HTTPBearer(auto_error=False)


async def get_session_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)] = None,
    authorization: Annotated[str | None, Header()] = None,
    x_session_token: Annotated[str | None, Header(alias="X-Session-Token")] = None,
) -> str:
    """Extract session token from Authorization header or X-Session-Token header."""
    if credentials and credentials.scheme.lower() == "bearer" and credentials.credentials:
        return credentials.credentials
    if authorization and authorization.startswith("Bearer "):
        return authorization[7:]
    if x_session_token:
        return x_session_token
    raise TokenError("Session token required")


@router.post(
    "/login",
    response_model=Token,
    status_code=status.HTTP_200_OK,
    summary="User login",
    description=(
        "Authenticate user with email and password. "
        "Returns an opaque session token stored in Redis."
    ),
    responses={
        200: {"description": "Successful login"},
        401: {"description": "Invalid credentials"},
        422: {"description": "Validation error"},
    },
)
async def login(
    credentials: LoginRequest,
    auth_service=Depends(get_auth_service),
) -> Token:
    """Login endpoint - authenticate user and create session."""
    try:
        return await auth_service.authenticate(credentials)
    except AuthenticationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail) from e


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="User logout",
    description="Invalidate current session token.",
    responses={
        200: {"description": "Successfully logged out"},
        401: {"description": "Invalid or expired session"},
    },
)
async def logout(
    session_token: Annotated[str, Depends(get_session_token)],
    auth_service=Depends(get_auth_service),
) -> MessageResponse:
    """Logout endpoint - invalidate session."""
    deleted = await auth_service.logout(session_token)
    if not deleted:
        raise TokenError("Session not found or already expired")
    return MessageResponse(message="Successfully logged out")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Logout from all devices",
    description="Invalidate all sessions for current user.",
    responses={
        200: {"description": "Successfully logged out from all devices"},
        401: {"description": "Invalid or expired session"},
    },
)
async def logout_all(
    session_token: Annotated[str, Depends(get_session_token)],
    auth_service=Depends(get_auth_service),
) -> MessageResponse:
    """Logout from all devices endpoint."""
    session_data = await auth_service.session_service.validate_token(session_token)
    if not session_data:
        raise TokenError("Session not found or expired")

    count = await auth_service.logout_all(session_data["user_id"])
    return MessageResponse(message=f"Logged out from {count} device(s)")


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Get profile information for the currently authenticated user.",
    responses={
        200: {"description": "Current user profile"},
        401: {"description": "Invalid or expired session"},
    },
)
async def get_current_user(
    session_token: Annotated[str, Depends(get_session_token)],
    auth_service=Depends(get_auth_service),
) -> UserResponse:
    """Get current user profile from session."""
    user = await auth_service.validate_session(session_token)
    if not user:
        raise TokenError("Session not found or expired")
    return user


@router.post(
    "/refresh",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh session",
    description="Extend session expiry.",
    responses={
        200: {"description": "Session refreshed"},
        401: {"description": "Invalid or expired session"},
    },
)
async def refresh_session(
    session_token: Annotated[str, Depends(get_session_token)],
    auth_service=Depends(get_auth_service),
) -> MessageResponse:
    """Refresh session expiry."""
    new_token = await auth_service.refresh_session(session_token)
    if not new_token:
        raise TokenError("Session not found or expired")
    return MessageResponse(message="Session refreshed")


@internal_router.post(
    "/introspect",
    response_model=SessionData,
    status_code=status.HTTP_200_OK,
    summary="Introspect session token",
    description="Internal: validate a session token for other microservices.",
)
async def introspect_session(
    session_token: Annotated[str, Depends(get_session_token)],
    auth_service=Depends(get_auth_service),
) -> SessionData:
    """Validate an opaque session token (service-to-service)."""
    session_data = await auth_service.session_service.validate_token(session_token)
    if not session_data:
        raise TokenError("Session not found or expired")
    return SessionData.model_validate(session_data)


@internal_router.post(
    "/sessions/revoke/{user_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke all sessions of a user",
    description="Internal: invalidate every active session for a user.",
)
async def revoke_user_sessions(
    user_id: int,
    auth_service=Depends(get_auth_service),
) -> MessageResponse:
    """Revoke all sessions for a user (service-to-service)."""
    count = await auth_service.logout_all(user_id)
    return MessageResponse(message=f"Revoked {count} session(s)")
