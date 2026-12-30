"""SQLite repository layer for Module 18 test cases, open questions, and proposals."""

import csv
import hashlib
import io
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from app.db import get_connection
from app.schemas.test_cases import (
    BulkReviewPayload,
    CreateTestCasePayload,
    ExecutionStatus,
    GeneratedOpenQuestion,
    GeneratedTestCaseItem,
    OpenQuestionRecord,
    ProposalRecord,
    ReviewStatus,
    TestCasePriority,
    TestCaseRecord,
    TestCaseType,
    UpdateTestCasePayload,
)

# Characters that trigger spreadsheet formula evaluation in Excel/Sheets/Calc.
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def compute_fingerprint(
    req_id: str,
    crit_id: str,
    case_type: str,
    title: str,
) -> str:
    """Stable deduplication fingerprint for a generated test case."""
    normalized = "|".join(
        [
            req_id.strip().lower(),
            crit_id.strip().lower(),
            case_type.strip().lower(),
            " ".join(title.strip().lower().split()),
        ]
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def compute_source_hash(text: str) -> str:
    """Hash of linked requirement/criterion content used to detect upstream changes."""
    normalized = " ".join((text or "").strip().lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def sanitize_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula injection while preserving readable text."""
    text = "" if value is None else str(value)
    if text and text.startswith(_FORMULA_PREFIXES):
        return "'" + text
    return text


def _next_test_case_code(conn, brief_id: str) -> str:
    """Allocate a strictly monotonic, never-reused test case code (e.g. TC-001)."""
    row = conn.execute(
        "SELECT last_seq FROM test_case_counters WHERE brief_id = ?",
        (brief_id,),
    ).fetchone()
    if row is None:
        next_seq = 1
        conn.execute(
            "INSERT INTO test_case_counters (brief_id, last_seq) VALUES (?, ?)",
            (brief_id, next_seq),
        )
    else:
        next_seq = int(row["last_seq"]) + 1
        conn.execute(
            "UPDATE test_case_counters SET last_seq = ? WHERE brief_id = ?",
            (next_seq, brief_id),
        )
    return f"TC-{next_seq:03d}"


def _row_to_record(row) -> TestCaseRecord:
    raw_steps = row["steps"]
    try:
        steps = json.loads(raw_steps) if isinstance(raw_steps, str) else list(raw_steps)
    except (json.JSONDecodeError, TypeError):
        steps = []
    return TestCaseRecord(
        id=row["id"],
        brief_id=row["brief_id"],
        test_case_code=row["test_case_code"],
        title=row["title"],
        linked_requirement_id=row["linked_requirement_id"],
        linked_requirement_title=row["linked_requirement_title"],
        linked_user_story=row["linked_user_story"],
        linked_criterion_id=row["linked_criterion_id"],
        linked_criterion_text=row["linked_criterion_text"],
        source_brief_version=int(row["source_brief_version"]),
        case_type=TestCaseType(row["case_type"]),
        priority=TestCasePriority(row["priority"]),
        preconditions=row["preconditions"],
        test_data=row["test_data"],
        steps=[str(s) for s in steps],
        expected_result=row["expected_result"],
        review_status=ReviewStatus(row["review_status"]),
        execution_status=ExecutionStatus(row["execution_status"]),
        notes=row["notes"],
        is_manual_edit=bool(row["is_manual_edit"]),
        is_stale_reason=row["is_stale_reason"] or "",
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_open_question(row) -> OpenQuestionRecord:
    return OpenQuestionRecord(
        id=row["id"],
        brief_id=row["brief_id"],
        linked_requirement_id=row["linked_requirement_id"],
        linked_requirement_title=row["linked_requirement_title"],
        question=row["question"],
        reason=row["reason"],
        created_at=row["created_at"],
    )


def _row_to_proposal(row) -> ProposalRecord:
    payload = GeneratedTestCaseItem.model_validate(json.loads(row["proposed_payload"]))
    return ProposalRecord(
        id=row["id"],
        brief_id=row["brief_id"],
        target_test_case_id=row["target_test_case_id"],
        target_test_case_code=row["target_test_case_code"] if "target_test_case_code" in row.keys() else "",
        current_title=row["current_title"] if "current_title" in row.keys() else "",
        proposed_payload=payload,
        reason=row["reason"],
        status=row["status"],
        created_at=row["created_at"],
        resolved_at=row["resolved_at"] or "",
    )


def list_test_cases(
    brief_id: str,
    search: str = "",
    requirement_id: str = "",
    case_type: str = "",
    priority: str = "",
    review_status: str = "",
    execution_status: str = "",
) -> List[TestCaseRecord]:
    """List test cases for a brief with optional search and multi-facet filtering."""
    clauses = ["brief_id = ?"]
    params: List[object] = [brief_id]

    q = (search or "").strip().lower()
    if q:
        like = f"%{q}%"
        clauses.append(
            "(LOWER(test_case_code) LIKE ? OR LOWER(title) LIKE ? "
            "OR LOWER(linked_requirement_title) LIKE ? OR LOWER(linked_criterion_text) LIKE ? "
            "OR LOWER(expected_result) LIKE ? OR LOWER(notes) LIKE ?)"
        )
        params.extend([like, like, like, like, like, like])

    if requirement_id and requirement_id.lower() != "all":
        clauses.append("linked_requirement_id = ?")
        params.append(requirement_id)
    if case_type and case_type.lower() != "all":
        clauses.append("case_type = ?")
        params.append(case_type.lower())
    if priority and priority.lower() != "all":
        clauses.append("priority = ?")
        params.append(priority.lower())
    if review_status and review_status.lower() != "all":
        clauses.append("review_status = ?")
        params.append(review_status)
    if execution_status and execution_status.lower() != "all":
        clauses.append("execution_status = ?")
        params.append(execution_status)

    where_sql = " AND ".join(clauses)
    conn = get_connection()
    try:
        rows = conn.execute(
            f"SELECT * FROM test_cases WHERE {where_sql} ORDER BY test_case_code ASC",
            params,
        ).fetchall()
        return [_row_to_record(r) for r in rows]
    finally:
        conn.close()


def get_test_case_by_id(brief_id: str, test_case_id: str) -> Optional[TestCaseRecord]:
    """Fetch a single test case strictly scoped to brief_id."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM test_cases WHERE id = ? AND brief_id = ?",
            (test_case_id, brief_id),
        ).fetchone()
        return _row_to_record(row) if row else None
    finally:
        conn.close()


def create_manual_test_case(
    brief_id: str,
    brief_version: int,
    payload: CreateTestCasePayload,
    source_hash: str = "",
) -> TestCaseRecord:
    """Create a manually authored test case with a monotonic non-reused code."""
    now = _utcnow()
    tc_id = str(uuid.uuid4())
    fp = compute_fingerprint(
        payload.linked_requirement_id,
        payload.linked_criterion_id,
        payload.case_type.value,
        payload.title,
    )
    conn = get_connection()
    try:
        code = _next_test_case_code(conn, brief_id)
        conn.execute(
            """
            INSERT INTO test_cases (
                id, brief_id, test_case_code, title,
                linked_requirement_id, linked_requirement_title, linked_user_story,
                linked_criterion_id, linked_criterion_text, source_brief_version,
                source_hash, fingerprint, case_type, priority,
                preconditions, test_data, steps, expected_result,
                review_status, execution_status, notes,
                is_manual_edit, is_stale_reason, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tc_id,
                brief_id,
                code,
                payload.title.strip(),
                payload.linked_requirement_id.strip(),
                payload.linked_requirement_title.strip(),
                payload.linked_user_story.strip(),
                payload.linked_criterion_id.strip(),
                payload.linked_criterion_text.strip(),
                brief_version,
                source_hash,
                fp,
                payload.case_type.value,
                payload.priority.value,
                payload.preconditions.strip(),
                payload.test_data.strip(),
                json.dumps(payload.steps, ensure_ascii=False),
                payload.expected_result.strip(),
                ReviewStatus.DRAFT.value,
                ExecutionStatus.NOT_RUN.value,
                payload.notes.strip(),
                1,
                "",
                now,
                now,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM test_cases WHERE id = ?", (tc_id,)).fetchone()
        return _row_to_record(row)
    finally:
        conn.close()


def update_test_case(
    brief_id: str,
    test_case_id: str,
    payload: UpdateTestCasePayload,
) -> Optional[TestCaseRecord]:
    """Update a test case scoped to brief_id and mark manual edit when content changes."""
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT * FROM test_cases WHERE id = ? AND brief_id = ?",
            (test_case_id, brief_id),
        ).fetchone()
        if not existing:
            return None

        title = payload.title.strip() if payload.title is not None else existing["title"]
        req_id = (
            payload.linked_requirement_id.strip()
            if payload.linked_requirement_id is not None
            else existing["linked_requirement_id"]
        )
        req_title = (
            payload.linked_requirement_title.strip()
            if payload.linked_requirement_title is not None
            else existing["linked_requirement_title"]
        )
        user_story = (
            payload.linked_user_story.strip()
            if payload.linked_user_story is not None
            else existing["linked_user_story"]
        )
        crit_id = (
            payload.linked_criterion_id.strip()
            if payload.linked_criterion_id is not None
            else existing["linked_criterion_id"]
        )
        crit_text = (
            payload.linked_criterion_text.strip()
            if payload.linked_criterion_text is not None
            else existing["linked_criterion_text"]
        )
        case_type = payload.case_type.value if payload.case_type is not None else existing["case_type"]
        priority = payload.priority.value if payload.priority is not None else existing["priority"]
        preconditions = (
            payload.preconditions.strip()
            if payload.preconditions is not None
            else existing["preconditions"]
        )
        test_data = (
            payload.test_data.strip()
            if payload.test_data is not None
            else existing["test_data"]
        )
        steps_json = (
            json.dumps(payload.steps, ensure_ascii=False)
            if payload.steps is not None
            else existing["steps"]
        )
        expected = (
            payload.expected_result.strip()
            if payload.expected_result is not None
            else existing["expected_result"]
        )
        review_status = (
            payload.review_status.value
            if payload.review_status is not None
            else existing["review_status"]
        )
        exec_status = (
            payload.execution_status.value
            if payload.execution_status is not None
            else existing["execution_status"]
        )
        notes = payload.notes.strip() if payload.notes is not None else existing["notes"]

        content_changed = any(
            val is not None
            for val in (
                payload.title,
                payload.linked_requirement_id,
                payload.linked_requirement_title,
                payload.linked_user_story,
                payload.linked_criterion_id,
                payload.linked_criterion_text,
                payload.case_type,
                payload.priority,
                payload.preconditions,
                payload.test_data,
                payload.steps,
                payload.expected_result,
                payload.notes,
            )
        )
        is_manual = 1 if (existing["is_manual_edit"] or content_changed) else 0
        # Clear stale reason once explicitly moved out of Needs Update.
        stale_reason = (
            ""
            if payload.review_status is not None
            and payload.review_status != ReviewStatus.NEEDS_UPDATE
            else existing["is_stale_reason"]
        )
        fp = compute_fingerprint(req_id, crit_id, case_type, title)
        now = _utcnow()

        conn.execute(
            """
            UPDATE test_cases
            SET title = ?, linked_requirement_id = ?, linked_requirement_title = ?,
                linked_user_story = ?, linked_criterion_id = ?, linked_criterion_text = ?,
                fingerprint = ?, case_type = ?, priority = ?, preconditions = ?,
                test_data = ?, steps = ?, expected_result = ?,
                review_status = ?, execution_status = ?, notes = ?,
                is_manual_edit = ?, is_stale_reason = ?, updated_at = ?
            WHERE id = ? AND brief_id = ?
            """,
            (
                title, req_id, req_title, user_story, crit_id, crit_text,
                fp, case_type, priority, preconditions, test_data, steps_json,
                expected, review_status, exec_status, notes,
                is_manual, stale_reason, now, test_case_id, brief_id,
            ),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM test_cases WHERE id = ? AND brief_id = ?",
            (test_case_id, brief_id),
        ).fetchone()
        return _row_to_record(updated)
    finally:
        conn.close()


def duplicate_test_case(brief_id: str, test_case_id: str) -> Optional[TestCaseRecord]:
    """Duplicate an existing test case with a brand-new never-reused code."""
    conn = get_connection()
    try:
        src = conn.execute(
            "SELECT * FROM test_cases WHERE id = ? AND brief_id = ?",
            (test_case_id, brief_id),
        ).fetchone()
        if not src:
            return None

        now = _utcnow()
        new_id = str(uuid.uuid4())
        new_code = _next_test_case_code(conn, brief_id)
        new_title = f"{src['title']} (Copy)"
        fp = compute_fingerprint(
            src["linked_requirement_id"],
            src["linked_criterion_id"],
            src["case_type"],
            new_title,
        )
        conn.execute(
            """
            INSERT INTO test_cases (
                id, brief_id, test_case_code, title,
                linked_requirement_id, linked_requirement_title, linked_user_story,
                linked_criterion_id, linked_criterion_text, source_brief_version,
                source_hash, fingerprint, case_type, priority,
                preconditions, test_data, steps, expected_result,
                review_status, execution_status, notes,
                is_manual_edit, is_stale_reason, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id, brief_id, new_code, new_title,
                src["linked_requirement_id"], src["linked_requirement_title"],
                src["linked_user_story"], src["linked_criterion_id"],
                src["linked_criterion_text"], src["source_brief_version"],
                src["source_hash"], fp, src["case_type"], src["priority"],
                src["preconditions"], src["test_data"], src["steps"],
                src["expected_result"], ReviewStatus.DRAFT.value,
                ExecutionStatus.NOT_RUN.value, src["notes"],
                1, "", now, now,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM test_cases WHERE id = ?", (new_id,)).fetchone()
        return _row_to_record(row)
    finally:
        conn.close()


def delete_test_case(brief_id: str, test_case_id: str) -> bool:
    """Delete a test case without decrementing test_case_counters (IDs never reused)."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM test_cases WHERE id = ? AND brief_id = ?",
            (test_case_id, brief_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def bulk_update_review_status(brief_id: str, payload: BulkReviewPayload) -> int:
    """Bulk-update review_status for selected test cases strictly within brief_id."""
    if not payload.test_case_ids:
        return 0
    now = _utcnow()
    placeholders = ",".join("?" for _ in payload.test_case_ids)
    clear_stale = ", is_stale_reason = ''" if payload.review_status != "Needs Update" else ""
    conn = get_connection()
    try:
        cursor = conn.execute(
            f"""
            UPDATE test_cases
            SET review_status = ?, updated_at = ?{clear_stale}
            WHERE brief_id = ? AND id IN ({placeholders})
            """,
            [payload.review_status, now, brief_id, *payload.test_case_ids],
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def save_generated_batch(
    brief_id: str,
    brief_version: int,
    items: List[GeneratedTestCaseItem],
    open_questions: List[GeneratedOpenQuestion],
    source_hashes: Dict[Tuple[str, str], str],
    regenerate: bool = False,
) -> Tuple[List[TestCaseRecord], int, List[ProposalRecord], List[OpenQuestionRecord]]:
    """Persist generated test cases atomically with deduplication and edit preservation.

    - Duplicates (matching fingerprint) are skipped during normal generation.
    - During regenerate=True, existing manual-edited or Approved cases are NEVER
      overwritten; a pending ProposalRecord is stored for user accept/reject instead.
    """
    now = _utcnow()
    created: List[TestCaseRecord] = []
    skipped_dupes = 0
    proposals: List[ProposalRecord] = []
    saved_questions: List[OpenQuestionRecord] = []

    conn = get_connection()
    try:
        for item in items:
            fp = compute_fingerprint(
                item.linked_requirement_id,
                item.linked_criterion_id,
                item.case_type.value,
                item.title,
            )
            src_hash = source_hashes.get(
                (item.linked_requirement_id, item.linked_criterion_id), ""
            )

            existing = conn.execute(
                "SELECT * FROM test_cases WHERE brief_id = ? AND fingerprint = ?",
                (brief_id, fp),
            ).fetchone()

            if existing:
                if not regenerate:
                    skipped_dupes += 1
                    continue

                protected = (
                    bool(existing["is_manual_edit"])
                    or existing["review_status"] == ReviewStatus.APPROVED.value
                )
                if protected:
                    # Never silently overwrite manual edits or approved cases.
                    prop_id = str(uuid.uuid4())
                    conn.execute(
                        """
                        INSERT INTO test_case_proposals (
                            id, brief_id, target_test_case_id, proposed_payload,
                            reason, status, created_at, resolved_at
                        ) VALUES (?, ?, ?, ?, ?, 'pending', ?, '')
                        """,
                        (
                            prop_id,
                            brief_id,
                            existing["id"],
                            json.dumps(item.model_dump(mode="json"), ensure_ascii=False),
                            (
                                "Preserved approved test case; review proposed regeneration update."
                                if existing["review_status"] == ReviewStatus.APPROVED.value
                                else "Preserved manual edits; review proposed regeneration update."
                            ),
                            now,
                        ),
                    )
                    proposals.append(
                        ProposalRecord(
                            id=prop_id,
                            brief_id=brief_id,
                            target_test_case_id=existing["id"],
                            target_test_case_code=existing["test_case_code"],
                            current_title=existing["title"],
                            proposed_payload=item,
                            reason=(
                                "Preserved approved test case; review proposed regeneration update."
                                if existing["review_status"] == ReviewStatus.APPROVED.value
                                else "Preserved manual edits; review proposed regeneration update."
                            ),
                            status="pending",
                            created_at=now,
                            resolved_at="",
                        )
                    )
                else:
                    # Unmodified, unapproved draft can safely refresh in place.
                    conn.execute(
                        """
                        UPDATE test_cases
                        SET linked_requirement_title = ?, linked_user_story = ?,
                            linked_criterion_text = ?, source_brief_version = ?,
                            source_hash = ?, priority = ?, preconditions = ?,
                            test_data = ?, steps = ?, expected_result = ?,
                            notes = ?, is_stale_reason = '', updated_at = ?
                        WHERE id = ? AND brief_id = ?
                        """,
                        (
                            item.linked_requirement_title.strip(),
                            item.linked_user_story.strip(),
                            item.linked_criterion_text.strip(),
                            brief_version,
                            src_hash,
                            item.priority.value,
                            item.preconditions.strip(),
                            item.test_data.strip(),
                            json.dumps(item.steps, ensure_ascii=False),
                            item.expected_result.strip(),
                            item.notes.strip(),
                            now,
                            existing["id"],
                            brief_id,
                        ),
                    )
                    skipped_dupes += 1
                continue

            tc_id = str(uuid.uuid4())
            code = _next_test_case_code(conn, brief_id)
            conn.execute(
                """
                INSERT INTO test_cases (
                    id, brief_id, test_case_code, title,
                    linked_requirement_id, linked_requirement_title, linked_user_story,
                    linked_criterion_id, linked_criterion_text, source_brief_version,
                    source_hash, fingerprint, case_type, priority,
                    preconditions, test_data, steps, expected_result,
                    review_status, execution_status, notes,
                    is_manual_edit, is_stale_reason, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, '', ?, ?)
                """,
                (
                    tc_id,
                    brief_id,
                    code,
                    item.title.strip(),
                    item.linked_requirement_id.strip(),
                    item.linked_requirement_title.strip(),
                    item.linked_user_story.strip(),
                    item.linked_criterion_id.strip(),
                    item.linked_criterion_text.strip(),
                    brief_version,
                    src_hash,
                    fp,
                    item.case_type.value,
                    item.priority.value,
                    item.preconditions.strip(),
                    item.test_data.strip(),
                    json.dumps(item.steps, ensure_ascii=False),
                    item.expected_result.strip(),
                    ReviewStatus.DRAFT.value,
                    ExecutionStatus.NOT_RUN.value,
                    item.notes.strip(),
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM test_cases WHERE id = ?", (tc_id,)).fetchone()
            created.append(_row_to_record(row))

        for q in open_questions:
            existing_q = conn.execute(
                """
                SELECT id FROM test_case_open_questions
                WHERE brief_id = ? AND linked_requirement_id = ? AND LOWER(question) = ?
                """,
                (brief_id, q.linked_requirement_id.strip(), q.question.strip().lower()),
            ).fetchone()
            if existing_q:
                continue
            q_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO test_case_open_questions (
                    id, brief_id, linked_requirement_id, linked_requirement_title,
                    question, reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    q_id,
                    brief_id,
                    q.linked_requirement_id.strip(),
                    q.linked_requirement_title.strip(),
                    q.question.strip(),
                    q.reason.strip(),
                    now,
                ),
            )
            saved_questions.append(
                OpenQuestionRecord(
                    id=q_id,
                    brief_id=brief_id,
                    linked_requirement_id=q.linked_requirement_id.strip(),
                    linked_requirement_title=q.linked_requirement_title.strip(),
                    question=q.question.strip(),
                    reason=q.reason.strip(),
                    created_at=now,
                )
            )

        conn.commit()
        return created, skipped_dupes, proposals, saved_questions
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_open_questions(brief_id: str) -> List[OpenQuestionRecord]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM test_case_open_questions WHERE brief_id = ? ORDER BY created_at DESC",
            (brief_id,),
        ).fetchall()
        return [_row_to_open_question(r) for r in rows]
    finally:
        conn.close()


def list_pending_proposals(brief_id: str) -> List[ProposalRecord]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT p.*, tc.test_case_code AS target_test_case_code, tc.title AS current_title
            FROM test_case_proposals p
            JOIN test_cases tc ON tc.id = p.target_test_case_id
            WHERE p.brief_id = ? AND p.status = 'pending'
            ORDER BY p.created_at DESC
            """,
            (brief_id,),
        ).fetchall()
        return [_row_to_proposal(r) for r in rows]
    finally:
        conn.close()


def resolve_proposal(
    brief_id: str,
    proposal_id: str,
    decision: str,
    brief_version: int,
) -> Optional[ProposalRecord]:
    """Accept or reject a pending regeneration proposal."""
    now = _utcnow()
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT p.*, tc.test_case_code AS target_test_case_code, tc.title AS current_title
            FROM test_case_proposals p
            JOIN test_cases tc ON tc.id = p.target_test_case_id
            WHERE p.id = ? AND p.brief_id = ?
            """,
            (proposal_id, brief_id),
        ).fetchone()
        if not row or row["status"] != "pending":
            return None

        new_status = "accepted" if decision == "accept" else "rejected"
        if decision == "accept":
            proposed = GeneratedTestCaseItem.model_validate(json.loads(row["proposed_payload"]))
            conn.execute(
                """
                UPDATE test_cases
                SET title = ?, linked_requirement_title = ?, linked_user_story = ?,
                    linked_criterion_text = ?, source_brief_version = ?,
                    case_type = ?, priority = ?, preconditions = ?, test_data = ?,
                    steps = ?, expected_result = ?, notes = ?,
                    review_status = ?, is_stale_reason = '', updated_at = ?
                WHERE id = ? AND brief_id = ?
                """,
                (
                    proposed.title.strip(),
                    proposed.linked_requirement_title.strip(),
                    proposed.linked_user_story.strip(),
                    proposed.linked_criterion_text.strip(),
                    brief_version,
                    proposed.case_type.value,
                    proposed.priority.value,
                    proposed.preconditions.strip(),
                    proposed.test_data.strip(),
                    json.dumps(proposed.steps, ensure_ascii=False),
                    proposed.expected_result.strip(),
                    proposed.notes.strip(),
                    ReviewStatus.DRAFT.value,
                    now,
                    row["target_test_case_id"],
                    brief_id,
                ),
            )

        conn.execute(
            "UPDATE test_case_proposals SET status = ?, resolved_at = ? WHERE id = ? AND brief_id = ?",
            (new_status, now, proposal_id, brief_id),
        )
        conn.commit()
        updated = conn.execute(
            """
            SELECT p.*, tc.test_case_code AS target_test_case_code, tc.title AS current_title
            FROM test_case_proposals p
            JOIN test_cases tc ON tc.id = p.target_test_case_id
            WHERE p.id = ? AND p.brief_id = ?
            """,
            (proposal_id, brief_id),
        ).fetchone()
        return _row_to_proposal(updated)
    finally:
        conn.close()


def mark_stale_for_brief_update(
    brief_id: str,
    new_req_hashes: Dict[str, str],
    new_crit_hashes: Dict[str, str],
) -> int:
    """Mark affected test cases 'Needs Update' when linked requirements or criteria change/disappear.

    Never deletes or silently overwrites any test case.
    """
    now = _utcnow()
    marked = 0
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM test_cases WHERE brief_id = ?",
            (brief_id,),
        ).fetchall()
        for row in rows:
            req_id = row["linked_requirement_id"]
            crit_id = row["linked_criterion_id"]
            reasons: List[str] = []

            if req_id:
                if req_id not in new_req_hashes:
                    reasons.append("Linked requirement was removed or is no longer confirmed.")
                else:
                    # Compare against stored hash if it was computed against the requirement.
                    expected_pair = (
                        f"{new_req_hashes[req_id]}:{new_crit_hashes[crit_id]}"
                        if crit_id and crit_id in new_crit_hashes
                        else new_req_hashes[req_id]
                    )
                    if row["source_hash"] and row["source_hash"] != expected_pair:
                        reasons.append("Linked requirement or acceptance criterion changed.")
            if crit_id and crit_id not in new_crit_hashes:
                reasons.append("Linked acceptance criterion was removed.")

            if reasons:
                conn.execute(
                    """
                    UPDATE test_cases
                    SET review_status = ?, is_stale_reason = ?, updated_at = ?
                    WHERE id = ? AND brief_id = ?
                    """,
                    (
                        ReviewStatus.NEEDS_UPDATE.value,
                        " ".join(reasons),
                        now,
                        row["id"],
                        brief_id,
                    ),
                )
                marked += 1
        conn.commit()
        return marked
    finally:
        conn.close()


def export_test_cases_csv(cases: List[TestCaseRecord]) -> bytes:
    """Serialize test cases to UTF-8 CSV with spreadsheet formula-injection protection."""
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(
        [
            "ID",
            "Title",
            "Requirement ID",
            "Requirement Title",
            "User Story",
            "Criterion ID",
            "Acceptance Criterion",
            "Source Brief Version",
            "Type",
            "Priority",
            "Preconditions",
            "Test Data",
            "Steps",
            "Expected Result",
            "Review Status",
            "Execution Status",
            "Manual Edit",
            "Stale Reason",
            "Notes",
            "Created At",
            "Updated At",
        ]
    )
    for tc in cases:
        numbered_steps = " | ".join(
            f"{idx + 1}. {step}" for idx, step in enumerate(tc.steps)
        )
        writer.writerow(
            [
                sanitize_csv_cell(tc.test_case_code),
                sanitize_csv_cell(tc.title),
                sanitize_csv_cell(tc.linked_requirement_id),
                sanitize_csv_cell(tc.linked_requirement_title),
                sanitize_csv_cell(tc.linked_user_story),
                sanitize_csv_cell(tc.linked_criterion_id),
                sanitize_csv_cell(tc.linked_criterion_text),
                sanitize_csv_cell(tc.source_brief_version),
                sanitize_csv_cell(tc.case_type.value),
                sanitize_csv_cell(tc.priority.value),
                sanitize_csv_cell(tc.preconditions),
                sanitize_csv_cell(tc.test_data),
                sanitize_csv_cell(numbered_steps),
                sanitize_csv_cell(tc.expected_result),
                sanitize_csv_cell(tc.review_status.value),
                sanitize_csv_cell(tc.execution_status.value),
                "Yes" if tc.is_manual_edit else "No",
                sanitize_csv_cell(tc.is_stale_reason),
                sanitize_csv_cell(tc.notes),
                sanitize_csv_cell(tc.created_at),
                sanitize_csv_cell(tc.updated_at),
            ]
        )
    return buf.getvalue().encode("utf-8-sig")
