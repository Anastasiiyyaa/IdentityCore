"""Basic tests for security utilities."""
import os
import sys

# Ensure project root is importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from shared.app.security import hash_password, verify_password, create_access_token, decode_token
from shared.app.models import UserRole


def test_password_hash_and_verify():
    password = "StrongPassword123!"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_jwt_create_and_decode():
    token = create_access_token(user_id=1, email="user@example.com", role=UserRole.VISITOR)
    data = decode_token(token)
    assert data.user_id == 1
    assert data.email == "user@example.com"
    assert data.role == UserRole.VISITOR
    assert data.exp > 0