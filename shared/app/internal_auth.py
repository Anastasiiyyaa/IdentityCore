"""Internal service-to-service authentication dependency."""

import secrets

from fastapi import Header, HTTPException, status

from shared.app.config import get_settings

settings = get_settings()
INTERNAL_TOKEN_HEADER = "X-Internal-Token"


async def require_internal_token(
    x_internal_token: str | None = Header(default=None, alias=INTERNAL_TOKEN_HEADER),
) -> None:
    """Validate the shared internal token used between microservices."""
    expected = settings.internal_api_token
    if (
        not x_internal_token
        or not expected
        or not secrets.compare_digest(x_internal_token, expected)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing internal service token",
        )
