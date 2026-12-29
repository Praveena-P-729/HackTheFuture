"""Pydantic schemas for Module 07 structured project brief generation."""

from enum import Enum
from typing import List

from pydantic import BaseModel, Field, StrictStr, field_validator

from app.schemas.analysis import AnalyzeAIData
from app.schemas.questions import ClarificationQuestion
from app.schemas.request import MAX_REQUEST_LENGTH


class BriefItemStatus(str, Enum):
    """Status classification for project brief items."""

    CONFIRMED = "confirmed"
    UNCLEAR = "unclear"
    TO_BE_CONFIRMED = "to_be_confirmed"


class ContentSource(str, Enum):
    """Provenance of a brief field or item."""

    CLIENT_PROVIDED = "client_provided"
    AI_SUGGESTED = "ai_suggested"
    USER_EDITED = "user_edited"


class ProjectTitleField(BaseModel):
    """Project title with explicit provenance."""

    value: str = Field(..., min_length=1, description="Project title.")
    source: ContentSource = Field(
        default=ContentSource.AI_SUGGESTED,
        description="Whether the title was client-provided, AI-suggested, or user-edited.",
    )


class BriefItem(BaseModel):
    """Reusable structured item inside project brief sections."""

    id: str = Field(default="", description="Unique item identifier within the brief.")
    title: str = Field(..., min_length=1, description="Short item title.")
    description: str = Field(..., min_length=1, description="Detailed description.")
    status: BriefItemStatus = Field(
        default=BriefItemStatus.TO_BE_CONFIRMED,
        description="Classification: confirmed, unclear, or to_be_confirmed.",
    )
    evidence: str = Field(
        default="",
        description="Exact supporting text from original request for confirmed items.",
    )
    note: str = Field(
        default="",
        description="Clarification note or impact explanation.",
    )
    source: ContentSource = Field(
        default=ContentSource.CLIENT_PROVIDED,
        description="Provenance: client_provided, ai_suggested, or user_edited.",
    )


class BriefTimeline(BaseModel):
    """Project timeline and scheduling details."""

    start_date: str = Field(default="To be confirmed")
    expected_deadline: str = Field(default="To be confirmed")
    milestones: List[str] = Field(default_factory=list)
    delivery_expectations: str = Field(default="To be confirmed")


class BriefBudget(BaseModel):
    """Project budget and cost details."""

    amount_or_range: str = Field(default="To be confirmed")
    payment_expectations: str = Field(default="To be confirmed")
    constraints: str = Field(default="To be confirmed")


class BriefSections(BaseModel):
    """Structured sections of the generated project brief."""

    confirmed_requirements: List[BriefItem] = Field(default_factory=list)
    unclear_requirements: List[BriefItem] = Field(default_factory=list)
    missing_requirements: List[BriefItem] = Field(default_factory=list)
    functional_requirements: List[BriefItem] = Field(default_factory=list)
    non_functional_requirements: List[BriefItem] = Field(default_factory=list)
    design_requirements: List[BriefItem] = Field(default_factory=list)
    technical_requirements: List[BriefItem] = Field(default_factory=list)
    user_roles: List[BriefItem] = Field(default_factory=list)
    timeline: BriefTimeline = Field(default_factory=BriefTimeline)
    budget: BriefBudget = Field(default_factory=BriefBudget)
    deliverables: List[BriefItem] = Field(default_factory=list)
    constraints: List[BriefItem] = Field(default_factory=list)
    acceptance_criteria: List[BriefItem] = Field(default_factory=list)
    clarification_questions: List[ClarificationQuestion] = Field(default_factory=list)


class AIBriefPayload(BaseModel):
    """Validated JSON structure returned by the AI provider for brief generation."""

    project_title: ProjectTitleField
    project_type: str = Field(default="Software Project", min_length=1)
    project_overview: str = Field(..., min_length=1)
    main_objective: str = Field(default="To be confirmed")
    intended_outcome: str = Field(default="To be confirmed")
    sections: BriefSections


class GenerateBriefRequest(BaseModel):
    """Incoming payload combining Modules 3, 5, and 6 data for brief generation."""

    original_request: StrictStr = Field(..., description="Original client project request.")
    project_title: str = Field(default="", description="Optional client-provided project title.")
    analysis: AnalyzeAIData = Field(..., description="Structured Module 5 analysis output.")
    clarification_questions: List[ClarificationQuestion] = Field(
        default_factory=list,
        description="Clarification questions generated in Module 6.",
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


class ProjectBriefData(BaseModel):
    """Complete structured project brief returned by the API."""

    request_id: str
    original_request: str
    project_title: ProjectTitleField
    project_type: str
    project_overview: str
    main_objective: str
    intended_outcome: str
    sections: BriefSections
    generation_status: str = Field(default="completed")


class GenerateBriefResponse(BaseModel):
    """Standard API response envelope for project brief generation."""

    success: bool = Field(..., description="Indicates whether brief generation succeeded.")
    message: str = Field(..., description="Human-readable status message.")
    data: ProjectBriefData = Field(..., description="Generated structured project brief.")
