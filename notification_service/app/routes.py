"""Notification Service API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from notification_service.app.schemas import (
    VerificationCodeRequest,
    PasswordResetEmailRequest,
    PasswordChangedRequest,
    MessageResponse,
)
from notification_service.app.email_adapter import get_email_adapter_acl
from shared.app.exceptions import ValidationError

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.post(
    "/send-verification-code",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Send verification code",
    description="Send email verification code via Yandex SMTP (ACL).",
)
async def send_verification_code(
    payload: VerificationCodeRequest,
    adapter=Depends(get_email_adapter_acl),
) -> MessageResponse:
    """Send verification code email."""
    try:
        await adapter.send_verification_code(payload.email, payload.code)
        return MessageResponse(message="Verification code sent")
    except ValidationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post(
    "/send-password-reset",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Send password reset email",
    description="Send password reset link via Yandex SMTP (ACL).",
)
async def send_password_reset(
    payload: PasswordResetEmailRequest,
    adapter=Depends(get_email_adapter_acl),
) -> MessageResponse:
    """Send password reset email."""
    try:
        await adapter.send_password_reset(payload.email, payload.reset_link)
        return MessageResponse(message="Password reset email sent")
    except ValidationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.post(
    "/send-password-changed",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Send password changed notification",
    description="Send password changed notification via Yandex SMTP (ACL).",
)
async def send_password_changed(
    payload: PasswordChangedRequest,
    adapter=Depends(get_email_adapter_acl),
) -> MessageResponse:
    """Send password changed notification."""
    try:
        await adapter.send_password_changed_notification(payload.email)
        return MessageResponse(message="Password changed notification sent")
    except ValidationError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)