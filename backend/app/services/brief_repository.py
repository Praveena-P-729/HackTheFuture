"""SQLite repository layer for CRUD, search, filter, sort, and pagination of briefs."""

import json
import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from app.db import get_connection
from app.schemas.brief import ProjectBriefData
from app.schemas.brief_history import (
    BriefListData,
    BriefSummaryItem,
    SaveBriefPayload,
    SavedBriefDetail,
)

SORT_CLAUSES = {
    "newest": "created_at DESC",
    "oldest": "created_at ASC",
    "recently_updated": "updated_at DESC",
    "alphabetical": "project_title COLLATE NOCASE ASC",
}


def _row_to_detail(row) -> SavedBriefDetail:
    brief_dict = json.loads(row["structured_brief"])
    return SavedBriefDetail(
        id=row["id"],
        request_id=row["request_id"],
        project_title=row["project_title"],
        project_type=row["project_type"],
        original_request=row["original_request"],
        project_overview=row["project_overview"],
        structured_brief=ProjectBriefData.model_validate(brief_dict),
        generation_status=row["generation_status"],
        user_modified=bool(row["user_modified"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_summary(row) -> BriefSummaryItem:
    return BriefSummaryItem(
        id=row["id"],
        request_id=row["request_id"],
        project_title=row["project_title"],
        project_type=row["project_type"],
        project_overview=row["project_overview"],
        generation_status=row["generation_status"],
        user_modified=bool(row["user_modified"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def create_or_update_by_request_id(
    payload: SaveBriefPayload,
) -> Tuple[SavedBriefDetail, bool]:
    """Save a new brief, or update existing record if request_id already exists.

    Returns (SavedBriefDetail, is_created).
    """
    now = datetime.now(timezone.utc).isoformat()
    brief = payload.brief
    title = brief.project_title.value.strip() or "Untitled Project Brief"
    status_val = (payload.generation_status or brief.generation_status or "completed").strip().lower()
    brief_json = json.dumps(brief.model_dump(mode="json"), ensure_ascii=False)

    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id, created_at FROM project_briefs WHERE request_id = ?",
            (brief.request_id,),
        ).fetchone()

        if existing:
            brief_id = existing["id"]
            conn.execute(
                """
                UPDATE project_briefs
                SET project_title = ?,
                    project_type = ?,
                    original_request = ?,
                    project_overview = ?,
                    structured_brief = ?,
                    generation_status = ?,
                    user_modified = ?,
                    brief_version = COALESCE(brief_version, 1) + 1,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    title,
                    brief.project_type,
                    brief.original_request,
                    brief.project_overview,
                    brief_json,
                    status_val,
                    1 if payload.user_modified else 0,
                    now,
                    brief_id,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM project_briefs WHERE id = ?", (brief_id,)
            ).fetchone()
            detail = _row_to_detail(row)
            from app.services.test_case_service import notify_brief_updated

            notify_brief_updated(brief_id, brief)
            return detail, False

        brief_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO project_briefs (
                id, request_id, project_title, project_type, original_request,
                project_overview, structured_brief, generation_status,
                user_modified, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                brief_id,
                brief.request_id,
                title,
                brief.project_type,
                brief.original_request,
                brief.project_overview,
                brief_json,
                status_val,
                1 if payload.user_modified else 0,
                now,
                now,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM project_briefs WHERE id = ?", (brief_id,)
        ).fetchone()
        return _row_to_detail(row), True
    finally:
        conn.close()


def get_brief_by_id(brief_id: str) -> Optional[SavedBriefDetail]:
    """Retrieve a single saved project brief by its unique ID."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM project_briefs WHERE id = ?", (brief_id,)
        ).fetchone()
        return _row_to_detail(row) if row else None
    finally:
        conn.close()


def update_brief(
    brief_id: str,
    payload: SaveBriefPayload,
) -> Optional[SavedBriefDetail]:
    """Update an existing saved brief record and refresh updated_at."""
    now = datetime.now(timezone.utc).isoformat()
    brief = payload.brief
    title = brief.project_title.value.strip() or "Untitled Project Brief"
    status_val = (payload.generation_status or brief.generation_status or "completed").strip().lower()
    brief_json = json.dumps(brief.model_dump(mode="json"), ensure_ascii=False)

    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM project_briefs WHERE id = ?", (brief_id,)
        ).fetchone()
        if not existing:
            return None

        conn.execute(
            """
            UPDATE project_briefs
            SET project_title = ?,
                project_type = ?,
                original_request = ?,
                project_overview = ?,
                structured_brief = ?,
                generation_status = ?,
                user_modified = ?,
                brief_version = COALESCE(brief_version, 1) + 1,
                updated_at = ?
            WHERE id = ?
            """,
            (
                title,
                brief.project_type,
                brief.original_request,
                brief.project_overview,
                brief_json,
                status_val,
                1 if payload.user_modified else 0,
                now,
                brief_id,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM project_briefs WHERE id = ?", (brief_id,)
        ).fetchone()
        detail = _row_to_detail(row)
    finally:
        conn.close()

    # Module 18 change handling: mark linked test cases 'Needs Update' without deleting/overwriting.
    from app.services.test_case_service import notify_brief_updated

    notify_brief_updated(brief_id, brief)
    return detail


def delete_brief(brief_id: str) -> bool:
    """Delete a saved brief by ID. Returns True if a row was deleted."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM project_briefs WHERE id = ?", (brief_id,)
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def list_briefs(
    search: str = "",
    status_filter: str = "all",
    sort: str = "newest",
    page: int = 1,
    page_size: int = 10,
) -> BriefListData:
    """Query saved briefs with search, filtering, sorting, and pagination."""
    where_clauses: List[str] = []
    params: List[object] = []

    trimmed_search = (search or "").strip().lower()
    if trimmed_search:
        like_value = f"%{trimmed_search}%"
        where_clauses.append(
            "(LOWER(project_title) LIKE ? OR LOWER(project_overview) LIKE ? OR LOWER(original_request) LIKE ?)"
        )
        params.extend([like_value, like_value, like_value])

    normalized_filter = (status_filter or "all").strip().lower()
    recent_cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    if normalized_filter == "completed":
        where_clauses.append("generation_status = ?")
        params.append("completed")
    elif normalized_filter == "draft":
        where_clauses.append("generation_status = ?")
        params.append("draft")
    elif normalized_filter == "recently_created":
        where_clauses.append("created_at >= ?")
        params.append(recent_cutoff)
    elif normalized_filter == "recently_updated":
        where_clauses.append("updated_at >= ?")
        params.append(recent_cutoff)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    order_sql = SORT_CLAUSES.get((sort or "newest").strip().lower(), SORT_CLAUSES["newest"])

    safe_page = max(1, page)
    safe_page_size = max(1, min(50, page_size))
    offset = (safe_page - 1) * safe_page_size

    conn = get_connection()
    try:
        total_row = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM project_briefs {where_sql}",
            tuple(params),
        ).fetchone()
        total = int(total_row["cnt"]) if total_row else 0
        total_pages = math.ceil(total / safe_page_size) if total > 0 else 1

        rows = conn.execute(
            f"""
            SELECT id, request_id, project_title, project_type, project_overview,
                   generation_status, user_modified, created_at, updated_at
            FROM project_briefs
            {where_sql}
            ORDER BY {order_sql}
            LIMIT ? OFFSET ?
            """,
            (*params, safe_page_size, offset),
        ).fetchall()

        return BriefListData(
            items=[_row_to_summary(r) for r in rows],
            page=safe_page,
            page_size=safe_page_size,
            total=total,
            total_pages=total_pages,
        )
    finally:
        conn.close()
