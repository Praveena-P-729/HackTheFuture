"""REST API endpoints for Module 18: Requirement-to-Test Case Generator."""

from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query, Response, status

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.schemas.request import ErrorResponse
from app.schemas.test_cases import (
    BulkReviewPayload,
    BulkReviewResponse,
    CoverageSummaryResponse,
    CreateTestCasePayload,
    GenerateTestCasesRequest,
    GenerateTestCasesResponse,
    ProposalDecisionPayload,
    ProposalDecisionResponse,
    TestCaseDetailResponse,
    TestCaseListResponse,
    TraceabilityResponse,
    UpdateTestCasePayload,
    WorkspaceMetaResponse,
)
from app.services.test_case_repository import (
    bulk_update_review_status,
    create_manual_test_case,
    delete_test_case,
    duplicate_test_case,
    export_test_cases_csv,
    get_test_case_by_id,
    list_test_cases,
    resolve_proposal,
    update_test_case,
)
from app.services.test_case_service import (
    build_source_hashes,
    build_traceability_matrix,
    compute_coverage_summary,
    generate_test_cases_for_brief,
    get_workspace_meta,
    verify_project_access,
)
from app.services.auth_service import get_user_from_auth_header
from app.utils.filename import build_export_filename

router = APIRouter()


def _resolve_role(
    authorization: Optional[str],
    x_user_role: Optional[str],
) -> Optional[str]:
    """Prefer verified JWT user role over header when authenticated."""
    user = get_user_from_auth_header(authorization)
    if user:
        return user.role
    return x_user_role


@router.get(
    "/{brief_id}/test-cases/meta",
    response_model=WorkspaceMetaResponse,
    summary="Fetch eligible requirements, open questions, and pending proposals",
)
def get_test_case_workspace_meta(
    brief_id: str,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> WorkspaceMetaResponse:
    brief, version, title = verify_project_access(
        brief_id, write=False, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    meta = get_workspace_meta(brief_id, brief, version, title)
    return WorkspaceMetaResponse(
        message="Workspace metadata loaded successfully",
        data=meta,
    )


@router.post(
    "/{brief_id}/test-cases/generate",
    response_model=GenerateTestCasesResponse,
    responses={
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
    summary="Generate traceable test cases from confirmed requirements",
)
def generate_test_cases(
    brief_id: str,
    payload: GenerateTestCasesRequest,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> GenerateTestCasesResponse:
    brief, version, _title = verify_project_access(
        brief_id, write=True, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    try:
        result = generate_test_cases_for_brief(brief_id, brief, version, payload)
    except AIProviderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    except AIProviderTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc)
        ) from exc
    except InvalidAIResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc

    return GenerateTestCasesResponse(
        message=(
            f"Created {result.created_count} test case(s), "
            f"skipped {result.skipped_duplicate_count} duplicate(s), "
            f"proposed {result.proposed_changes_count} update(s)."
        ),
        data=result,
    )


@router.get(
    "/{brief_id}/test-cases/coverage",
    response_model=CoverageSummaryResponse,
    summary="Test coverage summary for Module 18 & readiness dashboard integration",
)
def get_test_case_coverage(
    brief_id: str,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> CoverageSummaryResponse:
    brief, version, _title = verify_project_access(
        brief_id, write=False, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    summary = compute_coverage_summary(brief_id, brief, version)
    return CoverageSummaryResponse(
        message="Coverage summary computed successfully",
        data=summary,
    )


@router.get(
    "/{brief_id}/test-cases/traceability",
    response_model=TraceabilityResponse,
    summary="Traceability matrix: Requirement → Acceptance Criterion → Test Cases",
)
def get_test_case_traceability(
    brief_id: str,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> TraceabilityResponse:
    brief, _version, _title = verify_project_access(
        brief_id, write=False, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    matrix = build_traceability_matrix(brief_id, brief)
    return TraceabilityResponse(
        message="Traceability matrix loaded successfully",
        data=matrix,
    )


@router.get(
    "/{brief_id}/test-cases/export/csv",
    summary="Export test cases to CSV with formula-injection protection",
)
def export_csv(
    brief_id: str,
    search: str = Query(default=""),
    requirement_id: str = Query(default=""),
    case_type: str = Query(default=""),
    priority: str = Query(default=""),
    review_status: str = Query(default=""),
    execution_status: str = Query(default=""),
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> Response:
    _brief, _version, title = verify_project_access(
        brief_id, write=False, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    cases = list_test_cases(
        brief_id=brief_id,
        search=search,
        requirement_id=requirement_id,
        case_type=case_type,
        priority=priority,
        review_status=review_status,
        execution_status=execution_status,
    )
    csv_bytes = export_test_cases_csv(cases)
    filename = build_export_filename(f"{title}_Test_Cases", "csv")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/{brief_id}/test-cases/bulk-review",
    response_model=BulkReviewResponse,
    summary="Bulk update review status (e.g. Reviewed / Approved)",
)
def bulk_review(
    brief_id: str,
    payload: BulkReviewPayload,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> BulkReviewResponse:
    verify_project_access(
        brief_id, write=True, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    updated_count = bulk_update_review_status(brief_id, payload)
    return BulkReviewResponse(
        message=f"Updated {updated_count} test case(s) to '{payload.review_status}'.",
        updated_count=updated_count,
    )


@router.post(
    "/{brief_id}/test-cases/proposals/{proposal_id}",
    response_model=ProposalDecisionResponse,
    summary="Accept or reject a pending regeneration proposal",
)
def decide_proposal(
    brief_id: str,
    proposal_id: str,
    payload: ProposalDecisionPayload,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> ProposalDecisionResponse:
    _brief, version, _title = verify_project_access(
        brief_id, write=True, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    resolved = resolve_proposal(brief_id, proposal_id, payload.decision, version)
    if not resolved:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending proposal not found.",
        )
    return ProposalDecisionResponse(
        message=f"Proposal {resolved.status}.",
        data=resolved,
    )


@router.get(
    "/{brief_id}/test-cases",
    response_model=TestCaseListResponse,
    summary="List and filter test cases for a project brief",
)
def get_test_cases(
    brief_id: str,
    search: str = Query(default=""),
    requirement_id: str = Query(default=""),
    case_type: str = Query(default=""),
    priority: str = Query(default=""),
    review_status: str = Query(default=""),
    execution_status: str = Query(default=""),
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> TestCaseListResponse:
    verify_project_access(
        brief_id, write=False, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    cases = list_test_cases(
        brief_id=brief_id,
        search=search,
        requirement_id=requirement_id,
        case_type=case_type,
        priority=priority,
        review_status=review_status,
        execution_status=execution_status,
    )
    return TestCaseListResponse(
        message=f"Retrieved {len(cases)} test case(s).",
        data=cases,
    )


@router.post(
    "/{brief_id}/test-cases",
    response_model=TestCaseDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Manually create a test case",
)
def create_test_case(
    brief_id: str,
    payload: CreateTestCasePayload,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> TestCaseDetailResponse:
    brief, version, _title = verify_project_access(
        brief_id, write=True, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    req_hashes, crit_hashes = build_source_hashes(brief)
    r_hash = req_hashes.get(payload.linked_requirement_id.strip(), "")
    c_hash = crit_hashes.get(payload.linked_criterion_id.strip(), "")
    source_hash = f"{r_hash}:{c_hash}" if (r_hash and c_hash) else r_hash
    created = create_manual_test_case(brief_id, version, payload, source_hash=source_hash)
    return TestCaseDetailResponse(
        message="Test case created successfully.",
        data=created,
    )


@router.get(
    "/{brief_id}/test-cases/{test_case_id}",
    response_model=TestCaseDetailResponse,
    summary="Retrieve a single test case",
)
def get_single_test_case(
    brief_id: str,
    test_case_id: str,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> TestCaseDetailResponse:
    verify_project_access(
        brief_id, write=False, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    record = get_test_case_by_id(brief_id, test_case_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found.",
        )
    return TestCaseDetailResponse(message="Test case retrieved.", data=record)


@router.put(
    "/{brief_id}/test-cases/{test_case_id}",
    response_model=TestCaseDetailResponse,
    summary="Update a test case (preserves manual edits on regeneration)",
)
def edit_test_case(
    brief_id: str,
    test_case_id: str,
    payload: UpdateTestCasePayload,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> TestCaseDetailResponse:
    verify_project_access(
        brief_id, write=True, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    updated = update_test_case(brief_id, test_case_id, payload)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found.",
        )
    return TestCaseDetailResponse(message="Test case updated successfully.", data=updated)


@router.post(
    "/{brief_id}/test-cases/{test_case_id}/duplicate",
    response_model=TestCaseDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate a test case with a new never-reused code",
)
def duplicate_single_test_case(
    brief_id: str,
    test_case_id: str,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> TestCaseDetailResponse:
    verify_project_access(
        brief_id, write=True, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    duplicated = duplicate_test_case(brief_id, test_case_id)
    if not duplicated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found.",
        )
    return TestCaseDetailResponse(message="Test case duplicated successfully.", data=duplicated)


@router.delete(
    "/{brief_id}/test-cases/{test_case_id}",
    summary="Delete a test case (its code is never reused)",
)
def remove_test_case(
    brief_id: str,
    test_case_id: str,
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_project_scope: Optional[str] = Header(default=None),
) -> dict:
    verify_project_access(
        brief_id, write=True, actor_role=_resolve_role(authorization, x_user_role), scoped_project_id=x_project_scope
    )
    deleted = delete_test_case(brief_id, test_case_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found.",
        )
    return {"success": True, "message": "Test case deleted successfully."}
