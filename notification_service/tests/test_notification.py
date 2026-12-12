"""Tests for notification_service endpoints with a mocked email adapter."""


async def test_send_verification_code_calls_adapter_with_args(app_context):
    response = await app_context.client.post(
        "/notifications/send-verification-code",
        headers=app_context.headers,
        json={"email": "user@example.com", "code": "123456"},
    )

    assert response.status_code == 200
    assert app_context.adapter.calls == [("verification", "user@example.com", "123456")]


async def test_send_password_reset_calls_adapter_with_args(app_context):
    response = await app_context.client.post(
        "/notifications/send-password-reset",
        headers=app_context.headers,
        json={
            "email": "user@example.com",
            "reset_link": "http://localhost:3000/reset?token=abc",
        },
    )

    assert response.status_code == 200
    assert app_context.adapter.calls == [
        ("reset", "user@example.com", "http://localhost:3000/reset?token=abc")
    ]


async def test_send_password_changed_calls_adapter_with_args(app_context):
    response = await app_context.client.post(
        "/notifications/send-password-changed",
        headers=app_context.headers,
        json={"email": "user@example.com"},
    )

    assert response.status_code == 200
    assert app_context.adapter.calls == [("changed", "user@example.com", "")]


async def test_internal_token_is_required(app_context):
    response = await app_context.client.post(
        "/notifications/send-verification-code",
        json={"email": "user@example.com", "code": "123456"},
    )

    assert response.status_code == 401
    assert app_context.adapter.calls == []


async def test_invalid_payload_returns_422(app_context):
    response = await app_context.client.post(
        "/notifications/send-verification-code",
        headers=app_context.headers,
        json={"email": "user@example.com"},
    )

    assert response.status_code == 422
    assert app_context.adapter.calls == []
