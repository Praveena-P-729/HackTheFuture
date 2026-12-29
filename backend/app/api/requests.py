"""Project request intake API endpoints (Module 3)."""

from fastapi import APIRouter, status

from app.schemas.request import (
    AnalyzeRequestPayload,
    AnalyzeRequestResponse,
    ErrorResponse,
)
from app.services.request_service import receive_project_request

router = APIRouter()


@router.post(
    "/analyze",
    response_model=AnalyzeRequestResponse,
    status_code=status.HTTP_200_OK,
    summary="Receive and validate a client project request",
    description=(
        "Validates the incoming client project request, trims leading and trailing "
        "whitespace, generates a unique request ID, and returns a structured JSON response."
    ),
    responses={
        200: {"description": "Project request received and validated successfully."},
        422: {
            "model": ErrorResponse,
            "description": "Validation error (empty, non-string, or exceeds maximum length).",
        },
        500: {
            "model": ErrorResponse,
            "description": "Unexpected internal server error.",
        },
    },
)
def analyze_project_request(payload: AnalyzeRequestPayload) -> AnalyzeRequestResponse:
    """Accept a validated client project request and return a unique request ID."""
    return receive_project_request(payload.project_request)
