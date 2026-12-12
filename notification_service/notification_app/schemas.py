"""Schemas for notification service."""

from pydantic import BaseModel, EmailStr, Field


class VerificationCodeRequest(BaseModel):
    """Request to send verification code."""

    email: EmailStr
    code: str = Field(min_length=4, max_length=10)


class PasswordResetEmailRequest(BaseModel):
    """Request to send password reset email."""

    email: EmailStr
    reset_link: str = Field(min_length=1)


class PasswordChangedRequest(BaseModel):
    """Request to send password changed notification."""

    email: EmailStr


class MessageResponse(BaseModel):
    """Generic response."""

    message: str
