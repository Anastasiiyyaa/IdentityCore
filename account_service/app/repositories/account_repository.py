"""Account Repository - Database operations for users."""
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends
from shared.app.models import User, UserRole, Contact, ContactType
from shared.app.schemas import UserCreate, UserUpdate
from shared.app.security import hash_password
from shared.app.exceptions import NotFoundError, ConflictError
from shared.app.database import get_db


class AccountRepository:
    """Repository for user account database operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email."""
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def find_by_id(self, user_id: int) -> Optional[User]:
        """Find user by ID."""
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def create(self, user_data: UserCreate) -> User:
        """Create a new user and their primary email contact.

        Raises:
            ConflictError: If email already exists
        """
        existing = await self.find_by_email(user_data.email)
        if existing:
            raise ConflictError("Email already registered")

        user = User(
            email=user_data.email,
            hashed_password=hash_password(user_data.password),
            full_name=user_data.full_name,
            role=user_data.role,
            is_active=True,
            is_verified=False,
        )
        self.session.add(user)
        await self.session.flush()

        contact = Contact(
            user_id=user.id,
            type=ContactType.EMAIL,
            value=user.email,
            is_verified=False,
        )
        self.session.add(contact)
        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def update(self, user_id: int, user_data: UserUpdate) -> User:
        """Update user profile.

        Raises:
            NotFoundError: If user not found
            ConflictError: If email already exists
        """
        user = await self.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        if user_data.email and user_data.email != user.email:
            existing = await self.find_by_email(user_data.email)
            if existing:
                raise ConflictError("Email already registered")
            user.email = user_data.email
            user.is_verified = False

        if user_data.full_name is not None:
            user.full_name = user_data.full_name

        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def update_password(self, user_id: int, new_password: str) -> User:
        """Update user's password.

        Raises:
            NotFoundError: If user not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        user.hashed_password = hash_password(new_password)
        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def set_verified(self, user_id: int) -> User:
        """Mark user as verified and promote a visitor to participant.

        Raises:
            NotFoundError: If user not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        user.is_verified = True
        if user.role == UserRole.VISITOR:
            user.role = UserRole.PARTICIPANT

        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def set_role(self, user_id: int, role: UserRole) -> User:
        """Set a user's role.

        Raises:
            NotFoundError: If user not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        user.role = role
        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def deactivate(self, user_id: int) -> User:
        """Deactivate user account.

        Raises:
            NotFoundError: If user not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")

        user.is_active = False
        await self.session.flush()
        await self.session.refresh(user)

        return user

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self.session.commit()


async def get_account_repository(
    session: AsyncSession = Depends(get_db),
) -> AccountRepository:
    """Dependency for FastAPI to get account repository."""
    return AccountRepository(session)
