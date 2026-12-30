"""Business logic for Module 18: eligibility, permissions, generation, coverage & traceability."""

import re
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, status

from app.ai.test_case_generator import (
    generate_test_cases_rule_based,
    generate_test_cases_with_ai,
)
from app.db import get_connection
from app.schemas.brief import BriefItem, BriefItemStatus, ProjectBriefData
from app.schemas.test_cases import (
    CoverageSummaryData,
    CriterionCoverageItem,
    EligibleRequirementItem,
    GenerateTestCasesRequest,
    GenerateTestCasesResultData,
    SkippedRequirementItem,
    TestCaseRecord,
    TraceabilityCriterionNode,
    TraceabilityRequirementNode,
    WorkspaceMetaData,
)
from app.services.test_case_repository import (
    compute_source_hash,
    list_open_questions,
    list_pending_proposals,
    list_test_cases,
    mark_stale_for_brief_update,
    save_generated_batch,
)

_OUT_OF_SCOPE_RE = re.compile(
    r"\b(out of scope|out-of-scope|excluded|not included|will not include|won't include|future phase|deferred)\b",
    re.IGNORECASE,
)

_READONLY_ROLES = {"viewer", "readonly", "read_only"}


def _get_brief_and_version(brief_id: str) -> Tuple[ProjectBriefData, int, str]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT project_title, structured_brief, brief_version FROM project_briefs WHERE id = ?",
            (brief_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project brief not found.",
        )

    import json

    brief = ProjectBriefData.model_validate(json.loads(row["structured_brief"]))
    return brief, int(row["brief_version"]), row["project_title"]


def verify_project_access(
    brief_id: str,
    write: bool = False,
    actor_role: Optional[str] = None,
    scoped_project_id: Optional[str] = None,
) -> Tuple[ProjectBriefData, int, str]:
    """Enforce project-level isolation and role permission guard on every read/write.

    - If X-Project-Scope header is supplied, it must match brief_id (prevents cross-project access).
    - If X-User-Role header is supplied with a read-only role, write operations return 403.
    - Always verifies brief_id exists (404 otherwise).
    """
    if scoped_project_id and scoped_project_id.strip() != brief_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this project brief.",
        )
    if write and actor_role and actor_role.strip().lower() in _READONLY_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Read-only role cannot modify test cases for this project.",
        )
    return _get_brief_and_version(brief_id)


def _is_out_of_scope(item: BriefItem) -> bool:
    combined = f"{item.title} {item.description} {item.note}"
    return bool(_OUT_OF_SCOPE_RE.search(combined))


def _collect_all_requirements(brief: ProjectBriefData) -> List[BriefItem]:
    """Collect distinct requirement items preserving stable IDs."""
    seen = set()
    items: List[BriefItem] = []
    buckets = [
        brief.sections.confirmed_requirements,
        brief.sections.unclear_requirements,
        brief.sections.missing_requirements,
        brief.sections.functional_requirements,
        brief.sections.non_functional_requirements,
    ]
    for idx_bucket, bucket in enumerate(buckets):
        for idx_item, item in enumerate(bucket):
            item_id = (item.id or "").strip() or f"REQ-{idx_bucket + 1}-{idx_item + 1}"
            if item_id in seen:
                continue
            seen.add(item_id)
            if not item.id:
                item = item.model_copy(update={"id": item_id})
            items.append(item)
    return items


def _collect_exclusions(brief: ProjectBriefData) -> List[str]:
    exclusions: List[str] = []
    for bucket in (
        brief.sections.constraints,
        brief.sections.deliverables,
        brief.sections.confirmed_requirements,
    ):
        for item in bucket:
            if _is_out_of_scope(item):
                exclusions.append(f"{item.title}: {item.description}")
    return exclusions


def _normalize_criteria(brief: ProjectBriefData) -> List[Dict]:
    criteria: List[Dict] = []
    for idx, crit in enumerate(brief.sections.acceptance_criteria):
        crit_id = (crit.id or "").strip() or f"AC-{idx + 1}"
        criteria.append(
            {
                "id": crit_id,
                "title": crit.title,
                "description": crit.description,
                "status": crit.status.value,
                "evidence": crit.evidence,
            }
        )
    return criteria


def _match_criteria_to_requirement(
    req: BriefItem,
    criteria: List[Dict],
) -> List[Dict]:
    """Match acceptance criteria to a requirement using explicit keyword overlap."""
    req_tokens = {
        tok
        for tok in re.findall(r"[a-z0-9]{4,}", f"{req.title} {req.description}".lower())
    }
    if not req_tokens:
        return []

    matched: List[Dict] = []
    for crit in criteria:
        crit_text = f"{crit['title']} {crit['description']}".lower()
        crit_tokens = set(re.findall(r"[a-z0-9]{4,}", crit_text))
        if req.id.lower() in crit_text or len(req_tokens & crit_tokens) >= 1:
            matched.append(crit)
    return matched


def build_source_hashes(brief: ProjectBriefData) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Build stable content hashes for confirmed requirements and acceptance criteria."""
    req_hashes: Dict[str, str] = {}
    for req in _collect_all_requirements(brief):
        if req.status == BriefItemStatus.CONFIRMED and not _is_out_of_scope(req):
            req_hashes[req.id] = compute_source_hash(f"{req.title}|{req.description}")

    crit_hashes: Dict[str, str] = {}
    for crit in _normalize_criteria(brief):
        crit_hashes[crit["id"]] = compute_source_hash(f"{crit['title']}|{crit['description']}")
    return req_hashes, crit_hashes


def notify_brief_updated(brief_id: str, brief: ProjectBriefData) -> int:
    """Called when a brief is updated to mark affected test cases 'Needs Update'."""
    req_hashes, crit_hashes = build_source_hashes(brief)
    return mark_stale_for_brief_update(brief_id, req_hashes, crit_hashes)


def get_workspace_meta(brief_id: str, brief: ProjectBriefData, brief_version: int, project_title: str) -> WorkspaceMetaData:
    all_reqs = _collect_all_requirements(brief)
    criteria = _normalize_criteria(brief)

    items: List[EligibleRequirementItem] = []
    for req in all_reqs:
        eligible = True
        skip_reason = ""
        if _is_out_of_scope(req):
            eligible = False
            skip_reason = "Listed as out of scope / excluded."
        elif req.status != BriefItemStatus.CONFIRMED:
            eligible = False
            skip_reason = (
                f"Requirement status is '{req.status.value}' (only confirmed requirements are eligible)."
            )
        matched = _match_criteria_to_requirement(req, criteria) if eligible else []
        items.append(
            EligibleRequirementItem(
                id=req.id,
                title=req.title,
                description=req.description,
                status=req.status.value,
                eligible=eligible,
                skip_reason=skip_reason,
                matching_criteria_count=len(matched),
            )
        )

    return WorkspaceMetaData(
        brief_id=brief_id,
        project_title=project_title,
        brief_version=brief_version,
        requirements=items,
        open_questions=list_open_questions(brief_id),
        pending_proposals=list_pending_proposals(brief_id),
    )


def generate_test_cases_for_brief(
    brief_id: str,
    brief: ProjectBriefData,
    brief_version: int,
    request: GenerateTestCasesRequest,
) -> GenerateTestCasesResultData:
    """Generate structured, validated, deduplicated test cases for eligible requirements."""
    all_reqs = _collect_all_requirements(brief)
    criteria = _normalize_criteria(brief)
    exclusions = _collect_exclusions(brief)
    selected_ids = set(request.requirement_ids or [])

    eligible_reqs: List[Dict] = []
    skipped: List[SkippedRequirementItem] = []
    criteria_by_req: Dict[str, List[Dict]] = {}
    req_hashes, crit_hashes = build_source_hashes(brief)
    pair_hashes: Dict[Tuple[str, str], str] = {}

    for req in all_reqs:
        if selected_ids and req.id not in selected_ids:
            continue
        if _is_out_of_scope(req):
            skipped.append(
                SkippedRequirementItem(
                    requirement_id=req.id,
                    title=req.title,
                    reason="Skipped because item is explicitly marked out of scope / excluded.",
                )
            )
            continue
        if req.status != BriefItemStatus.CONFIRMED:
            skipped.append(
                SkippedRequirementItem(
                    requirement_id=req.id,
                    title=req.title,
                    reason=(
                        f"Skipped because requirement status is '{req.status.value}'. "
                        "Only confirmed requirements can generate test cases."
                    ),
                )
            )
            continue

        matched_criteria = _match_criteria_to_requirement(req, criteria)
        criteria_by_req[req.id] = matched_criteria
        eligible_reqs.append(
            {
                "id": req.id,
                "title": req.title,
                "description": req.description,
                "evidence": req.evidence,
                "user_story": "",
            }
        )
        pair_hashes[(req.id, "")] = req_hashes.get(req.id, "")
        for crit in matched_criteria:
            pair_hashes[(req.id, crit["id"])] = (
                f"{req_hashes.get(req.id, '')}:{crit_hashes.get(crit['id'], '')}"
            )

    if not eligible_reqs:
        return GenerateTestCasesResultData(
            brief_id=brief_id,
            source_brief_version=brief_version,
            created_count=0,
            skipped_duplicate_count=0,
            proposed_changes_count=0,
            created_test_cases=[],
            proposals=[],
            skipped_requirements=skipped,
            open_questions=[],
            partial_failures=[],
        )

    if request.mode == "rule_based":
        batch = generate_test_cases_rule_based(eligible_reqs, criteria_by_req)
    else:
        batch = generate_test_cases_with_ai(
            eligible_requirements=eligible_reqs,
            criteria=criteria,
            exclusions=exclusions,
            brief_version=brief_version,
        )

    # Filter out any AI items that reference non-eligible or excluded requirements.
    eligible_ids = {r["id"] for r in eligible_reqs}
    valid_items = []
    partial_failures: List[str] = []
    for item in batch.test_cases:
        if item.linked_requirement_id not in eligible_ids:
            partial_failures.append(
                f"Rejected generated test case '{item.title}': linked requirement "
                f"'{item.linked_requirement_id}' is not confirmed/eligible."
            )
            continue
        valid_items.append(item)

    created, skipped_dupes, proposals, saved_questions = save_generated_batch(
        brief_id=brief_id,
        brief_version=brief_version,
        items=valid_items,
        open_questions=batch.open_questions,
        source_hashes=pair_hashes,
        regenerate=request.regenerate,
    )

    return GenerateTestCasesResultData(
        brief_id=brief_id,
        source_brief_version=brief_version,
        created_count=len(created),
        skipped_duplicate_count=skipped_dupes,
        proposed_changes_count=len(proposals),
        created_test_cases=created,
        proposals=proposals,
        skipped_requirements=skipped,
        open_questions=saved_questions,
        partial_failures=partial_failures,
    )


def compute_coverage_summary(
    brief_id: str,
    brief: ProjectBriefData,
    brief_version: int,
) -> CoverageSummaryData:
    all_reqs = _collect_all_requirements(brief)
    eligible_count = sum(
        1
        for r in all_reqs
        if r.status == BriefItemStatus.CONFIRMED and not _is_out_of_scope(r)
    )
    criteria = _normalize_criteria(brief)
    cases = list_test_cases(brief_id)

    by_crit: Dict[str, List[TestCaseRecord]] = {}
    unlinked = 0
    by_review: Dict[str, int] = {"Draft": 0, "Reviewed": 0, "Approved": 0, "Needs Update": 0}
    by_exec: Dict[str, int] = {"Not Run": 0, "Passed": 0, "Failed": 0, "Blocked": 0}
    by_type: Dict[str, int] = {"positive": 0, "negative": 0, "boundary": 0, "edge": 0, "permission": 0}
    by_priority: Dict[str, int] = {"high": 0, "medium": 0, "low": 0}

    for tc in cases:
        by_review[tc.review_status.value] = by_review.get(tc.review_status.value, 0) + 1
        by_exec[tc.execution_status.value] = by_exec.get(tc.execution_status.value, 0) + 1
        by_type[tc.case_type.value] = by_type.get(tc.case_type.value, 0) + 1
        by_priority[tc.priority.value] = by_priority.get(tc.priority.value, 0) + 1
        if tc.linked_criterion_id:
            by_crit.setdefault(tc.linked_criterion_id, []).append(tc)
        if not tc.linked_requirement_id and not tc.linked_criterion_id:
            unlinked += 1

    breakdown: List[CriterionCoverageItem] = []
    covered = 0
    for crit in criteria:
        matched = by_crit.get(crit["id"], [])
        is_covered = len(matched) > 0
        if is_covered:
            covered += 1
        breakdown.append(
            CriterionCoverageItem(
                criterion_id=crit["id"],
                criterion_title=crit["title"],
                criterion_description=crit["description"],
                test_case_count=len(matched),
                covered=is_covered,
                test_case_codes=[m.test_case_code for m in matched],
            )
        )

    total_criteria = len(criteria)
    uncovered = total_criteria - covered
    pct = round((covered / total_criteria) * 100, 1) if total_criteria > 0 else 0.0

    return CoverageSummaryData(
        brief_id=brief_id,
        brief_version=brief_version,
        total_requirements=len(all_reqs),
        eligible_requirements=eligible_count,
        total_criteria=total_criteria,
        covered_criteria=covered,
        uncovered_criteria=uncovered,
        coverage_percent=pct,
        total_test_cases=len(cases),
        by_review_status=by_review,
        by_execution_status=by_exec,
        by_type=by_type,
        by_priority=by_priority,
        criteria_breakdown=breakdown,
        unlinked_test_cases=unlinked,
    )


def build_traceability_matrix(
    brief_id: str,
    brief: ProjectBriefData,
) -> List[TraceabilityRequirementNode]:
    all_reqs = _collect_all_requirements(brief)
    criteria = _normalize_criteria(brief)
    cases = list_test_cases(brief_id)

    cases_by_req_crit: Dict[Tuple[str, str], List[TestCaseRecord]] = {}
    for tc in cases:
        cases_by_req_crit.setdefault(
            (tc.linked_requirement_id, tc.linked_criterion_id), []
        ).append(tc)

    nodes: List[TraceabilityRequirementNode] = []
    for req in all_reqs:
        eligible = req.status == BriefItemStatus.CONFIRMED and not _is_out_of_scope(req)
        skip_reason = (
            "Listed as out of scope / excluded."
            if _is_out_of_scope(req)
            else (
                f"Status is '{req.status.value}'."
                if req.status != BriefItemStatus.CONFIRMED
                else ""
            )
        )
        matched_criteria = _match_criteria_to_requirement(req, criteria)
        crit_nodes = [
            TraceabilityCriterionNode(
                criterion_id=c["id"],
                criterion_title=c["title"],
                criterion_description=c["description"],
                test_cases=cases_by_req_crit.get((req.id, c["id"]), []),
            )
            for c in matched_criteria
        ]
        direct_cases = cases_by_req_crit.get((req.id, ""), [])
        nodes.append(
            TraceabilityRequirementNode(
                requirement_id=req.id,
                requirement_title=req.title,
                status=req.status.value,
                eligible=eligible,
                skip_reason=skip_reason,
                criteria=crit_nodes,
                direct_test_cases=direct_cases,
            )
        )
    return nodes
