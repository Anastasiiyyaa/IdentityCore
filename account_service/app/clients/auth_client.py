"""HTTP client for the Auth Service (session introspection, revocation)."""
from typing import Optional
import httpx
from shared.app.config import get_settings
from shared.app.internal_auth import INTERNAL_TOKEN_HEADER
from shared.app.exceptions import ServiceUnavailableError, UpstreamServiceError


settings = get_settings()


class AuthClient:
    """Thin async client over auth_service internal API."""

    def __init__(self) -> None:
        self.base_url = settings.auth_service_url.rstrip("/")
        self.headers = {INTERNAL_TOKEN_HEADER: settings.internal_api_token}
        self.timeout = 10.0

    async def _request(self, method: str, path: str, headers: dict | None = None) -> httpx.Response:
        merged_headers = dict(self.headers)
        if headers:
            merged_headers.update(headers)
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                return await client.request(method, path, headers=merged_headers)
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError(f"Auth service unavailable: {exc}")

    async def introspect(self, token: str) -> Optional[dict]:
        """Validate a session token. Returns session data or None if invalid."""
        response = await self._request(
            "POST",
            "/internal/introspect",
            headers={"Authorization": f"Bearer {token}"},
        )
        if response.status_code == 401:
            return None
        if response.status_code == 503:
            raise ServiceUnavailableError("Auth service unavailable")
        if response.status_code >= 400:
            raise UpstreamServiceError(f"Auth service error: {response.status_code}")
        return response.json()

    async def revoke_all_sessions(self, user_id: int) -> None:
        """Invalidate all sessions of a user."""
        response = await self._request("POST", f"/internal/sessions/revoke/{user_id}")
        if response.status_code >= 400:
            raise UpstreamServiceError(f"Auth service error: {response.status_code}")


_auth_client: AuthClient | None = None


def get_auth_client() -> AuthClient:
    """Get auth client instance."""
    global _auth_client
    if _auth_client is None:
        _auth_client = AuthClient()
    return _auth_client
