"""Business logic for AI requirement extraction and evidence verification."""

import uuid
from typing import List

from app.ai.analyzer import analyze_with_ai
from app.schemas.analysis import (
    AnalyzeAIData,
    AnalyzeAIResponse,
    ExtractedRequirement,
)


def _verify_evidence(
    requirements: List[ExtractedRequirement],
    original_request: str,
) -> List[ExtractedRequirement]:
    """Ensure confirmed requirements have exact supporting evidence in the original text."""
    normalized_request = original_request.lower()
    verified: List[ExtractedRequirement] = []

    for req in requirements:
        evidence_clean = req.evidence.strip()
        if req.status == "confirmed":
            if not evidence_clean or evidence_clean.lower() not in normalized_request:
                verified.append(
                    req.model_copy(
                        update={
                            "status": "unclear",
                            "evidence": "",
                        }
                    )
                )
                continue
        verified.append(req.model_copy(update={"evidence": evidence_clean}))

    return verified


def analyze_project_requirements(original_request: str) -> AnalyzeAIResponse:
    """Analyze a client request using the configured AI provider and verify evidence."""
    ai_output = analyze_with_ai(original_request)
    verified_requirements = _verify_evidence(ai_output.requirements, original_request)

    data = AnalyzeAIData(
        request_id=str(uuid.uuid4()),
        original_request=original_request,
        project_overview=ai_output.project_overview,
        project_type=ai_output.project_type,
        requirements=verified_requirements,
        vague_statements=ai_output.vague_statements,
        missing_information=ai_output.missing_information,
    )

    return AnalyzeAIResponse(
        success=True,
        message="Project request analyzed successfully",
        data=data,
    )
