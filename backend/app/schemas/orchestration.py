"""Pydantic schemas for Module 13 central workflow orchestration."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, StrictStr, field_validator

from app.schemas.analysis import AnalyzeAIData
from app.schemas.brief import ProjectBriefData
from app.schemas.questions import GenerateQuestionsData
from app.schemas.request import MAX_REQUEST_LENGTH


class OrchestrateRequestPayload(BaseModel):
    """Input payload for executing the full workflow in one call."""

    project_request: StrictStr = Field(
        ...,
        description="Original client project request text.",
    )
    project_title: str = Field(
        default="",
        max_length=120,
        description="Optional client-provided project title.",
    )
    mode: Literal["ai", "rule_based"] = Field(
        default="ai",
        description="Execution engine: 'ai' (default) or explicit 'rule_based' fallback.",
    )
    save_to_history: bool = Field(
        default=False,
        description="When true, persist the generated brief to SQLite history.",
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


class PipelineStageResult(BaseModel):
    """Execution telemetry for a single stage in the orchestration pipeline."""

    stage: str = Field(..., description="Pipeline stage name.")
    status: Literal["completed", "skipped"] = Field(
        ..., description="Outcome status of the stage."
    )
    duration_ms: float = Field(..., ge=0.0, description="Execution duration in milliseconds.")


class OrchestrateData(BaseModel):
    """Combined output returned by the Module 13 central orchestration pipeline."""

    request_id: str
    mode: Literal["ai", "rule_based"]
    original_request: str
    analysis: AnalyzeAIData
    questions: GenerateQuestionsData
    brief: ProjectBriefData
    saved_brief_id: Optional[str] = None
    stages: List[PipelineStageResult] = Field(default_factory=list)
    total_duration_ms: float = Field(..., ge=0.0)


class OrchestrateResponse(BaseModel):
    """Standard API response envelope for POST /api/workflow/run."""

    success: bool = True
    message: str
    data: OrchestrateData
