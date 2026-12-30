"""Business logic for project brief generation, evidence verification, and integrity."""

from typing import List, Set

from app.ai.brief_generator import generate_brief_with_ai
from app.schemas.brief import (
    BriefItem,
    BriefItemStatus,
    ContentSource,
    GenerateBriefRequest,
    GenerateBriefResponse,
    ProjectBriefData,
    ProjectTitleField,
)
from app.schemas.questions import ClarificationQuestion


def _verify_brief_items(
    items: List[BriefItem],
    prefix: str,
    original_request: str,
) -> List[BriefItem]:
    """Ensure confirmed items contain real supporting evidence from the original request."""
    normalized_request = original_request.lower()
    verified: List[BriefItem] = []

    for idx, item in enumerate(items, start=1):
        item_id = item.id.strip() or f"{prefix}-{idx}"
        evidence_clean = item.evidence.strip()
        status = item.status

        if status == BriefItemStatus.CONFIRMED:
            if not evidence_clean or evidence_clean.lower() not in normalized_request:
                status = BriefItemStatus.UNCLEAR
                evidence_clean = ""

        verified.append(
            item.model_copy(
                update={
                    "id": item_id,
                    "status": status,
                    "evidence": evidence_clean,
                }
            )
        )

    return verified


def _deduplicate_questions(
    questions: List[ClarificationQuestion],
) -> List[ClarificationQuestion]:
    """Preserve unique Module 6 clarification questions without duplication."""
    seen: Set[str] = set()
    unique: List[ClarificationQuestion] = []

    for q in questions:
        key = " ".join(q.question.lower().split())
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(q)

    return unique


def generate_project_brief(
    request_id: str,
    payload: GenerateBriefRequest,
) -> GenerateBriefResponse:
    """Generate, verify, and package a structured project brief from Modules 3, 5, and 6."""
    ai_brief = generate_brief_with_ai(
        original_request=payload.original_request,
        project_title=payload.project_title.strip(),
        analysis=payload.analysis,
        clarification_questions=payload.clarification_questions,
    )

    if payload.project_title.strip():
        final_title = ProjectTitleField(
            value=payload.project_title.strip(),
            source=ContentSource.CLIENT_PROVIDED,
        )
    else:
        final_title = ProjectTitleField(
            value=ai_brief.project_title.value,
            source=ContentSource.AI_SUGGESTED,
        )

    sections = ai_brief.sections.model_copy(
        update={
            "confirmed_requirements": _verify_brief_items(
                ai_brief.sections.confirmed_requirements,
                "req-c",
                payload.original_request,
            ),
            "unclear_requirements": _verify_brief_items(
                ai_brief.sections.unclear_requirements,
                "req-u",
                payload.original_request,
            ),
            "missing_requirements": _verify_brief_items(
                ai_brief.sections.missing_requirements,
                "req-m",
                payload.original_request,
            ),
            "functional_requirements": _verify_brief_items(
                ai_brief.sections.functional_requirements,
                "func",
                payload.original_request,
            ),
            "non_functional_requirements": _verify_brief_items(
                ai_brief.sections.non_functional_requirements,
                "nfr",
                payload.original_request,
            ),
            "design_requirements": _verify_brief_items(
                ai_brief.sections.design_requirements,
                "design",
                payload.original_request,
            ),
            "technical_requirements": _verify_brief_items(
                ai_brief.sections.technical_requirements,
                "tech",
                payload.original_request,
            ),
            "user_roles": _verify_brief_items(
                ai_brief.sections.user_roles,
                "role",
                payload.original_request,
            ),
            "deliverables": _verify_brief_items(
                ai_brief.sections.deliverables,
                "deliv",
                payload.original_request,
            ),
            "constraints": _verify_brief_items(
                ai_brief.sections.constraints,
                "const",
                payload.original_request,
            ),
            "acceptance_criteria": _verify_brief_items(
                ai_brief.sections.acceptance_criteria,
                "ac",
                payload.original_request,
            ),
            # Preserve exact Module 6 questions without AI mutation or duplication.
            "clarification_questions": _deduplicate_questions(
                payload.clarification_questions
            ),
        }
    )

    brief_data = ProjectBriefData(
        request_id=request_id,
        original_request=payload.original_request,
        project_title=final_title,
        project_type=ai_brief.project_type,
        project_overview=ai_brief.project_overview,
        main_objective=ai_brief.main_objective,
        intended_outcome=ai_brief.intended_outcome,
        sections=sections,
        generation_status="completed",
    )

    return GenerateBriefResponse(
        success=True,
        message="Project brief generated successfully",
        data=brief_data,
    )
