"""Shared Pydantic schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from shared.app.models import UserRole


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    full_name: Optional[str] = Field(default=None, max_length=255)


class UserCreate(UserBase):
    """Schema for user registration."""
    password: str = Field(min_length=8, max_length=100)
    role: UserRole = Field(default=UserRole.VISITOR)


class UserUpdate(BaseModel):
    """Schema for user profile update."""
    full_name: Optional[str] = Field(default=None, max_length=255)
    email: Optional[EmailStr] = None


class UserResponse(UserBase):
    """Schema for user response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class Token(BaseModel):
    """Token response schema."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class SessionData(BaseModel):
    """Validated session payload returned by auth introspection."""
    user_id: int
    email: EmailStr
    role: UserRole


class InternalCredentials(BaseModel):
    """Credentials passed from auth_service to account_service (service-to-service)."""
    email: EmailStr
    password: str = Field(min_length=1)


class LoginRequest(BaseModel):
    """Login request schema."""
    email: EmailStr
    password: str = Field(min_length=1)


class PasswordResetRequest(BaseModel):
    """Password reset request schema."""
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation schema."""
    token: str
    new_password: str = Field(min_length=8, max_length=100)


class AdminPasswordResetRequest(BaseModel):
    """Admin password reset request schema."""
    email: EmailStr
    new_password: str = Field(min_length=8, max_length=100)


class VerificationCodeRequest(BaseModel):
    """Verification code request schema."""
    email: EmailStr


class VerificationCodeConfirm(BaseModel):
    """Verification code confirmation schema."""
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str