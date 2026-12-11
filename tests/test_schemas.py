"""Basic tests for Pydantic schemas."""
import os
import sys
import pytest
from pydantic import ValidationError

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from shared.app.schemas import UserCreate, LoginRequest, AdminPasswordResetRequest
from shared.app.models import UserRole


def test_user_create_valid():
    user = UserCreate(email="test@example.com", password="password123", full_name="Test User")
    assert user.email == "test@example.com"
    assert user.role == UserRole.VISITOR


def test_user_create_invalid_email():
    with pytest.raises(ValidationError):
        UserCreate(email="not-an-email", password="password123")


def test_login_request_requires_password():
    with pytest.raises(ValidationError):
        LoginRequest(email="test@example.com", password="")


def test_admin_reset_schema():
    req = AdminPasswordResetRequest(email="user@example.com", new_password="newpassword123")
    assert req.email == "user@example.com"