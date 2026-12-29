"""Business logic for deduplicating and formatting clarification questions."""

from typing import List, Set

from app.ai.question_generator import generate_questions_with_ai
from app.schemas.questions import (
    ClarificationQuestion,
    GenerateQuestionsData,
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
)

MAX_QUESTIONS = 15


def _deduplicate_and_number(
    questions: List[ClarificationQuestion],
) -> List[ClarificationQuestion]:
    """Remove duplicate questions and assign clean sequential Q001..Q00N IDs."""
    seen: Set[str] = set()
    cleaned: List[ClarificationQuestion] = []

    for item in questions:
        normalized = " ".join(item.question.lower().split())
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        next_index = len(cleaned) + 1
        cleaned.append(
            item.model_copy(update={"question_id": f"Q{next_index:03d}"})
        )
        if len(cleaned) >= MAX_QUESTIONS:
            break

    return cleaned


def generate_clarification_questions(
    request_id: str,
    payload: GenerateQuestionsRequest,
) -> GenerateQuestionsResponse:
    """Generate, validate, and deduplicate client clarification questions."""
    ai_payload = generate_questions_with_ai(
        original_request=payload.original_request,
        analysis=payload.analysis,
    )
    final_questions = _deduplicate_and_number(ai_payload.questions)

    return GenerateQuestionsResponse(
        success=True,
        message="Clarification questions generated successfully",
        data=GenerateQuestionsData(
            request_id=request_id,
            total_questions=len(final_questions),
            questions=final_questions,
        ),
    )
