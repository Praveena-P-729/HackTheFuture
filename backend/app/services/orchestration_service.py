"""Central orchestration service connecting project workflow steps.

Executes the complete pipeline sequentially without duplicating module logic:
  1. Request Intake & Validation (Module 4)
  2. Requirement Analysis & Evidence Verification (Module 5 / Rule-Based Fallback)
  3. Clarification Question Generation (Module 6 / Rule-Based Fallback)
  4. Project Brief Generation & Verification (Module 7 / Rule-Based Fallback)
  5. Optional SQLite Persistence (Module 9)
"""

import time
from typing import List

from app.schemas.brief import GenerateBriefRequest
from app.schemas.brief_history import SaveBriefPayload
from app.schemas.orchestration import (
    OrchestrateData,
    OrchestrateRequestPayload,
    OrchestrateResponse,
    PipelineStageResult,
)
from app.schemas.questions import GenerateQuestionsRequest
from app.services.analysis_service import analyze_project_requirements
from app.services.brief_repository import create_or_update_by_request_id
from app.services.brief_service import generate_project_brief
from app.services.fallback_analyzer import (
    run_rule_based_analysis,
    run_rule_based_brief,
    run_rule_based_questions,
)
from app.services.question_service import generate_clarification_questions
from app.services.request_service import receive_project_request


def _elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 2)


def run_complete_workflow(payload: OrchestrateRequestPayload) -> OrchestrateResponse:
    """Execute the full end-to-end pipeline in a single orchestrated call."""
    pipeline_start = time.perf_counter()
    stages: List[PipelineStageResult] = []
    mode = payload.mode

    # Stage 1: Request Intake (Module 4)
    t0 = time.perf_counter()
    intake = receive_project_request(payload.project_request)
    original_request = intake.data.original_request
    request_id = intake.data.request_id
    stages.append(
        PipelineStageResult(
            stage="request_intake",
            status="completed",
            duration_ms=_elapsed_ms(t0),
        )
    )

    # Stage 2: Requirement Analysis & Evidence Verification (Module 5)
    t0 = time.perf_counter()
    if mode == "rule_based":
        analysis_response = run_rule_based_analysis(original_request)
    else:
        analysis_response = analyze_project_requirements(original_request)
    analysis_data = analysis_response.data.model_copy(
        update={
            "request_id": request_id,
            "original_request": original_request,
        }
    )
    stages.append(
        PipelineStageResult(
            stage="requirement_analysis",
            status="completed",
            duration_ms=_elapsed_ms(t0),
        )
    )

    # Stage 3: Clarification Question Generation (Module 6)
    t0 = time.perf_counter()
    questions_payload = GenerateQuestionsRequest(
        original_request=original_request,
        analysis=analysis_data,
    )
    if mode == "rule_based":
        questions_response = run_rule_based_questions(request_id, questions_payload)
    else:
        questions_response = generate_clarification_questions(
            request_id, questions_payload
        )
    questions_data = questions_response.data
    stages.append(
        PipelineStageResult(
            stage="clarification_questions",
            status="completed",
            duration_ms=_elapsed_ms(t0),
        )
    )

    # Stage 4: Structured Project Brief Generation (Module 7)
    t0 = time.perf_counter()
    brief_payload = GenerateBriefRequest(
        original_request=original_request,
        project_title=payload.project_title.strip(),
        analysis=analysis_data,
        clarification_questions=questions_data.questions,
    )
    if mode == "rule_based":
        brief_response = run_rule_based_brief(request_id, brief_payload)
    else:
        brief_response = generate_project_brief(request_id, brief_payload)
    brief_data = brief_response.data
    stages.append(
        PipelineStageResult(
            stage="project_brief_generation",
            status="completed",
            duration_ms=_elapsed_ms(t0),
        )
    )

    # Stage 5: Optional SQLite Persistence (Module 9)
    saved_brief_id = None
    t0 = time.perf_counter()
    if payload.save_to_history:
        saved_record, _ = create_or_update_by_request_id(
            SaveBriefPayload(
                brief=brief_data,
                user_modified=False,
                generation_status="completed",
            )
        )
        saved_brief_id = saved_record.id
        stages.append(
            PipelineStageResult(
                stage="persist_brief",
                status="completed",
                duration_ms=_elapsed_ms(t0),
            )
        )
    else:
        stages.append(
            PipelineStageResult(
                stage="persist_brief",
                status="skipped",
                duration_ms=_elapsed_ms(t0),
            )
        )

    total_ms = _elapsed_ms(pipeline_start)
    message = (
        "Complete workflow executed successfully using rule-based fallback mode."
        if mode == "rule_based"
        else "Complete workflow executed successfully."
    )

    return OrchestrateResponse(
        success=True,
        message=message,
        data=OrchestrateData(
            request_id=request_id,
            mode=mode,
            original_request=original_request,
            analysis=analysis_data,
            questions=questions_data,
            brief=brief_data,
            saved_brief_id=saved_brief_id,
            stages=stages,
            total_duration_ms=total_ms,
        ),
    )
