"""HTTP client for the Account Service (service-to-service)."""
from typing import Optional
import httpx
from shared.app.config import get_settings
from shared.app.internal_auth import INTERNAL_TOKEN_HEADER
from shared.app.exceptions import ServiceUnavailableError, UpstreamServiceError


settings = get_settings()


class AccountClient:
    """Thin async client over account_service internal API."""

    def __init__(self) -> None:
        self.base_url = settings.account_service_url.rstrip("/")
        self.headers = {INTERNAL_TOKEN_HEADER: settings.internal_api_token}
        self.timeout = 10.0

    async def _request(self, method: str, path: str, json: dict | None = None) -> httpx.Response:
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                return await client.request(method, path, json=json, headers=self.headers)
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError(f"Account service unavailable: {exc}")

    async def authenticate(self, email: str, password: str) -> Optional[dict]:
        """Verify credentials via account_service. Returns user data or None."""
        response = await self._request(
            "POST",
            "/internal/authenticate",
            json={"email": email, "password": password},
        )
        if response.status_code == 401:
            return None
        if response.status_code == 503:
            raise ServiceUnavailableError("Account service unavailable")
        if response.status_code >= 400:
            raise UpstreamServiceError(f"Account service error: {response.status_code}")
        return response.json()

    async def get_user(self, user_id: int) -> Optional[dict]:
        """Fetch a user by id. Returns user data or None if not found."""
        response = await self._request("GET", f"/internal/users/{user_id}")
        if response.status_code == 404:
            return None
        if response.status_code == 503:
            raise ServiceUnavailableError("Account service unavailable")
        if response.status_code >= 400:
            raise UpstreamServiceError(f"Account service error: {response.status_code}")
        return response.json()


_account_client: AccountClient | None = None


def get_account_client() -> AccountClient:
    """Get account client instance."""
    global _account_client
    if _account_client is None:
        _account_client = AccountClient()
    return _account_client
