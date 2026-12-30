"""Pydantic schemas for Module 09 project brief storage and history."""

from typing import List

from pydantic import BaseModel, Field

from app.schemas.brief import ProjectBriefData


class SaveBriefPayload(BaseModel):
    """Request body for creating or updating a saved project brief."""

    brief: ProjectBriefData = Field(..., description="Complete structured project brief.")
    user_modified: bool = Field(
        default=False,
        description="Whether the brief includes manual user edits.",
    )
    generation_status: str = Field(
        default="completed",
        description="Current status (e.g., completed or draft).",
    )


class BriefSummaryItem(BaseModel):
    """Compact brief representation returned in history listings."""

    id: str
    request_id: str
    project_title: str
    project_type: str
    project_overview: str
    generation_status: str
    user_modified: bool
    created_at: str
    updated_at: str


class BriefListData(BaseModel):
    """Paginated list of saved project briefs."""

    items: List[BriefSummaryItem] = Field(default_factory=list)
    page: int
    page_size: int
    total: int
    total_pages: int


class BriefListResponse(BaseModel):
    """Standard API response envelope for GET /api/briefs."""

    success: bool = True
    message: str
    data: BriefListData


class SavedBriefDetail(BaseModel):
    """Complete persisted project brief record."""

    id: str
    request_id: str
    project_title: str
    project_type: str
    original_request: str
    project_overview: str
    structured_brief: ProjectBriefData
    generation_status: str
    user_modified: bool
    created_at: str
    updated_at: str


class SavedBriefResponse(BaseModel):
    """Standard API response envelope for single saved brief endpoints."""

    success: bool = True
    message: str
    data: SavedBriefDetail
