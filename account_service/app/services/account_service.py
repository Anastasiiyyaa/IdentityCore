"""Account Service - Business logic for user accounts."""
from typing import Optional
from shared.app.schemas import UserCreate, UserUpdate, UserResponse
from shared.app.models import User, UserRole
from shared.app.exceptions import NotFoundError, ConflictError, AuthorizationError
from account_service.app.repositories.account_repository import AccountRepository
from shared.app.email_adapter import get_email_adapter
from shared.app.security import create_session_token
from shared.app.redis_client import get_redis_client
import json


class AccountService:
    """Service for user account business logic."""

    def __init__(self, repository: AccountRepository):
        self.repository = repository
        self.email_adapter = get_email_adapter()
        self.redis = get_redis_client()
        self.verification_ttl = 900  # 15 minutes
        self.reset_ttl = 3600  # 1 hour

    async def register(self, user_data: UserCreate) -> UserResponse:
        """Register a new user.
        
        Args:
            user_data: User registration data
            
        Returns:
            Created user response
            
        Raises:
            ConflictError: If email already exists
        """
        # Force role to VISITOR for self-registration
        user_data.role = UserRole.VISITOR
        
        user = await self.repository.create(user_data)
        
        # Send verification email
        await self._send_verification_code(user.email, user.id)
        
        return UserResponse.model_validate(user)

    async def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticate user by email and password.
        
        Args:
            email: User's email
            password: Plain text password
            
        Returns:
            User if authentication successful, None otherwise
        """
        from shared.app.security import verify_password
        
        user = await self.repository.find_by_email(email)
        if not user:
            return None
        
        if not user.is_active:
            return None
        
        if not verify_password(password, user.hashed_password):
            return None
        
        return user

    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email.
        
        Args:
            email: User's email
            
        Returns:
            User if found, None otherwise
        """
        return await self.repository.find_by_email(email)

    async def get_profile(self, user_id: int) -> UserResponse:
        """Get user profile.
        
        Args:
            user_id: User's ID
            
        Returns:
            User profile
            
        Raises:
            NotFoundError: If user not found
        """
        user = await self.repository.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        return UserResponse.model_validate(user)

    async def update_profile(self, user_id: int, user_data: UserUpdate) -> UserResponse:
        """Update user profile.
        
        Args:
            user_id: User's ID
            user_data: Updated profile data
            
        Returns:
            Updated user profile
            
        Raises:
            NotFoundError: If user not found
            ConflictError: If email already exists
        """
        user = await self.repository.update(user_id, user_data)
        return UserResponse.model_validate(user)

    async def request_password_reset(self, email: str) -> None:
        """Request password reset - sends reset link to email.
        
        Args:
            email: User's email
        """
        user = await self.repository.find_by_email(email)
        if not user:
            # Don't reveal if email exists
            return
        
        # Generate reset token
        reset_token = create_session_token()
        key = f"password_reset:{reset_token}"
        
        # Store in Redis with TTL
        data = json.dumps({"user_id": user.id, "email": user.email})
        await self.redis.setex(key, self.reset_ttl, data)
        
        # In a real app, you'd send a link like: /reset-password?token={reset_token}
        reset_link = f"http://localhost:8000/reset-password?token={reset_token}"
        await self.email_adapter.send_password_reset(user.email, reset_link)

    async def confirm_password_reset(self, token: str, new_password: str) -> UserResponse:
        """Confirm password reset with token.
        
        Args:
            token: Reset token
            new_password: New password
            
        Returns:
            Updated user
            
        Raises:
            NotFoundError: If token invalid or expired
        """
        key = f"password_reset:{token}"
        data = await self.redis.get(key)
        
        if not data:
            raise NotFoundError("Invalid or expired reset token")
        
        import json
        reset_data = json.loads(data)
        user_id = reset_data["user_id"]
        
        # Update password
        user = await self.repository.update_password(user_id, new_password)
        
        # Delete used token
        await self.redis.delete(key)
        
        # Notify user
        await self.email_adapter.send_password_changed_notification(user.email)
        
        # Invalidate all sessions for security
        user_sessions_key = f"session:user:{user_id}"
        session_tokens = await self.redis.smembers(user_sessions_key)
        if session_tokens:
            session_keys = [f"session:{t}" for t in session_tokens]
            await self.redis.delete(*session_keys)
        await self.redis.delete(user_sessions_key)
        
        return UserResponse.model_validate(user)

    async def admin_reset_password(self, email: str, new_password: str) -> UserResponse:
        """Admin reset password for any user.
        
        Args:
            email: Target user's email
            new_password: New password
            
        Returns:
            Updated user
            
        Raises:
            NotFoundError: If user not found
        """
        user = await self.repository.find_by_email(email)
        if not user:
            raise NotFoundError("User not found")
        
        user = await self.repository.update_password(user.id, new_password)
        
        # Notify user
        await self.email_adapter.send_password_changed_notification(user.email)
        
        # Invalidate all sessions
        user_sessions_key = f"session:user:{user.id}"
        session_tokens = await self.redis.smembers(user_sessions_key)
        if session_tokens:
            session_keys = [f"session:{t}" for t in session_tokens]
            await self.redis.delete(*session_keys)
        await self.redis.delete(user_sessions_key)
        
        return UserResponse.model_validate(user)

    async def request_verification_code(self, email: str) -> None:
        """Request new verification code.
        
        Args:
            email: User's email
        """
        user = await self.repository.find_by_email(email)
        if not user or user.is_verified:
            return
        
        await self._send_verification_code(user.email, user.id)

    async def confirm_verification_code(self, email: str, code: str) -> UserResponse:
        """Confirm verification code.
        
        Args:
            email: User's email
            code: Verification code
            
        Returns:
            Updated user
            
        Raises:
            NotFoundError: If code invalid or expired
        """
        key = f"verification:{email}"
        stored_code = await self.redis.get(key)
        
        if not stored_code or stored_code != code:
            raise NotFoundError("Invalid or expired verification code")
        
        user = await self.repository.find_by_email(email)
        if not user:
            raise NotFoundError("User not found")
        
        user = await self.repository.set_verified(user.id)
        
        # Delete used code
        await self.redis.delete(key)
        
        return UserResponse.model_validate(user)

    async def _send_verification_code(self, email: str, user_id: int) -> None:
        """Generate and send verification code.
        
        Args:
            email: User's email
            user_id: User's ID
        """
        import random
        code = f"{random.randint(100000, 999999)}"
        key = f"verification:{email}"
        await self.redis.setex(key, self.verification_ttl, code)
        await self.email_adapter.send_verification_code(email, code)


async def get_account_service(repository=__import__("account_service.app.repositories.account_repository", fromlist=["get_account_repository"]).get_account_repository):
    """Dependency for FastAPI to get account service."""
    async for repo in repository():
        yield AccountService(repo)