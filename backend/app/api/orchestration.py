"""Module 13 REST API endpoint for central BriefReady workflow orchestration."""

from fastapi import APIRouter, HTTPException, status

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.schemas.orchestration import OrchestrateRequestPayload, OrchestrateResponse
from app.schemas.request import ErrorResponse
from app.services.orchestration_service import run_complete_workflow

router = APIRouter()


@router.post(
    "/run",
    response_model=OrchestrateResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute the complete BriefReady workflow (Module 13 Orchestration)",
    description=(
        "Runs Request Intake → Requirement Analysis & Evidence Verification → "
        "Clarification Question Generation → Structured Project Brief Generation "
        "→ Optional SQLite Persistence in a single orchestrated request."
    ),
    responses={
        200: {"description": "Complete workflow executed successfully."},
        422: {
            "model": ErrorResponse,
            "description": "Validation error (empty, non-string, invalid mode, or exceeds max length).",
        },
        502: {
            "model": ErrorResponse,
            "description": "AI provider returned an invalid or unparseable response.",
        },
        503: {
            "model": ErrorResponse,
            "description": "AI provider is unavailable or unconfigured.",
        },
        504: {
            "model": ErrorResponse,
            "description": "AI provider request timed out.",
        },
    },
)
def run_workflow(payload: OrchestrateRequestPayload) -> OrchestrateResponse:
    """Execute the full BriefReady pipeline with centralised error handling."""
    try:
        return run_complete_workflow(payload)
    except AIProviderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except AIProviderTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        ) from exc
    except InvalidAIResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
