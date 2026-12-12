"""Fixtures for account_service tests (real Postgres via testcontainers, fake Redis/HTTP)."""

from types import SimpleNamespace
from typing import Any

import fakeredis.aioredis
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

from account_app.clients.auth_client import get_auth_client
from account_app.clients.notification_client import get_notification_client
from account_app.main import app as account_app
from account_app.redis_client import get_account_redis_client
from shared.app.config import get_settings
from shared.app.database import Base, get_db
from shared.app.models import User, UserRole

INTERNAL_HEADERS = {"X-Internal-Token": get_settings().internal_api_token}


class FakeAuthClient:
    """In-memory auth_service stand-in for introspection/revocation."""

    def __init__(self) -> None:
        self.sessions: dict[str, dict[str, Any]] = {}
        self.revoked: list[int] = []

    async def introspect(self, token: str) -> dict[str, Any] | None:
        return self.sessions.get(token)

    async def revoke_all_sessions(self, user_id: int) -> None:
        self.revoked.append(user_id)


class FakeNotificationClient:
    """Records outgoing notification calls instead of sending anything."""

    def __init__(self) -> None:
        self.verification: list[tuple[str, str]] = []
        self.resets: list[tuple[str, str]] = []
        self.changed: list[str] = []

    async def send_verification_code(self, email: str, code: str) -> None:
        self.verification.append((email, code))

    async def send_password_reset(self, email: str, reset_link: str) -> None:
        self.resets.append((email, reset_link))

    async def send_password_changed(self, email: str) -> None:
        self.changed.append(email)


@pytest.fixture(scope="session")
def postgres_url():
    with PostgresContainer("postgres:15-alpine") as container:
        host = container.get_container_host_ip()
        port = container.get_exposed_port(5432)
        yield (
            f"postgresql+asyncpg://{container.username}:{container.password}"
            f"@{host}:{port}/{container.dbname}"
        )


@pytest_asyncio.fixture
async def engine(postgres_url):
    test_engine = create_async_engine(postgres_url, poolclass=NullPool)
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    try:
        yield test_engine
    finally:
        await test_engine.dispose()


@pytest_asyncio.fixture
async def app_context(engine):
    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    fake_auth = FakeAuthClient()
    fake_notification = FakeNotificationClient()

    async def override_get_db():
        async with session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def set_role(user_id: int, role: UserRole) -> None:
        async with session_maker() as session:
            await session.execute(update(User).where(User.id == user_id).values(role=role))
            await session.commit()

    account_app.dependency_overrides[get_db] = override_get_db
    account_app.dependency_overrides[get_account_redis_client] = lambda: fake_redis
    account_app.dependency_overrides[get_auth_client] = lambda: fake_auth
    account_app.dependency_overrides[get_notification_client] = lambda: fake_notification

    transport = ASGITransport(app=account_app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield SimpleNamespace(
            client=http_client,
            redis=fake_redis,
            auth=fake_auth,
            notification=fake_notification,
            set_role=set_role,
        )

    account_app.dependency_overrides.clear()
    await fake_redis.aclose()
