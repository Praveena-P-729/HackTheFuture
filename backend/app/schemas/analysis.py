"""Pydantic schemas for AI-powered project requirement analysis."""

from typing import List, Literal

from pydantic import BaseModel, Field

RequirementStatus = Literal["confirmed", "unclear", "missing"]


class ExtractedRequirement(BaseModel):
    """Single requirement extracted from a client project request."""

    title: str = Field(..., min_length=1, description="Short requirement title.")
    category: str = Field(
        default="Functional Requirements",
        description="Requirement category (e.g., Functional Requirements, Integrations, Budget).",
    )
    description: str = Field(..., min_length=1, description="Clear summary of the requirement.")
    status: RequirementStatus = Field(
        ...,
        description="Classification: confirmed, unclear, or missing.",
    )
    evidence: str = Field(
        default="",
        description="Exact supporting phrase from the original client request.",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Model confidence score between 0.0 and 1.0.",
    )


class VagueStatement(BaseModel):
    """Ambiguous or underspecified expression detected in the client request."""

    phrase: str = Field(..., min_length=1, description="Exact vague phrase from the request.")
    reason: str = Field(..., min_length=1, description="Why the expression is unclear.")
    clarification_needed: str = Field(
        ..., min_length=1, description="Specific details needed to remove ambiguity."
    )
    suggested_clarification: str = Field(
        default="",
        description="Suggested follow-up direction for the client.",
    )


class MissingInformation(BaseModel):
    """Important project detail omitted from the client request."""

    category: str = Field(..., min_length=1, description="Missing information category.")
    description: str = Field(..., min_length=1, description="What is missing and why it matters.")
    why_it_matters: str = Field(
        default="",
        description="Impact of this missing detail on planning or delivery.",
    )
    status: Literal["to_be_confirmed"] = Field(
        default="to_be_confirmed",
        description="Always marked as to_be_confirmed.",
    )


class AIAnalysisPayload(BaseModel):
    """Validated structured JSON output expected from the LLM provider."""

    project_overview: str = Field(..., min_length=1)
    project_type: str = Field(default="Software Project")
    requirements: List[ExtractedRequirement] = Field(default_factory=list)
    vague_statements: List[VagueStatement] = Field(default_factory=list)
    missing_information: List[MissingInformation] = Field(default_factory=list)


class AnalyzeAIData(BaseModel):
    """Response payload data returned by POST /api/requests/analyze-ai."""

    request_id: str = Field(..., description="Unique identifier for this analysis.")
    original_request: str = Field(..., description="Preserved original client request.")
    project_overview: str = Field(..., description="Concise summary of the project.")
    project_type: str = Field(..., description="Identified project type.")
    requirements: List[ExtractedRequirement] = Field(default_factory=list)
    vague_statements: List[VagueStatement] = Field(default_factory=list)
    missing_information: List[MissingInformation] = Field(default_factory=list)


class AnalyzeAIResponse(BaseModel):
    """Standard API response envelope for AI requirement analysis."""

    success: bool = Field(..., description="Indicates whether analysis succeeded.")
    message: str = Field(..., description="Human-readable status message.")
    data: AnalyzeAIData = Field(..., description="Structured AI analysis output.")
