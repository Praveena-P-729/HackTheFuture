"""Business logic for service health reporting."""

from datetime import datetime, timezone

from app.config import get_settings
from app.schemas.health import HealthResponse


def get_health_status() -> HealthResponse:
    """Build the current health status payload from runtime settings."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc).isoformat(),
        ai_configured=bool(settings.ai_api_key.strip()),
        fallback_available=True,
    )
