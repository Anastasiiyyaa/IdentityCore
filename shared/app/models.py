"""Shared SQLAlchemy models."""
import enum
from datetime import datetime
from sqlalchemy import (
    String,
    DateTime,
    Enum,
    ForeignKey,
    func,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from shared.app.database import Base


class UserRole(str, enum.Enum):
    """User roles in the system."""
    VISITOR = "visitor"
    PARTICIPANT = "participant"
    SUPPORT = "support"


class ContactType(str, enum.Enum):
    """Types of user contact channels."""
    EMAIL = "email"
    PHONE = "phone"


class User(Base):
    """User model."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, native_enum=False),
        default=UserRole.VISITOR,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"


class Contact(Base):
    """Contact channel (email/phone) belonging to a user."""
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    type: Mapped[ContactType] = mapped_column(
        Enum(ContactType, native_enum=False),
        default=ContactType.EMAIL,
        nullable=False,
    )
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    is_verified: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("user_id", "type", "value", name="uq_contacts_user_type_value"),
    )

    def __repr__(self) -> str:
        return f"<Contact(id={self.id}, user_id={self.user_id}, type={self.type})>"