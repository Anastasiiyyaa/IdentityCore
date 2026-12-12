"""Tests for auth_service public endpoints."""

import json

USER_ID = 1
USER_EMAIL = "user@example.com"
USER_PASSWORD = "password123"


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_login_success_creates_session_with_ttl(client, fake_redis):
    response = await client.post("/login", json={"email": USER_EMAIL, "password": USER_PASSWORD})

    assert response.status_code == 200
    token = response.json()["access_token"]
    key = f"session:{token}"

    assert await fake_redis.exists(key) == 1
    assert await fake_redis.ttl(key) > 0

    payload = json.loads(await fake_redis.get(key))
    assert payload["user_id"] == USER_ID
    assert payload["role"] == "participant"


async def test_login_wrong_password_returns_401(client):
    response = await client.post("/login", json={"email": USER_EMAIL, "password": "wrong-password"})
    assert response.status_code == 401


async def test_login_unknown_email_returns_401(client):
    response = await client.post(
        "/login", json={"email": "nobody@example.com", "password": USER_PASSWORD}
    )
    assert response.status_code == 401


async def test_logout_deletes_session_key(client, fake_redis):
    login = await client.post("/login", json={"email": USER_EMAIL, "password": USER_PASSWORD})
    token = login.json()["access_token"]
    key = f"session:{token}"
    assert await fake_redis.exists(key) == 1

    logout = await client.post("/logout", headers=bearer(token))
    assert logout.status_code == 200
    assert await fake_redis.exists(key) == 0

    second_logout = await client.post("/logout", headers=bearer(token))
    assert second_logout.status_code == 401


async def test_me_requires_token_and_returns_profile(client):
    unauthorized = await client.get("/me")
    assert unauthorized.status_code == 401

    login = await client.post("/login", json={"email": USER_EMAIL, "password": USER_PASSWORD})
    token = login.json()["access_token"]

    response = await client.get("/me", headers=bearer(token))
    assert response.status_code == 200
    assert response.json()["email"] == USER_EMAIL


async def test_refresh_extends_session_ttl(client, fake_redis):
    login = await client.post("/login", json={"email": USER_EMAIL, "password": USER_PASSWORD})
    token = login.json()["access_token"]
    key = f"session:{token}"

    await fake_redis.expire(key, 5)
    assert await fake_redis.ttl(key) <= 5

    refreshed = await client.post("/refresh", headers=bearer(token))

    assert refreshed.status_code == 200
    assert await fake_redis.ttl(key) > 5
