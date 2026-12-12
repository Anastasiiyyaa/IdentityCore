"""Security utilities: password hashing and opaque session tokens."""

import secrets

from passlib.context import CryptContext

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_session_token() -> str:
    """Create a cryptographically strong opaque session/reset token."""
    return secrets.token_urlsafe(32)
