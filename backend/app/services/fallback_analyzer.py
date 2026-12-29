"""Deterministic, evidence-verified rule-based fallback engine.

Used ONLY when the user explicitly opts into rule-based mode (e.g., when no
external AI_API_KEY is configured). Never fabricates deadlines, budgets,
features, responsibilities, or acceptance criteria. Every item classified as
``confirmed`` quotes an exact verbatim substring from the original request.
"""

import re
import uuid
from typing import List, Set, Tuple

from app.schemas.analysis import (
    AnalyzeAIData,
    AnalyzeAIResponse,
    ExtractedRequirement,
    MissingInformation,
    VagueStatement,
)
from app.schemas.brief import (
    BriefBudget,
    BriefItem,
    BriefItemStatus,
    BriefSections,
    BriefTimeline,
    ContentSource,
    GenerateBriefRequest,
    GenerateBriefResponse,
    ProjectBriefData,
    ProjectTitleField,
)
from app.schemas.questions import (
    ClarificationQuestion,
    GenerateQuestionsData,
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
    QuestionPriority,
    QuestionSourceType,
)
from app.services.analysis_service import _verify_evidence
from app.services.brief_service import _deduplicate_questions, _verify_brief_items
from app.services.question_service import _deduplicate_and_number

# (regex pattern, title, category, description)
_FEATURE_PATTERNS: List[Tuple[str, str, str, str]] = [
    (
        r"\b(e-?commerce(?:\s+(?:website|store|site|platform))?|online\s+store)\b",
        "E-Commerce Storefront",
        "Project Type",
        "Client explicitly requested an online store / e-commerce experience.",
    ),
    (
        r"\b((?:web\s+)?portal|(?:business\s+)?website|landing\s+page|web\s+app(?:lication)?|mobile\s+app(?:lication)?|dashboard)\b",
        "Core Application / Platform",
        "Project Type",
        "Primary software deliverable explicitly mentioned by the client.",
    ),
    (
        r"\b(user\s+login|login|sign[\s-]?in|authentication|register|sign[\s-]?up|accounts?)\b",
        "User Authentication",
        "Functional Requirements",
        "Users need to authenticate or access accounts.",
    ),
    (
        r"\b(book(?:ing)?\s+appointments?|appointment\s+booking|booking\s+system|schedule\s+appointments?|reservations?)\b",
        "Appointment / Booking Feature",
        "Functional Requirements",
        "Users must be able to book appointments or reservations.",
    ),
    (
        r"\b(daily\s+schedule|view\s+(?:their\s+)?schedules?|calendar)\b",
        "Schedule / Calendar View",
        "Functional Requirements",
        "Users need a schedule or calendar view.",
    ),
    (
        r"\b(product\s+listings?|product\s+catalog(?:ue)?|shopping\s+cart|checkout)\b",
        "Product Catalog / Checkout",
        "Functional Requirements",
        "Product listing, catalog, or checkout capability requested.",
    ),
    (
        r"\b(payment\s+integration|online\s+payments?|payments?|stripe|paypal|billing)\b",
        "Payment Integration",
        "Integrations",
        "Online payment processing was explicitly requested.",
    ),
    (
        r"\b(admin\s+dashboard|admin\s+panel|administrator|back[\s-]?office)\b",
        "Admin Dashboard",
        "User Roles",
        "Administrative interface requested for managing the system.",
    ),
    (
        r"\b(send\s+reminders?|email\s+reminders?|sms\s+reminders?|notifications?|alerts?)\b",
        "Reminders / Notifications",
        "Integrations",
        "Automated reminders or notifications were mentioned.",
    ),
    (
        r"\b(upload\s+reports?|file\s+uploads?|documents?|export|pdf|csv)\b",
        "Document / Report Handling",
        "Functional Requirements",
        "Uploading, managing, or exporting reports/files requested.",
    ),
    (
        r"\b(search|filter(?:ing)?|sorting|analytics|reporting)\b",
        "Search / Reporting",
        "Functional Requirements",
        "Search, filtering, or reporting functionality requested.",
    ),
    (
        r"\b(mobile|responsive)\b",
        "Mobile Support",
        "Design Requirements",
        "Mobile usability or responsive behaviour was mentioned.",
    ),
    (
        r"\b(patient|doctor|staff|customer|client|admin)\b",
        "Explicit User Role Mentioned",
        "User Roles",
        "A specific user role was named in the request.",
    ),
]

_VAGUE_PATTERNS: List[Tuple[str, str, str, str]] = [
    (
        r"\bmodern\b",
        "“Modern” is subjective and does not specify visual style or layout.",
        "Preferred visual style, branding guidelines, and 2–3 reference sites.",
        "Ask the client for examples of websites or apps they consider modern.",
    ),
    (
        r"\b(fast|quickly|asap|soon|urgent(?:ly)?|right\s+away)\b",
        "No measurable performance target or calendar deadline is given.",
        "Specific launch date, milestones, and/or response-time expectations.",
        "Confirm whether “fast” refers to page speed, delivery schedule, or both.",
    ),
    (
        r"\b(easy\s+to\s+use|user[\s-]?friendly|simple|clean|nice|professional)\b",
        "Subjective usability/design term without concrete acceptance criteria.",
        "Specific UX flows, accessibility targets, or design references.",
        "Ask what actions must be simplest for end users.",
    ),
    (
        r"\bscalable\b",
        "Expected traffic, data volume, and growth horizon are unspecified.",
        "Estimated concurrent users, records, and growth expectations.",
        "Quantify expected usage at launch and in 12 months.",
    ),
    (
        r"\b(next\s+month|next\s+week|this\s+quarter|sometime\s+soon)\b",
        "Relative timeframe is ambiguous without an exact calendar date.",
        "Confirmed start date and target go-live date.",
        "Convert relative timelines into agreed calendar dates.",
    ),
]

_CONTRADICTION_RULES: List[Tuple[str, str, str, str]] = [
    (
        r"\bno\s+login\b|\bwithout\s+login\b",
        r"\buser\s+login\b|\bauthentication\b|\baccounts?\b",
        "Conflicting Authentication Requirements",
        "Request mentions both avoiding login and requiring login/accounts.",
    ),
    (
        r"\bfree\s+(?:app|site|service|platform|for\s+everyone)\b",
        r"\bpayment\s+integration\b|\bsubscription\b|\bpaid\b|\bcheckout\b",
        "Conflicting Monetisation / Payment Scope",
        "Request mentions both a free offering and payment/subscription functionality.",
    ),
    (
        r"\b(very\s+simple|minimal|basic)\b",
        r"\b(enterprise|all-in-one|complex|full-featured)\b",
        "Conflicting Complexity Scope",
        "Request describes the product as both simple/minimal and complex/enterprise.",
    ),
]

_MISSING_CHECKS: List[Tuple[str, str, str, str]] = [
    (
        "Target Audience",
        r"\b(patient|doctor|student|customer|staff|employee|b2b|b2c|audience|users?)\b",
        "Target audience and user personas are not clearly defined.",
        "Determines UX flows, onboarding, and accessibility requirements.",
    ),
    (
        "Deadline / Timeline",
        r"\b\d{4}-\d{2}-\d{2}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}\b|\bby\s+\w+\s+\d{1,2}\b",
        "Exact launch deadline and project milestones are not specified.",
        "Essential for scheduling, phasing, and staffing estimates.",
    ),
    (
        "Budget",
        r"(\$\s?\d|€\s?\d|£\s?\d|₹\s?\d|\busd\b|\binr\b|\bbudget\b)",
        "Budget or cost range is not specified.",
        "Determines feasible scope, hosting tier, and integration choices.",
    ),
    (
        "Preferred Technologies",
        r"\b(react|vue|angular|next\.?js|fastapi|django|flask|node\.?js|python|wordpress|shopify|postgres|sqlite|mysql|aws|azure|gcp)\b",
        "Preferred technologies, frameworks, or hosting platforms are not stated.",
        "Impacts architecture, maintenance cost, and team skill alignment.",
    ),
    (
        "Content & Asset Responsibilities",
        r"\b(content|copywriting|logo|brand\s+assets?|images?\s+provided|we\s+will\s+provide)\b",
        "It is unclear who will provide copy, images, and brand assets.",
        "Missing content is a common cause of launch delays.",
    ),
    (
        "Design References",
        r"\b(figma|wireframe|mockup|reference\s+site|brand\s+guide|style\s+guide)\b",
        "No design mockups, brand guidelines, or reference links were provided.",
        "Prevents rework during UI design and review cycles.",
    ),
    (
        "Acceptance Criteria",
        r"\b(acceptance\s+criteria|success\s+metric|kpi|must\s+pass|within\s+\d+\s*(?:sec|second|ms|min))\b",
        "Objective acceptance criteria for sign-off are not specified.",
        "Prevents ambiguity when verifying project completion.",
    ),
    (
        "Maintenance & Support",
        r"\b(maintenance|support|sla|hosting\s+after|ongoing\s+updates?)\b",
        "Post-launch maintenance, hosting ownership, and support expectations are omitted.",
        "Clarifies ongoing costs and operational responsibilities.",
    ),
]


def _detect_project_type(text: str) -> str:
    lower = text.lower()
    if re.search(r"e-?commerce|online\s+store|shopping\s+cart", lower):
        return "E-commerce Web Application"
    if re.search(r"mobile\s+app|ios|android", lower):
        return "Mobile Application"
    if re.search(r"portal|dashboard", lower):
        return "Web Portal / Application"
    if re.search(r"landing\s+page", lower):
        return "Landing Page"
    if re.search(r"website|site", lower):
        return "Website"
    return "Software Project (To be confirmed)"


def _derive_title(text: str, project_type: str) -> str:
    if project_type and "To be confirmed" not in project_type:
        return project_type
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    snippet = " ".join(words[:6]).rstrip(".,;:")
    return snippet[:60] if snippet else "Untitled Project Brief"


def run_rule_based_analysis(original_request: str) -> AnalyzeAIResponse:
    """Perform deterministic, evidence-verified analysis without an external LLM."""
    text = original_request.strip()
    requirements: List[ExtractedRequirement] = []
    seen_titles: Set[str] = set()

    for pattern, title, category, description in _FEATURE_PATTERNS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match and title not in seen_titles:
            seen_titles.add(title)
            requirements.append(
                ExtractedRequirement(
                    title=title,
                    category=category,
                    description=description,
                    status="confirmed",
                    evidence=match.group(0),
                    confidence=0.85,
                )
            )

    # Check for explicit budget/date mentions
    budget_match = re.search(
        r"(?:\$\s?[\d,]+(?:\.\d{2})?|€\s?[\d,]+|£\s?[\d,]+|₹\s?[\d,]+|\bbudget\s+(?:of|is)\s+[^\.,;]+)",
        text,
        flags=re.IGNORECASE,
    )
    if budget_match:
        requirements.append(
            ExtractedRequirement(
                title="Budget Stated",
                category="Budget",
                description="Budget constraint explicitly stated in the request.",
                status="confirmed",
                evidence=budget_match.group(0),
                confidence=0.92,
            )
        )

    date_match = re.search(
        r"\b(?:\d{4}-\d{2}-\d{2}|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:,\s*\d{4})?)\b",
        text,
        flags=re.IGNORECASE,
    )
    if date_match:
        requirements.append(
            ExtractedRequirement(
                title="Target Date Mentioned",
                category="Timeline and Deadline",
                description="A calendar date was explicitly referenced in the request.",
                status="confirmed",
                evidence=date_match.group(0),
                confidence=0.9,
            )
        )

    # Detect contradictions and mark them strictly as unclear
    for pat_a, pat_b, title, description in _CONTRADICTION_RULES:
        ma = re.search(pat_a, text, flags=re.IGNORECASE)
        mb = re.search(pat_b, text, flags=re.IGNORECASE)
        if ma and mb:
            requirements.append(
                ExtractedRequirement(
                    title=title,
                    category="Constraints",
                    description=description,
                    status="unclear",
                    evidence=f"{ma.group(0)}",
                    confidence=0.9,
                )
            )

    # Detect vague expressions
    vague_statements: List[VagueStatement] = []
    seen_phrases: Set[str] = set()
    for pattern, reason, needed, suggestion in _VAGUE_PATTERNS:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            phrase = match.group(0)
            key = phrase.lower()
            if key in seen_phrases:
                continue
            seen_phrases.add(key)
            vague_statements.append(
                VagueStatement(
                    phrase=phrase,
                    reason=reason,
                    clarification_needed=needed,
                    suggested_clarification=suggestion,
                )
            )

    # Detect missing planning information
    missing_information: List[MissingInformation] = []
    for category, pattern, description, why in _MISSING_CHECKS:
        if not re.search(pattern, text, flags=re.IGNORECASE):
            missing_information.append(
                MissingInformation(
                    category=category,
                    description=description,
                    why_it_matters=why,
                    status="to_be_confirmed",
                )
            )

    verified_requirements = _verify_evidence(requirements, text)
    project_type = _detect_project_type(text)

    data = AnalyzeAIData(
        request_id=str(uuid.uuid4()),
        original_request=text,
        project_overview=(
            f"Rule-based analysis of the submitted request ({project_type}). "
            f"Found {sum(1 for r in verified_requirements if r.status == 'confirmed')} confirmed, "
            f"{sum(1 for r in verified_requirements if r.status == 'unclear')} unclear item(s), "
            f"and {len(missing_information)} missing detail(s) marked To be confirmed. "
            "Configure AI_API_KEY for full AI-powered analysis."
        ),
        project_type=project_type,
        requirements=verified_requirements,
        vague_statements=vague_statements,
        missing_information=missing_information,
    )

    return AnalyzeAIResponse(
        success=True,
        message="Project request analyzed using rule-based fallback mode",
        data=data,
    )


def run_rule_based_questions(
    request_id: str,
    payload: GenerateQuestionsRequest,
) -> GenerateQuestionsResponse:
    """Generate prioritised clarification questions strictly from analysis gaps."""
    analysis = payload.analysis
    questions: List[ClarificationQuestion] = []

    high_categories = {
        "Deadline / Timeline",
        "Budget",
        "Acceptance Criteria",
        "Target Audience",
    }

    for missing in analysis.missing_information:
        priority = (
            QuestionPriority.HIGH
            if missing.category in high_categories
            else QuestionPriority.MEDIUM
        )
        questions.append(
            ClarificationQuestion(
                question_id="Q000",
                question=f"Can you confirm the details for {missing.category.lower()}? ({missing.description})",
                category=missing.category,
                priority=priority,
                reason=missing.why_it_matters or "Required for accurate scope and planning.",
                related_issue=missing.category,
                source_type=QuestionSourceType.MISSING_INFORMATION,
                source_reference=missing.category,
            )
        )

    for vague in analysis.vague_statements:
        questions.append(
            ClarificationQuestion(
                question_id="Q000",
                question=(
                    f'You mentioned "{vague.phrase}". Could you clarify: '
                    f"{vague.clarification_needed}"
                ),
                category="Project Scope",
                priority=QuestionPriority.MEDIUM,
                reason=vague.reason,
                related_issue=vague.phrase,
                source_type=QuestionSourceType.VAGUE_STATEMENT,
                source_reference=vague.phrase,
            )
        )

    for req in analysis.requirements:
        if req.status == "unclear":
            questions.append(
                ClarificationQuestion(
                    question_id="Q000",
                    question=f"Please clarify the requirement '{req.title}': {req.description}",
                    category=req.category,
                    priority=QuestionPriority.HIGH,
                    reason="Conflicting or ambiguous requirement must be resolved before build.",
                    related_issue=req.title,
                    source_type=QuestionSourceType.UNCLEAR_REQUIREMENT,
                    source_reference=req.evidence or req.title,
                )
            )

    final_questions = _deduplicate_and_number(questions)

    return GenerateQuestionsResponse(
        success=True,
        message="Clarification questions generated using rule-based fallback mode",
        data=GenerateQuestionsData(
            request_id=request_id,
            total_questions=len(final_questions),
            questions=final_questions,
        ),
    )


def run_rule_based_brief(
    request_id: str,
    payload: GenerateBriefRequest,
) -> GenerateBriefResponse:
    """Build a structured, evidence-verified project brief without an external LLM."""
    text = payload.original_request.strip()
    analysis = payload.analysis

    confirmed: List[BriefItem] = []
    unclear: List[BriefItem] = []
    missing_items: List[BriefItem] = []
    functional: List[BriefItem] = []
    design: List[BriefItem] = []
    roles: List[BriefItem] = []
    deliverables: List[BriefItem] = []
    constraints: List[BriefItem] = []

    for idx, req in enumerate(analysis.requirements, start=1):
        status = (
            BriefItemStatus.CONFIRMED
            if req.status == "confirmed"
            else BriefItemStatus.UNCLEAR
            if req.status == "unclear"
            else BriefItemStatus.TO_BE_CONFIRMED
        )
        item = BriefItem(
            id=f"rb-{idx}",
            title=req.title,
            description=req.description,
            status=status,
            evidence=req.evidence,
            source=ContentSource.CLIENT_PROVIDED,
        )
        if status == BriefItemStatus.CONFIRMED:
            confirmed.append(item)
            if req.category in ("Project Type", "Functional Requirements", "Integrations"):
                deliverables.append(item.model_copy(update={"id": f"deliv-{idx}"}))
        elif status == BriefItemStatus.UNCLEAR:
            unclear.append(item)
            constraints.append(item.model_copy(update={"id": f"const-{idx}"}))

        if req.category == "Functional Requirements":
            functional.append(item.model_copy(update={"id": f"func-{idx}"}))
        elif req.category == "Design Requirements":
            design.append(item.model_copy(update={"id": f"design-{idx}"}))
        elif req.category == "User Roles":
            roles.append(item.model_copy(update={"id": f"role-{idx}"}))

    for idx, miss in enumerate(analysis.missing_information, start=1):
        missing_items.append(
            BriefItem(
                id=f"miss-{idx}",
                title=miss.category,
                description=miss.description,
                status=BriefItemStatus.TO_BE_CONFIRMED,
                note=miss.why_it_matters,
                source=ContentSource.AI_SUGGESTED,
            )
        )

    title_val = payload.project_title.strip() or _derive_title(text, analysis.project_type)
    title_source = (
        ContentSource.CLIENT_PROVIDED
        if payload.project_title.strip()
        else ContentSource.AI_SUGGESTED
    )

    sections = BriefSections(
        confirmed_requirements=_verify_brief_items(confirmed, "req-c", text),
        unclear_requirements=_verify_brief_items(unclear, "req-u", text),
        missing_requirements=missing_items,
        functional_requirements=_verify_brief_items(functional, "func", text),
        non_functional_requirements=[],
        design_requirements=_verify_brief_items(design, "design", text),
        technical_requirements=[],
        user_roles=_verify_brief_items(roles, "role", text),
        timeline=BriefTimeline(),
        budget=BriefBudget(),
        deliverables=_verify_brief_items(deliverables, "deliv", text),
        constraints=_verify_brief_items(constraints, "const", text),
        acceptance_criteria=[],
        clarification_questions=_deduplicate_questions(payload.clarification_questions),
    )

    brief_data = ProjectBriefData(
        request_id=request_id,
        original_request=text,
        project_title=ProjectTitleField(value=title_val, source=title_source),
        project_type=analysis.project_type,
        project_overview=analysis.project_overview,
        main_objective="To be confirmed with the client based on the stated requirements.",
        intended_outcome="To be confirmed",
        sections=sections,
        generation_status="completed",
    )

    return GenerateBriefResponse(
        success=True,
        message="Project brief generated using rule-based fallback mode",
        data=brief_data,
    )
