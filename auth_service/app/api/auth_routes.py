"""Auth Controller - API Routes for authentication."""
from fastapi import APIRouter, Depends, HTTPException, status, Header, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Annotated, Optional
from shared.app.schemas import (
    LoginRequest,
    Token,
    UserResponse,
    MessageResponse,
)
from shared.app.exceptions import AuthenticationError, TokenError
from app.services.auth_service import get_auth_service
from app.services.session_service import get_session_service


router = APIRouter(prefix="/auth", tags=["Authentication"])

bearer_scheme = HTTPBearer(auto_error=False)


async def get_session_token(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)] = None,
    authorization: Annotated[Optional[str], Header()] = None,
    x_session_token: Annotated[Optional[str], Header(alias="X-Session-Token")] = None,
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
    description="Authenticate user with email and password. Returns JWT access token and creates session.",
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
        raise HTTPException(status_code=e.status_code, detail=e.detail)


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
    session_service = get_session_service()
    session_data = await session_service.validate_token(session_token)
    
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
    description="Extend session expiry by 30 minutes.",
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