"""Pydantic models for health-check responses."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Structured response returned by the health-check endpoint."""

    status: str = Field(..., description="Operational status of the backend service.")
    service: str = Field(..., description="Configured service name.")
    version: str = Field(..., description="Current application version.")
    environment: str = Field(..., description="Active runtime environment.")
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp of the check.")
    ai_configured: bool = Field(
        default=False,
        description="Whether an external AI API key is configured (never exposes secrets).",
    )
    fallback_available: bool = Field(
        default=True,
        description="Whether deterministic rule-based fallback mode is available.",
    )
