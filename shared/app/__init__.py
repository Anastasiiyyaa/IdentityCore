"""Shared application module."""
from shared.app.config import Settings, get_settings
from shared.app.database import Base, engine, async_session_maker, get_db, init_db, close_db
from shared.app.redis_client import get_redis_client, close_redis, get_redis
from shared.app.models import User, UserRole
from shared.app.schemas import (
    UserBase,
    UserCreate,
    UserUpdate,
    UserResponse,
    Token,
    TokenData,
    LoginRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    AdminPasswordResetRequest,
    VerificationCodeRequest,
    VerificationCodeConfirm,
    MessageResponse,
)
from shared.app.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_token,
    create_session_token,
)
from shared.app.exceptions import (
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ConflictError,
    ValidationError,
    TokenError,
)
from shared.app.email_adapter import EmailAdapter, YandexSMTPEmailAdapter, get_email_adapter

__all__ = [
    # Config
    "Settings",
    "get_settings",
    # Database
    "Base",
    "engine",
    "async_session_maker",
    "get_db",
    "init_db",
    "close_db",
    # Redis
    "get_redis_client",
    "close_redis",
    "get_redis",
    # Models
    "User",
    "UserRole",
    # Schemas
    "UserBase",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "Token",
    "TokenData",
    "LoginRequest",
    "PasswordResetRequest",
    "PasswordResetConfirm",
    "AdminPasswordResetRequest",
    "VerificationCodeRequest",
    "VerificationCodeConfirm",
    "MessageResponse",
    # Security
    "hash_password",
    "verify_password",
    "create_access_token",
    "decode_token",
    "create_session_token",
    # Exceptions
    "AuthenticationError",
    "AuthorizationError",
    "NotFoundError",
    "ConflictError",
    "ValidationError",
    "TokenError",
    # Email
    "EmailAdapter",
    "YandexSMTPEmailAdapter",
    "get_email_adapter",
]