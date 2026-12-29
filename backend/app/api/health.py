"""Health-check API endpoints."""

from fastapi import APIRouter

from app.schemas.health import HealthResponse
from app.services.health_service import get_health_status

router = APIRouter()


@router.get("", response_model=HealthResponse, summary="Service health check")
def health_check() -> HealthResponse:
    """Return current backend service health and environment metadata."""
    return get_health_status()
