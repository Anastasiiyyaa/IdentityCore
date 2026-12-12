"""Tests for account_service endpoints."""

from shared.app.config import get_settings
from shared.app.models import UserRole

INTERNAL_HEADERS = {"X-Internal-Token": get_settings().internal_api_token}

PASSWORD = "password123"
NEW_PASSWORD = "newpassword123"


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_register_success_sends_code_and_stores_it(app_context):
    email = "new@example.com"

    response = await app_context.client.post(
        "/register",
        json={"email": email, "password": PASSWORD, "full_name": "New User"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == email
    assert body["role"] == "visitor"
    assert body["is_verified"] is False

    assert len(app_context.notification.verification) == 1
    sent_email, sent_code = app_context.notification.verification[0]
    assert sent_email == email
    assert len(sent_code) == 6
    assert sent_code.isdigit()

    key = f"verification:{email}"
    assert await app_context.redis.get(key) == sent_code
    assert await app_context.redis.ttl(key) > 0


async def test_register_duplicate_email_conflicts(app_context):
    payload = {"email": "dup@example.com", "password": PASSWORD}

    first = await app_context.client.post("/register", json=payload)
    second = await app_context.client.post("/register", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


async def test_register_invalid_payload_returns_422(app_context):
    response = await app_context.client.post(
        "/register", json={"email": "not-an-email", "password": PASSWORD}
    )
    assert response.status_code == 422

    short_password = await app_context.client.post(
        "/register", json={"email": "short@example.com", "password": "123"}
    )
    assert short_password.status_code == 422


async def test_profile_requires_bearer_and_supports_get_and_put(app_context):
    email = "profile@example.com"
    registered = await app_context.client.post(
        "/register", json={"email": email, "password": PASSWORD}
    )
    user_id = registered.json()["id"]
    app_context.auth.sessions["participant-token"] = {
        "user_id": user_id,
        "email": email,
        "role": "participant",
    }

    unauthorized = await app_context.client.get("/profile")
    assert unauthorized.status_code == 401

    profile = await app_context.client.get("/profile", headers=bearer("participant-token"))
    assert profile.status_code == 200
    assert profile.json()["email"] == email

    updated = await app_context.client.put(
        "/profile",
        headers=bearer("participant-token"),
        json={"full_name": "Updated Name"},
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Name"


async def test_admin_reset_password_enforces_support_role(app_context):
    target_email = "target@example.com"
    support_email = "support@example.com"

    target = await app_context.client.post(
        "/register", json={"email": target_email, "password": PASSWORD}
    )
    support = await app_context.client.post(
        "/register", json={"email": support_email, "password": PASSWORD}
    )
    target_id = target.json()["id"]
    support_id = support.json()["id"]
    await app_context.set_role(support_id, UserRole.SUPPORT)

    app_context.auth.sessions["participant-token"] = {
        "user_id": target_id,
        "email": target_email,
        "role": "participant",
    }
    app_context.auth.sessions["support-token"] = {
        "user_id": support_id,
        "email": support_email,
        "role": "support",
    }

    forbidden = await app_context.client.post(
        "/admin/reset-password",
        headers=bearer("participant-token"),
        json={"email": target_email, "new_password": NEW_PASSWORD},
    )
    assert forbidden.status_code == 403

    allowed = await app_context.client.post(
        "/admin/reset-password",
        headers=bearer("support-token"),
        json={"email": target_email, "new_password": NEW_PASSWORD},
    )
    assert allowed.status_code == 200
    assert allowed.json()["email"] == target_email

    assert app_context.notification.changed == [target_email]
    assert target_id in app_context.auth.revoked

    authenticated = await app_context.client.post(
        "/internal/authenticate",
        headers=INTERNAL_HEADERS,
        json={"email": target_email, "password": NEW_PASSWORD},
    )
    assert authenticated.status_code == 200

    internal_profile = await app_context.client.get(
        f"/internal/users/{target_id}", headers=INTERNAL_HEADERS
    )
    assert internal_profile.status_code == 200
    assert internal_profile.json()["email"] == target_email

    unauthenticated_profile = await app_context.client.get(f"/internal/users/{target_id}")
    assert unauthenticated_profile.status_code == 401


async def test_confirm_verification_promotes_and_is_idempotent(app_context):
    email = "verify@example.com"
    registered = await app_context.client.post(
        "/register", json={"email": email, "password": PASSWORD}
    )
    body = registered.json()
    assert body["role"] == "visitor"
    assert body["is_verified"] is False

    code = app_context.notification.verification[0][1]
    wrong_code = "000000" if code != "000000" else "111111"

    rejected = await app_context.client.post(
        "/confirm-verification", json={"email": email, "code": wrong_code}
    )
    assert rejected.status_code == 404

    confirmed = await app_context.client.post(
        "/confirm-verification", json={"email": email, "code": code}
    )
    assert confirmed.status_code == 200
    confirmed_body = confirmed.json()
    assert confirmed_body["is_verified"] is True
    assert confirmed_body["role"] == "participant"

    repeated = await app_context.client.post(
        "/confirm-verification", json={"email": email, "code": code}
    )
    assert repeated.status_code == 200
    assert repeated.json()["is_verified"] is True


async def test_password_reset_two_step_flow(app_context):
    email = "reset@example.com"
    registered = await app_context.client.post(
        "/register", json={"email": email, "password": PASSWORD}
    )
    user_id = registered.json()["id"]

    requested = await app_context.client.post("/request-password-reset", json={"email": email})
    assert requested.status_code == 200
    assert len(app_context.notification.resets) == 1
    sent_email, reset_link = app_context.notification.resets[0]
    assert sent_email == email
    assert "token=" in reset_link
    token = reset_link.split("token=", 1)[1]

    confirmed = await app_context.client.post(
        "/confirm-password-reset",
        json={"token": token, "new_password": NEW_PASSWORD},
    )
    assert confirmed.status_code == 200
    assert app_context.notification.changed == [email]
    assert user_id in app_context.auth.revoked

    reused = await app_context.client.post(
        "/confirm-password-reset",
        json={"token": token, "new_password": PASSWORD},
    )
    assert reused.status_code == 404

    old_credentials = await app_context.client.post(
        "/internal/authenticate",
        headers=INTERNAL_HEADERS,
        json={"email": email, "password": PASSWORD},
    )
    assert old_credentials.status_code == 401

    new_credentials = await app_context.client.post(
        "/internal/authenticate",
        headers=INTERNAL_HEADERS,
        json={"email": email, "password": NEW_PASSWORD},
    )
    assert new_credentials.status_code == 200


async def test_request_password_reset_unknown_email_is_silent(app_context):
    response = await app_context.client.post(
        "/request-password-reset", json={"email": "nobody@example.com"}
    )
    assert response.status_code == 200
    assert app_context.notification.resets == []
