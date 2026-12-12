"""Auth Service configuration."""

from shared.app.config import get_settings

settings = get_settings()

# Session settings (single source of truth: shared settings)
SESSION_TTL_SECONDS = settings.session_ttl_seconds
SESSION_PREFIX = "session:"
