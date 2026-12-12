"""Fixtures for notification_service tests (email adapter is always faked)."""

from types import SimpleNamespace

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from notification_app.email_adapter import get_email_adapter_acl
from notification_app.main import app as notification_app
from shared.app.config import get_settings

INTERNAL_HEADERS = {"X-Internal-Token": get_settings().internal_api_token}


class FakeEmailAdapter:
    """Captures calls instead of contacting SMTP."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    async def send_verification_code(self, email: str, code: str) -> None:
        self.calls.append(("verification", email, code))

    async def send_password_reset(self, email: str, reset_link: str) -> None:
        self.calls.append(("reset", email, reset_link))

    async def send_password_changed_notification(self, email: str) -> None:
        self.calls.append(("changed", email, ""))


@pytest_asyncio.fixture
async def app_context():
    adapter = FakeEmailAdapter()
    notification_app.dependency_overrides[get_email_adapter_acl] = lambda: adapter
    transport = ASGITransport(app=notification_app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield SimpleNamespace(client=http_client, adapter=adapter, headers=INTERNAL_HEADERS)
    notification_app.dependency_overrides.clear()
