"""Pydantic schemas for project request intake and validation."""

from pydantic import BaseModel, Field, StrictStr, field_validator

MAX_REQUEST_LENGTH = 5000


class AnalyzeRequestPayload(BaseModel):
    """Incoming payload for submitting a client project request."""

    project_request: StrictStr = Field(
        ...,
        description="Original client project request text.",
        examples=[
            "I need a modern e-commerce website with user login and payment integration."
        ],
    )

    @field_validator("project_request")
    @classmethod
    def validate_project_request(cls, value: str) -> str:
        """Trim outer whitespace and enforce non-empty and max-length rules."""
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Project request cannot be empty or whitespace only.")
        if len(trimmed) > MAX_REQUEST_LENGTH:
            raise ValueError(
                f"Project request cannot exceed {MAX_REQUEST_LENGTH} characters."
            )
        return trimmed


class AnalyzeRequestData(BaseModel):
    """Structured data returned after a project request is accepted."""

    request_id: str = Field(..., description="Unique identifier generated for the request.")
    original_request: str = Field(..., description="Trimmed original client project request.")
    status: str = Field(..., description="Current intake status of the request.")


class AnalyzeRequestResponse(BaseModel):
    """Standard API response envelope for request submission."""

    success: bool = Field(..., description="Indicates whether the request was accepted.")
    message: str = Field(..., description="Human-readable status message.")
    data: AnalyzeRequestData = Field(..., description="Accepted request metadata.")


class ErrorResponse(BaseModel):
    """Structured error response returned when a request fails."""

    success: bool = Field(default=False, description="Always false for error responses.")
    message: str = Field(..., description="Human-readable error summary.")
