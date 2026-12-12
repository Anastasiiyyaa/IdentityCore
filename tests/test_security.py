"""Basic tests for security utilities."""

from shared.app.security import create_session_token, hash_password, verify_password


def test_password_hash_and_verify():
    password = "StrongPassword123!"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_session_tokens_are_unique_and_opaque():
    tokens = {create_session_token() for _ in range(50)}
    assert len(tokens) == 50
    assert all(len(token) >= 32 for token in tokens)
