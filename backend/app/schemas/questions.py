"""Pydantic schemas for Module 06 client clarification question generation."""

from enum import Enum
from typing import List

from pydantic import BaseModel, Field, StrictStr, field_validator

from app.schemas.analysis import AnalyzeAIData
from app.schemas.request import MAX_REQUEST_LENGTH


class QuestionPriority(str, Enum):
    """Priority level assigned to a clarification question."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class QuestionSourceType(str, Enum):
    """Origin category in Module 5 analysis that triggered the question."""

    MISSING_INFORMATION = "missing_information"
    VAGUE_STATEMENT = "vague_statement"
    UNCLEAR_REQUIREMENT = "unclear_requirement"


class ClarificationQuestion(BaseModel):
    """Single structured clarification question for a client."""

    question_id: str = Field(..., min_length=1, description="Sequential question ID (e.g., Q001).")
    question: str = Field(..., min_length=1, description="Clear, client-friendly question.")
    category: str = Field(..., min_length=1, description="Question topic category.")
    priority: QuestionPriority = Field(..., description="Priority level: high, medium, or low.")
    reason: str = Field(..., min_length=1, description="Why clarification is needed.")
    related_issue: str = Field(..., min_length=1, description="Missing or unclear project detail.")
    source_type: QuestionSourceType = Field(..., description="Analysis source type.")
    source_reference: str = Field(..., min_length=1, description="Exact reference from analysis.")

    @field_validator("question", "category", "reason", "related_issue", "source_reference")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        """Ensure required text fields are not empty or whitespace-only."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned


class AIQuestionsPayload(BaseModel):
    """Validated structured JSON output expected from the LLM for questions."""

    questions: List[ClarificationQuestion] = Field(default_factory=list)


class GenerateQuestionsRequest(BaseModel):
    """Incoming payload for generating clarification questions from Module 5 analysis."""

    original_request: StrictStr = Field(
        ...,
        description="Original client project request text.",
    )
    analysis: AnalyzeAIData = Field(
        ...,
        description="Structured Module 5 analysis output.",
    )

    @field_validator("original_request")
    @classmethod
    def validate_original_request(cls, value: str) -> str:
        """Trim outer whitespace and enforce non-empty and max-length rules."""
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Original request cannot be empty or whitespace only.")
        if len(trimmed) > MAX_REQUEST_LENGTH:
            raise ValueError(
                f"Original request cannot exceed {MAX_REQUEST_LENGTH} characters."
            )
        return trimmed


class GenerateQuestionsData(BaseModel):
    """Response payload data containing generated clarification questions."""

    request_id: str = Field(..., description="Request identifier.")
    total_questions: int = Field(..., ge=0, description="Total number of unique questions.")
    questions: List[ClarificationQuestion] = Field(default_factory=list)


class GenerateQuestionsResponse(BaseModel):
    """Standard API response envelope for clarification question generation."""

    success: bool = Field(..., description="Indicates whether generation succeeded.")
    message: str = Field(..., description="Human-readable status message.")
    data: GenerateQuestionsData = Field(..., description="Generated questions payload.")
