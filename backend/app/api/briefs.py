"""REST API endpoints for Module 09 project brief history and storage."""

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.schemas.brief_history import (
    BriefListResponse,
    SaveBriefPayload,
    SavedBriefResponse,
)
from app.schemas.request import ErrorResponse
from app.services.brief_repository import (
    create_or_update_by_request_id,
    delete_brief,
    get_brief_by_id,
    list_briefs,
    update_brief,
)

router = APIRouter()


@router.get(
    "",
    response_model=BriefListResponse,
    status_code=status.HTTP_200_OK,
    summary="List saved project briefs with search, filter, sort, and pagination",
)
def get_saved_briefs(
    search: str = Query(default="", description="Search title, description, or original request."),
    status_filter: str = Query(
        default="all",
        alias="status",
        description="Filter: all, completed, draft, recently_created, recently_updated.",
    ),
    sort: str = Query(
        default="newest",
        description="Sort order: newest, oldest, recently_updated, alphabetical.",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
) -> BriefListResponse:
    """Return paginated list of saved project briefs."""
    data = list_briefs(
        search=search,
        status_filter=status_filter,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    return BriefListResponse(
        success=True,
        message="Project briefs retrieved successfully",
        data=data,
    )


@router.get(
    "/{brief_id}",
    response_model=SavedBriefResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a single saved project brief",
    responses={404: {"model": ErrorResponse, "description": "Brief not found."}},
)
def get_single_brief(brief_id: str) -> SavedBriefResponse:
    """Fetch complete saved brief record by ID."""
    record = get_brief_by_id(brief_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project brief not found.",
        )
    return SavedBriefResponse(
        success=True,
        message="Project brief retrieved successfully",
        data=record,
    )


@router.post(
    "",
    response_model=SavedBriefResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save a project brief to history",
    responses={
        200: {"description": "Existing brief updated (duplicate request_id prevented)."},
        201: {"description": "New project brief saved successfully."},
        422: {"model": ErrorResponse, "description": "Validation error."},
    },
)
def save_brief(payload: SaveBriefPayload, response: Response) -> SavedBriefResponse:
    """Persist a new project brief (or update existing record if same request_id)."""
    record, is_created = create_or_update_by_request_id(payload)
    if not is_created:
        response.status_code = status.HTTP_200_OK
    return SavedBriefResponse(
        success=True,
        message="Project brief saved successfully.",
        data=record,
    )


@router.put(
    "/{brief_id}",
    response_model=SavedBriefResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an existing saved project brief",
    responses={404: {"model": ErrorResponse, "description": "Brief not found."}},
)
def update_saved_brief(brief_id: str, payload: SaveBriefPayload) -> SavedBriefResponse:
    """Update an existing brief record and refresh updated_at."""
    record = update_brief(brief_id, payload)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project brief not found.",
        )
    return SavedBriefResponse(
        success=True,
        message="Project brief updated successfully.",
        data=record,
    )


@router.delete(
    "/{brief_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a saved project brief",
    responses={404: {"model": ErrorResponse, "description": "Brief not found."}},
)
def delete_saved_brief(brief_id: str) -> Response:
    """Remove a saved project brief by ID."""
    deleted = delete_brief(brief_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project brief not found.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
