"""Project request intake, AI analysis, question generation, and brief API endpoints."""

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.schemas.analysis import AnalyzeAIResponse
from app.schemas.brief import GenerateBriefRequest, GenerateBriefResponse, ProjectBriefData
from app.schemas.questions import (
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
)
from app.schemas.request import (
    AnalyzeRequestPayload,
    AnalyzeRequestResponse,
    ErrorResponse,
)
from app.services.analysis_service import analyze_project_requirements
from app.services.brief_service import generate_project_brief
from app.services.export_service import generate_docx_bytes, generate_pdf_bytes
from app.services.fallback_analyzer import (
    run_rule_based_analysis,
    run_rule_based_brief,
    run_rule_based_questions,
)
from app.services.question_service import generate_clarification_questions
from app.services.request_service import receive_project_request
from app.utils.filename import build_export_filename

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


@router.post(
    "/analyze-ai",
    response_model=AnalyzeAIResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze a client project request using AI",
    description=(
        "Validates the client project request, extracts confirmed/unclear/missing "
        "requirements with exact text evidence, identifies vague statements, and "
        "surfaces missing project information."
    ),
    responses={
        200: {"description": "Project request analyzed successfully."},
        422: {
            "model": ErrorResponse,
            "description": "Validation error (empty, non-string, or exceeds maximum length).",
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
def analyze_project_request_with_ai(
    payload: AnalyzeRequestPayload,
    mode: str = Query(
        default="ai",
        pattern="^(ai|rule_based)$",
        description="Analysis engine: 'ai' (default) or explicit 'rule_based' fallback.",
    ),
) -> AnalyzeAIResponse:
    """Run evidence-based AI (or explicit rule-based) requirement extraction."""
    if mode == "rule_based":
        return run_rule_based_analysis(payload.project_request)
    try:
        return analyze_project_requirements(payload.project_request)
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


@router.post(
    "/{request_id}/generate-questions",
    response_model=GenerateQuestionsResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate client clarification questions from Module 5 analysis",
    description=(
        "Uses the original client request and structured Module 5 analysis to generate "
        "prioritised, non-duplicated clarification questions for the client."
    ),
    responses={
        200: {"description": "Clarification questions generated successfully."},
        422: {
            "model": ErrorResponse,
            "description": "Invalid request or analysis payload.",
        },
        502: {
            "model": ErrorResponse,
            "description": "AI provider returned an invalid response.",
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
def generate_questions_endpoint(
    request_id: str,
    payload: GenerateQuestionsRequest,
    mode: str = Query(
        default="ai",
        pattern="^(ai|rule_based)$",
        description="Generation engine: 'ai' (default) or explicit 'rule_based' fallback.",
    ),
) -> GenerateQuestionsResponse:
    """Generate prioritised client clarification questions."""
    if mode == "rule_based":
        return run_rule_based_questions(request_id, payload)
    try:
        return generate_clarification_questions(request_id, payload)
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


@router.post(
    "/{request_id}/generate-brief",
    response_model=GenerateBriefResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate a structured project brief from Modules 3, 5, and 6",
    description=(
        "Combines the original client request, Module 5 analysis, and Module 6 "
        "clarification questions into a validated, editable structured project brief."
    ),
    responses={
        200: {"description": "Project brief generated successfully."},
        422: {
            "model": ErrorResponse,
            "description": "Invalid request, analysis, or questions payload.",
        },
        502: {
            "model": ErrorResponse,
            "description": "AI provider returned an invalid brief payload.",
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
def generate_brief_endpoint(
    request_id: str,
    payload: GenerateBriefRequest,
    mode: str = Query(
        default="ai",
        pattern="^(ai|rule_based)$",
        description="Generation engine: 'ai' (default) or explicit 'rule_based' fallback.",
    ),
) -> GenerateBriefResponse:
    """Generate a structured, evidence-backed project brief."""
    if mode == "rule_based":
        return run_rule_based_brief(request_id, payload)
    try:
        return generate_project_brief(request_id, payload)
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


@router.post(
    "/{request_id}/export/pdf",
    status_code=status.HTTP_200_OK,
    summary="Export the latest saved project brief as a PDF document",
    responses={
        200: {"content": {"application/pdf": {}}, "description": "PDF file download."},
        422: {"model": ErrorResponse, "description": "Invalid project brief payload."},
        500: {"model": ErrorResponse, "description": "Failed to generate PDF."},
    },
)
def export_brief_pdf(request_id: str, brief: ProjectBriefData) -> Response:
    """Generate and return a downloadable PDF document."""
    try:
        pdf_bytes = generate_pdf_bytes(brief)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate the PDF document. Please try again.",
        ) from exc

    filename = build_export_filename(brief.project_title.value, "pdf")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.post(
    "/{request_id}/export/docx",
    status_code=status.HTTP_200_OK,
    summary="Export the latest saved project brief as a Word (.docx) document",
    responses={
        200: {
            "content": {
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {}
            },
            "description": "Word document file download.",
        },
        422: {"model": ErrorResponse, "description": "Invalid project brief payload."},
        500: {"model": ErrorResponse, "description": "Failed to generate Word document."},
    },
)
def export_brief_docx(request_id: str, brief: ProjectBriefData) -> Response:
    """Generate and return a downloadable editable Word (.docx) document."""
    try:
        docx_bytes = generate_docx_bytes(brief)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate the Word document. Please try again.",
        ) from exc

    filename = build_export_filename(brief.project_title.value, "docx")
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
