"""Fixtures for auth_service tests (no network, no real Redis)."""

from typing import Any

import fakeredis.aioredis
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from auth_app.clients.account_client import get_account_client
from auth_app.main import app as auth_app
from shared.app.redis_client import get_redis_client

USER_ID = 1
USER_EMAIL = "user@example.com"
USER_PASSWORD = "password123"

USER: dict[str, Any] = {
    "id": USER_ID,
    "email": USER_EMAIL,
    "password": USER_PASSWORD,
    "full_name": "Test User",
    "role": "participant",
    "is_active": True,
    "is_verified": True,
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z",
}


class FakeAccountClient:
    """In-memory stand-in for account_service internal API."""

    def __init__(self, users: list[dict[str, Any]]):
        self._users = {user["email"]: user for user in users}

    async def authenticate(self, email: str, password: str) -> dict[str, Any] | None:
        user = self._users.get(email)
        if user is None or user["password"] != password:
            return None
        return {key: value for key, value in user.items() if key != "password"}

    async def get_user(self, user_id: int) -> dict[str, Any] | None:
        for user in self._users.values():
            if user["id"] == user_id:
                return {key: value for key, value in user.items() if key != "password"}
        return None


@pytest_asyncio.fixture
async def fake_redis():
    client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    try:
        yield client
    finally:
        await client.aclose()


@pytest_asyncio.fixture
async def fake_account_client():
    return FakeAccountClient([USER])


@pytest_asyncio.fixture
async def client(fake_redis, fake_account_client):
    auth_app.dependency_overrides[get_redis_client] = lambda: fake_redis
    auth_app.dependency_overrides[get_account_client] = lambda: fake_account_client
    transport = ASGITransport(app=auth_app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
    auth_app.dependency_overrides.clear()
