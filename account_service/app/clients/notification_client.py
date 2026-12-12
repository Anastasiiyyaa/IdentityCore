"""HTTP client for the Notification Service."""
import httpx
from shared.app.config import get_settings
from shared.app.internal_auth import INTERNAL_TOKEN_HEADER
from shared.app.exceptions import ServiceUnavailableError, UpstreamServiceError


settings = get_settings()


class NotificationClient:
    """Thin async client over notification_service API."""

    def __init__(self) -> None:
        self.base_url = settings.notification_service_url.rstrip("/")
        self.headers = {INTERNAL_TOKEN_HEADER: settings.internal_api_token}
        self.timeout = 15.0

    async def _post(self, path: str, payload: dict) -> None:
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                response = await client.post(path, json=payload, headers=self.headers)
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError(f"Notification service unavailable: {exc}")

        if response.status_code >= 400:
            raise UpstreamServiceError(
                f"Notification service error: {response.status_code}"
            )

    async def send_verification_code(self, email: str, code: str) -> None:
        """Send an email verification code."""
        await self._post(
            "/notifications/send-verification-code",
            {"email": email, "code": code},
        )

    async def send_password_reset(self, email: str, reset_link: str) -> None:
        """Send a password reset link."""
        await self._post(
            "/notifications/send-password-reset",
            {"email": email, "reset_link": reset_link},
        )

    async def send_password_changed(self, email: str) -> None:
        """Notify a user that their password was changed."""
        await self._post(
            "/notifications/send-password-changed",
            {"email": email},
        )


_notification_client: NotificationClient | None = None


def get_notification_client() -> NotificationClient:
    """Get notification client instance."""
    global _notification_client
    if _notification_client is None:
        _notification_client = NotificationClient()
    return _notification_client
