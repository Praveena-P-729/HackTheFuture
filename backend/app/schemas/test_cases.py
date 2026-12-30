"""Pydantic schemas for Module 18: Requirement-to-Test Case Generator."""

from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, StrictStr, field_validator


class TestCaseType(str, Enum):
    """Supported test scenario categories."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    BOUNDARY = "boundary"
    EDGE = "edge"
    PERMISSION = "permission"


class TestCasePriority(str, Enum):
    """Supported test case priority levels."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ReviewStatus(str, Enum):
    """Review lifecycle statuses for generated and edited test cases."""

    DRAFT = "Draft"
    REVIEWED = "Reviewed"
    APPROVED = "Approved"
    NEEDS_UPDATE = "Needs Update"


class ExecutionStatus(str, Enum):
    """Manual/automated test execution tracking statuses."""

    NOT_RUN = "Not Run"
    PASSED = "Passed"
    FAILED = "Failed"
    BLOCKED = "Blocked"


class GeneratedTestCaseItem(BaseModel):
    """Strict schema validated on every AI- or rule-generated test case before saving."""

    title: str = Field(..., min_length=3, max_length=200)
    linked_requirement_id: str = Field(..., min_length=1)
    linked_requirement_title: str = Field(default="")
    linked_user_story: str = Field(default="")
    linked_criterion_id: str = Field(default="")
    linked_criterion_text: str = Field(default="")
    case_type: TestCaseType = Field(default=TestCaseType.POSITIVE)
    priority: TestCasePriority = Field(default=TestCasePriority.MEDIUM)
    preconditions: str = Field(default="")
    test_data: str = Field(default="")
    steps: List[str] = Field(..., min_length=1)
    expected_result: str = Field(..., min_length=3)
    notes: str = Field(default="")

    @field_validator("steps")
    @classmethod
    def validate_steps(cls, value: List[str]) -> List[str]:
        cleaned = [str(step).strip() for step in value if str(step).strip()]
        if not cleaned:
            raise ValueError("Test case must include at least one non-empty step.")
        return cleaned


class GeneratedOpenQuestion(BaseModel):
    """Open question flagged when requirement details are missing or ambiguous."""

    linked_requirement_id: str = Field(default="")
    linked_requirement_title: str = Field(default="")
    question: str = Field(..., min_length=5)
    reason: str = Field(default="")


class AITestCaseBatchPayload(BaseModel):
    """Strict JSON schema validated on AI provider responses."""

    test_cases: List[GeneratedTestCaseItem] = Field(default_factory=list)
    open_questions: List[GeneratedOpenQuestion] = Field(default_factory=list)


class GenerateTestCasesRequest(BaseModel):
    """Request payload for generating test cases for one, selected, or all eligible requirements."""

    requirement_ids: Optional[List[str]] = Field(
        default=None,
        description="Specific requirement IDs to generate for. Omit or leave empty for all eligible.",
    )
    mode: Literal["ai", "rule_based"] = Field(
        default="ai",
        description="Generation engine: 'ai' (default) or explicit 'rule_based' fallback.",
    )
    regenerate: bool = Field(
        default=False,
        description="When true, propose updates for existing matching cases instead of skipping them.",
    )


class SkippedRequirementItem(BaseModel):
    """Explains why a requirement was excluded from test case generation."""

    requirement_id: str
    title: str
    reason: str


class TestCaseRecord(BaseModel):
    """Complete persisted test case record returned by the API."""

    id: str
    brief_id: str
    test_case_code: str
    title: str
    linked_requirement_id: str
    linked_requirement_title: str
    linked_user_story: str
    linked_criterion_id: str
    linked_criterion_text: str
    source_brief_version: int
    case_type: TestCaseType
    priority: TestCasePriority
    preconditions: str
    test_data: str
    steps: List[str]
    expected_result: str
    review_status: ReviewStatus
    execution_status: ExecutionStatus
    notes: str
    is_manual_edit: bool
    is_stale_reason: str
    created_at: str
    updated_at: str


class OpenQuestionRecord(BaseModel):
    """Persisted open question record."""

    id: str
    brief_id: str
    linked_requirement_id: str
    linked_requirement_title: str
    question: str
    reason: str
    created_at: str


class ProposalRecord(BaseModel):
    """Proposed update generated during regeneration that awaits user accept/reject."""

    id: str
    brief_id: str
    target_test_case_id: str
    target_test_case_code: str = ""
    current_title: str = ""
    proposed_payload: GeneratedTestCaseItem
    reason: str
    status: Literal["pending", "accepted", "rejected"]
    created_at: str
    resolved_at: str


class CreateTestCasePayload(BaseModel):
    """Manual creation payload for a test case."""

    title: StrictStr = Field(..., min_length=3, max_length=200)
    linked_requirement_id: str = Field(default="")
    linked_requirement_title: str = Field(default="")
    linked_user_story: str = Field(default="")
    linked_criterion_id: str = Field(default="")
    linked_criterion_text: str = Field(default="")
    case_type: TestCaseType = Field(default=TestCaseType.POSITIVE)
    priority: TestCasePriority = Field(default=TestCasePriority.MEDIUM)
    preconditions: str = Field(default="")
    test_data: str = Field(default="")
    steps: List[str] = Field(..., min_length=1)
    expected_result: StrictStr = Field(..., min_length=3)
    notes: str = Field(default="")

    @field_validator("steps")
    @classmethod
    def validate_steps(cls, value: List[str]) -> List[str]:
        cleaned = [str(step).strip() for step in value if str(step).strip()]
        if not cleaned:
            raise ValueError("Test case must include at least one non-empty step.")
        return cleaned


class UpdateTestCasePayload(BaseModel):
    """Update payload for editing a test case (marks manual edit automatically)."""

    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    linked_requirement_id: Optional[str] = None
    linked_requirement_title: Optional[str] = None
    linked_user_story: Optional[str] = None
    linked_criterion_id: Optional[str] = None
    linked_criterion_text: Optional[str] = None
    case_type: Optional[TestCaseType] = None
    priority: Optional[TestCasePriority] = None
    preconditions: Optional[str] = None
    test_data: Optional[str] = None
    steps: Optional[List[str]] = None
    expected_result: Optional[str] = Field(default=None, min_length=3)
    review_status: Optional[ReviewStatus] = None
    execution_status: Optional[ExecutionStatus] = None
    notes: Optional[str] = None

    @field_validator("steps")
    @classmethod
    def validate_steps(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return None
        cleaned = [str(step).strip() for step in value if str(step).strip()]
        if not cleaned:
            raise ValueError("Test case must include at least one non-empty step.")
        return cleaned


class BulkReviewPayload(BaseModel):
    """Bulk update review status across selected test cases."""

    test_case_ids: List[str] = Field(..., min_length=1)
    review_status: Literal["Reviewed", "Approved", "Draft", "Needs Update"]


class ProposalDecisionPayload(BaseModel):
    """Accept or reject a pending regeneration proposal."""

    decision: Literal["accept", "reject"]


class EligibleRequirementItem(BaseModel):
    """Requirement item shown in the generator selection list."""

    id: str
    title: str
    description: str
    status: str
    eligible: bool
    skip_reason: str = ""
    matching_criteria_count: int = 0


class GenerateTestCasesResultData(BaseModel):
    """Result payload returned after running test case generation."""

    brief_id: str
    source_brief_version: int
    created_count: int
    skipped_duplicate_count: int
    proposed_changes_count: int
    created_test_cases: List[TestCaseRecord] = Field(default_factory=list)
    proposals: List[ProposalRecord] = Field(default_factory=list)
    skipped_requirements: List[SkippedRequirementItem] = Field(default_factory=list)
    open_questions: List[OpenQuestionRecord] = Field(default_factory=list)
    partial_failures: List[str] = Field(default_factory=list)


class GenerateTestCasesResponse(BaseModel):
    success: bool = True
    message: str
    data: GenerateTestCasesResultData


class TestCaseListResponse(BaseModel):
    success: bool = True
    message: str
    data: List[TestCaseRecord]


class TestCaseDetailResponse(BaseModel):
    success: bool = True
    message: str
    data: TestCaseRecord


class CriterionCoverageItem(BaseModel):
    criterion_id: str
    criterion_title: str
    criterion_description: str
    test_case_count: int
    covered: bool
    test_case_codes: List[str] = Field(default_factory=list)


class TraceabilityCriterionNode(BaseModel):
    criterion_id: str
    criterion_title: str
    criterion_description: str
    test_cases: List[TestCaseRecord] = Field(default_factory=list)


class TraceabilityRequirementNode(BaseModel):
    requirement_id: str
    requirement_title: str
    status: str
    eligible: bool
    skip_reason: str = ""
    criteria: List[TraceabilityCriterionNode] = Field(default_factory=list)
    direct_test_cases: List[TestCaseRecord] = Field(default_factory=list)


class CoverageSummaryData(BaseModel):
    brief_id: str
    brief_version: int
    total_requirements: int
    eligible_requirements: int
    total_criteria: int
    covered_criteria: int
    uncovered_criteria: int
    coverage_percent: float
    total_test_cases: int
    by_review_status: dict
    by_execution_status: dict
    by_type: dict
    by_priority: dict
    criteria_breakdown: List[CriterionCoverageItem] = Field(default_factory=list)
    unlinked_test_cases: int = 0


class CoverageSummaryResponse(BaseModel):
    success: bool = True
    message: str
    data: CoverageSummaryData


class TraceabilityResponse(BaseModel):
    success: bool = True
    message: str
    data: List[TraceabilityRequirementNode]


class WorkspaceMetaData(BaseModel):
    brief_id: str
    project_title: str
    brief_version: int
    requirements: List[EligibleRequirementItem] = Field(default_factory=list)
    open_questions: List[OpenQuestionRecord] = Field(default_factory=list)
    pending_proposals: List[ProposalRecord] = Field(default_factory=list)


class WorkspaceMetaResponse(BaseModel):
    success: bool = True
    message: str
    data: WorkspaceMetaData


class BulkReviewResponse(BaseModel):
    success: bool = True
    message: str
    updated_count: int


class ProposalDecisionResponse(BaseModel):
    success: bool = True
    message: str
    data: ProposalRecord
