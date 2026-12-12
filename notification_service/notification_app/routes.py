"""Notification Service API routes (internal service-to-service)."""

from fastapi import APIRouter, Depends, status

from notification_app.email_adapter import get_email_adapter_acl
from notification_app.schemas import (
    MessageResponse,
    PasswordChangedRequest,
    PasswordResetEmailRequest,
    VerificationCodeRequest,
)
from shared.app.internal_auth import require_internal_token

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    dependencies=[Depends(require_internal_token)],
)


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
    await adapter.send_verification_code(payload.email, payload.code)
    return MessageResponse(message="Verification code sent")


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
    await adapter.send_password_reset(payload.email, payload.reset_link)
    return MessageResponse(message="Password reset email sent")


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
    await adapter.send_password_changed_notification(payload.email)
    return MessageResponse(message="Password changed notification sent")
