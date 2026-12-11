"""Account Repository - Database operations for users."""
from typing import Optional
from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession
from shared.app.models import User, UserRole
from shared.app.schemas import UserCreate, UserUpdate
from shared.app.security import hash_password
from shared.app.exceptions import NotFoundError, ConflictError


class AccountRepository:
    """Repository for user account database operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email.
        
        Args:
            email: User's email
            
        Returns:
            User if found, None otherwise
        """
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def find_by_id(self, user_id: int) -> Optional[User]:
        """Find user by ID.
        
        Args:
            user_id: User's ID
            
        Returns:
            User if found, None otherwise
        """
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def create(self, user_data: UserCreate) -> User:
        """Create a new user.
        
        Args:
            user_data: User creation data
            
        Returns:
            Created user
            
        Raises:
            ConflictError: If email already exists
        """
        # Check if email exists
        existing = await self.find_by_email(user_data.email)
        if existing:
            raise ConflictError("Email already registered")
        
        # Hash password
        hashed_password = hash_password(user_data.password)
        
        # Create user
        user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            role=user_data.role,
            is_active=True,
            is_verified=False,
        )
        
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        
        return user

    async def update(self, user_id: int, user_data: UserUpdate) -> User:
        """Update user profile.
        
        Args:
            user_id: User's ID
            user_data: Updated user data
            
        Returns:
            Updated user
            
        Raises:
            NotFoundError: If user not found
            ConflictError: If email already exists
        """
        user = await self.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        
        # Check email uniqueness if changing
        if user_data.email and user_data.email != user.email:
            existing = await self.find_by_email(user_data.email)
            if existing:
                raise ConflictError("Email already registered")
            user.email = user_data.email
            user.is_verified = False  # Require re-verification
        
        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        
        await self.session.flush()
        await self.session.refresh(user)
        
        return user

    async def update_password(self, user_id: int, new_password: str) -> User:
        """Update user's password.
        
        Args:
            user_id: User's ID
            new_password: New password (plain text)
            
        Returns:
            Updated user
            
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
        """Mark user as verified.
        
        Args:
            user_id: User's ID
            
        Returns:
            Updated user
            
        Raises:
            NotFoundError: If user not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            raise NotFoundError("User not found")
        
        user.is_verified = True
        await self.session.flush()
        await self.session.refresh(user)
        
        return user

    async def deactivate(self, user_id: int) -> User:
        """Deactivate user account.
        
        Args:
            user_id: User's ID
            
        Returns:
            Updated user
            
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


async def get_account_repository(session=__import__("shared.app.database", fromlist=["get_db"]).get_db):
    """Dependency for FastAPI to get account repository."""
    async for db in session():
        yield AccountRepository(db)