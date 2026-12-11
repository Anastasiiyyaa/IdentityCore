"""Account Controller - API Routes for user account management."""
from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Annotated, Optional
from shared.app.schemas import (
    UserCreate,
    UserUpdate,
    UserResponse,
    PasswordResetRequest,
    PasswordResetConfirm,
    AdminPasswordResetRequest,
    VerificationCodeRequest,
    VerificationCodeConfirm,
    MessageResponse,
)
from shared.app.exceptions import (
    NotFoundError,
    ConflictError,
    AuthorizationError,
    ValidationError,
)
from app.services.account_service import get_account_service
from shared.app.security import decode_token
from shared.app.models import UserRole


router = APIRouter(prefix="/account", tags=["Account Management"])

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user_id(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)] = None,
    authorization: Annotated[Optional[str], Header()] = None,
) -> int:
    """Extract user ID from JWT token."""
    token = None
    if credentials and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    elif authorization and authorization.startswith("Bearer "):
        token = authorization[7:]

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token_data = decode_token(token)
        return token_data.user_id
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user_role(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)] = None,
    authorization: Annotated[Optional[str], Header()] = None,
) -> UserRole:
    """Extract user role from JWT token."""
    token = None
    if credentials and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    elif authorization and authorization.startswith("Bearer "):
        token = authorization[7:]

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token_data = decode_token(token)
        return token_data.role
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_role(required_roles: list[UserRole]):
    """Dependency factory for role-based access control."""
    async def role_checker(role: Annotated[UserRole, Depends(get_current_user_role)]) -> UserRole:
        if role not in required_roles:
            raise AuthorizationError(f"Required role: {[r.value for r in required_roles]}")
        return role
    return role_checker


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="Register a new user with email and password. Sends verification email.",
    responses={
        201: {"description": "User created successfully"},
        409: {"description": "Email already registered"},
        422: {"description": "Validation error"},
    },
)
async def register(
    user_data: UserCreate,
    account_service=Depends(get_account_service),
) -> UserResponse:
    """Register a new user."""
    try:
        return await account_service.register(user_data)
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get(
    "/profile",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Get profile of the currently authenticated user.",
    responses={
        200: {"description": "User profile"},
        401: {"description": "Unauthorized"},
        404: {"description": "User not found"},
    },
)
async def get_profile(
    user_id: Annotated[int, Depends(get_current_user_id)],
    account_service=Depends(get_account_service),
) -> UserResponse:
    """Get current user profile."""
    try:
        return await account_service.get_profile(user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.put(
    "/profile",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Update profile of the currently authenticated user.",
    responses={
        200: {"description": "Profile updated"},
        401: {"description": "Unauthorized"},
        404: {"description": "User not found"},
        409: {"description": "Email already registered"},
        422: {"description": "Validation error"},
    },
)
async def update_profile(
    user_data: UserUpdate,
    user_id: Annotated[int, Depends(get_current_user_id)],
    account_service=Depends(get_account_service),
) -> UserResponse:
    """Update current user profile."""
    try:
        return await account_service.update_profile(user_id, user_data)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except ConflictError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post(
    "/request-password-reset",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Request password reset",
    description="Send password reset link to user's email.",
    responses={
        200: {"description": "Reset email sent (if email exists)"},
        422: {"description": "Validation error"},
    },
)
async def request_password_reset(
    request: PasswordResetRequest,
    account_service=Depends(get_account_service),
) -> MessageResponse:
    """Request password reset."""
    await account_service.request_password_reset(request.email)
    return MessageResponse(message="If the email exists, a reset link has been sent")


@router.post(
    "/confirm-password-reset",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Confirm password reset",
    description="Reset password using token from email.",
    responses={
        200: {"description": "Password reset successful"},
        404: {"description": "Invalid or expired token"},
        422: {"description": "Validation error"},
    },
)
async def confirm_password_reset(
    request: PasswordResetConfirm,
    account_service=Depends(get_account_service),
) -> UserResponse:
    """Confirm password reset with token."""
    try:
        return await account_service.confirm_password_reset(request.token, request.new_password)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post(
    "/admin/reset-password",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Admin reset user password",
    description="Support staff can reset any user's password.",
    responses={
        200: {"description": "Password reset successful"},
        401: {"description": "Unauthorized"},
        403: {"description": "Insufficient permissions (support role required)"},
        404: {"description": "User not found"},
        422: {"description": "Validation error"},
    },
)
async def admin_reset_password(
    request: AdminPasswordResetRequest,
    role: Annotated[UserRole, Depends(require_role([UserRole.SUPPORT]))],
    account_service=Depends(get_account_service),
) -> UserResponse:
    """Admin password reset - support role only."""
    try:
        return await account_service.admin_reset_password(request.email, request.new_password)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post(
    "/request-verification",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Request verification code",
    description="Send new verification code to user's email.",
    responses={
        200: {"description": "Verification code sent"},
        422: {"description": "Validation error"},
    },
)
async def request_verification(
    request: VerificationCodeRequest,
    account_service=Depends(get_account_service),
) -> MessageResponse:
    """Request verification code."""
    await account_service.request_verification_code(request.email)
    return MessageResponse(message="If the email exists and is not verified, a code has been sent")


@router.post(
    "/confirm-verification",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Confirm verification code",
    description="Verify email with code.",
    responses={
        200: {"description": "Email verified successfully"},
        404: {"description": "Invalid or expired code"},
        422: {"description": "Validation error"},
    },
)
async def confirm_verification(
    request: VerificationCodeConfirm,
    account_service=Depends(get_account_service),
) -> UserResponse:
    """Confirm verification code."""
    try:
        return await account_service.confirm_verification_code(request.email, request.code)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)