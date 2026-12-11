"""Auth Service configuration."""
from shared.app.config import get_settings


settings = get_settings()

# Auth-specific settings
SESSION_TTL_SECONDS = 1800  # 30 minutes
SESSION_PREFIX = "session:"