"""Pydantic models for health-check responses."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Structured response returned by the health-check endpoint."""

    status: str = Field(..., description="Operational status of the backend service.")
    service: str = Field(..., description="Configured service name.")
    version: str = Field(..., description="Current application version.")
    environment: str = Field(..., description="Active runtime environment.")
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp of the check.")
