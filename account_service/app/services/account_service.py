"""Account Service - Business logic for user accounts."""
import json
import logging
import secrets
from typing import Optional
from redis.exceptions import RedisError
from shared.app.schemas import UserCreate, UserUpdate, UserResponse
from shared.app.models import User, UserRole
from shared.app.exceptions import (
    NotFoundError,
    ServiceUnavailableError,
)
from shared.app.security import create_session_token
from shared.app.config import get_settings
from app.repositories.account_repository import (
    AccountRepository,
    get_account_repository,
)
from app.redis_client import get_account_redis_client
from app.clients.auth_client import get_auth_client
from app.clients.notification_client import get_notification_client
from fastapi import Depends


logger = logging.getLogger(__name__)
settings = get_settings()


class AccountService:
    """Service for user account business logic."""

    def __init__(self, repository: AccountRepository):
        self.repository = repository
        self.notification_client = get_notification_client()
        self.auth_client = get_auth_client()
        self.redis = get_account_redis_client()
        self.verification_ttl = 900  # 15 minutes
        self.reset_ttl = 3600  # 1 hour

    async def register(self, user_data: UserCreate) -> UserResponse:
        """Register a new user and send an email verification code."""
        user_data.role = UserRole.VISITOR

        user = await self.repository.create(user_data)
        await self.repository.commit()

        try:
            await self._send_verification_code(user.email)
        except Exception as exc:
            logger.warning("Verification email was not sent to %s: %s", user.email, exc)

        return UserResponse.model_validate(user)

    async def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticate user by email and password (used by internal API)."""
        from shared.app.security import verify_password

        user = await self.repository.find_by_email(email)
        if not user or not user.is_active:
            return None

        if not verify_password(password, user.hashed_password):
            return None

        return user

    async def get_user(self, user_id: int) -> UserResponse:
        """Return a user profile by id (used by internal API)."""
        user = await self.repository.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        return UserResponse.model_validate(user)

    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email."""
        return await self.repository.find_by_email(email)

    async def get_profile(self, user_id: int) -> UserResponse:
        """Get user profile."""
        user = await self.repository.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        return UserResponse.model_validate(user)

    async def update_profile(self, user_id: int, user_data: UserUpdate) -> UserResponse:
        """Update user profile."""
        user = await self.repository.update(user_id, user_data)
        return UserResponse.model_validate(user)

    async def request_password_reset(self, email: str) -> None:
        """Request password reset - sends reset link to email."""
        user = await self.repository.find_by_email(email)
        if not user:
            return

        reset_token = create_session_token()
        key = f"password_reset:{reset_token}"
        data = json.dumps({"user_id": user.id, "email": user.email})

        try:
            await self.redis.setex(key, self.reset_ttl, data)
        except RedisError as exc:
            raise ServiceUnavailableError(f"Account store unavailable: {exc}")

        reset_link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={reset_token}"
        await self.notification_client.send_password_reset(user.email, reset_link)

    async def confirm_password_reset(self, token: str, new_password: str) -> UserResponse:
        """Confirm password reset with token."""
        key = f"password_reset:{token}"
        try:
            data = await self.redis.get(key)
        except RedisError as exc:
            raise ServiceUnavailableError(f"Account store unavailable: {exc}")

        if not data:
            raise NotFoundError("Invalid or expired reset token")

        reset_data = json.loads(data)
        user_id = reset_data["user_id"]

        user = await self.repository.update_password(user_id, new_password)
        await self.repository.commit()

        try:
            await self.redis.delete(key)
        except RedisError:
            logger.warning("Failed to delete used reset token for user %s", user_id)

        await self._after_password_change(user)

        return UserResponse.model_validate(user)

    async def admin_reset_password(self, email: str, new_password: str) -> UserResponse:
        """Admin reset password for any user."""
        user = await self.repository.find_by_email(email)
        if not user:
            raise NotFoundError("User not found")

        user = await self.repository.update_password(user.id, new_password)
        await self.repository.commit()

        await self._after_password_change(user)

        return UserResponse.model_validate(user)

    async def _after_password_change(self, user: User) -> None:
        """Notify the user and revoke active sessions (best-effort)."""
        try:
            await self.notification_client.send_password_changed(user.email)
        except Exception as exc:
            logger.warning("Password-changed email was not sent to %s: %s", user.email, exc)

        try:
            await self.auth_client.revoke_all_sessions(user.id)
        except Exception as exc:
            logger.warning("Failed to revoke sessions for user %s: %s", user.id, exc)

    async def request_verification_code(self, email: str) -> None:
        """Request new verification code."""
        user = await self.repository.find_by_email(email)
        if not user or user.is_verified:
            return

        await self._send_verification_code(user.email)

    async def confirm_verification_code(self, email: str, code: str) -> UserResponse:
        """Confirm verification code. Promotes a visitor to participant."""
        user = await self.repository.find_by_email(email)
        if not user:
            raise NotFoundError("User not found")

        if user.is_verified:
            return UserResponse.model_validate(user)

        key = f"verification:{email}"
        try:
            stored_code = await self.redis.get(key)
        except RedisError as exc:
            raise ServiceUnavailableError(f"Account store unavailable: {exc}")

        if not stored_code or not secrets.compare_digest(stored_code, code):
            raise NotFoundError("Invalid or expired verification code")

        user = await self.repository.set_verified(user.id)
        await self.repository.commit()

        try:
            await self.redis.delete(key)
        except RedisError:
            logger.warning("Failed to delete used verification code for %s", email)

        return UserResponse.model_validate(user)

    async def _send_verification_code(self, email: str) -> None:
        """Generate and send a verification code via notification_service."""
        code = f"{secrets.randbelow(900000) + 100000}"
        key = f"verification:{email}"

        try:
            await self.redis.setex(key, self.verification_ttl, code)
        except RedisError as exc:
            raise ServiceUnavailableError(f"Account store unavailable: {exc}")

        await self.notification_client.send_verification_code(email, code)


async def get_account_service(
    repository: AccountRepository = Depends(get_account_repository),
) -> AccountService:
    """Dependency for FastAPI to get account service."""
    return AccountService(repository=repository)
