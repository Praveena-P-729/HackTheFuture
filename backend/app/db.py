"""SQLite database initialization, safe migrations, and connection management."""

import sqlite3
from pathlib import Path
from typing import Optional

from app.config import get_settings


def resolve_db_path(db_path: Optional[str] = None) -> Path:
    """Resolve and ensure parent directory exists for the SQLite database file."""
    raw = db_path if db_path is not None else get_settings().database_path
    path = Path(raw)
    if not path.is_absolute():
        backend_root = Path(__file__).resolve().parent.parent
        path = backend_root / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with row dict access."""
    resolved = resolve_db_path(db_path)
    conn = sqlite3.connect(str(resolved), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    """Check whether a column exists on a SQLite table."""
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row["name"] == column for row in rows)


def _run_migrations(conn: sqlite3.Connection) -> None:
    """Apply safe, idempotent schema migrations without altering existing data."""
    if not _column_exists(conn, "project_briefs", "brief_version"):
        conn.execute(
            "ALTER TABLE project_briefs ADD COLUMN brief_version INTEGER NOT NULL DEFAULT 1"
        )


def init_db(db_path: Optional[str] = None) -> None:
    """Create tables, run idempotent migrations, and ensure indexes exist."""
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS project_briefs (
                id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL UNIQUE,
                project_title TEXT NOT NULL,
                project_type TEXT NOT NULL DEFAULT '',
                original_request TEXT NOT NULL,
                project_overview TEXT NOT NULL,
                structured_brief TEXT NOT NULL,
                generation_status TEXT NOT NULL DEFAULT 'completed',
                user_modified INTEGER NOT NULL DEFAULT 0,
                brief_version INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        _run_migrations(conn)

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_briefs_title ON project_briefs (project_title COLLATE NOCASE)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_briefs_status ON project_briefs (generation_status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_briefs_created ON project_briefs (created_at)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_briefs_updated ON project_briefs (updated_at)"
        )

        # Module 18: Monotonic sequence counter per brief so test case IDs are never reused.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS test_case_counters (
                brief_id TEXT PRIMARY KEY,
                last_seq INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (brief_id) REFERENCES project_briefs (id) ON DELETE CASCADE
            )
            """
        )

        # Module 18: Traceable, editable test cases linked to brief requirements & criteria.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS test_cases (
                id TEXT PRIMARY KEY,
                brief_id TEXT NOT NULL,
                test_case_code TEXT NOT NULL,
                title TEXT NOT NULL,
                linked_requirement_id TEXT NOT NULL DEFAULT '',
                linked_requirement_title TEXT NOT NULL DEFAULT '',
                linked_user_story TEXT NOT NULL DEFAULT '',
                linked_criterion_id TEXT NOT NULL DEFAULT '',
                linked_criterion_text TEXT NOT NULL DEFAULT '',
                source_brief_version INTEGER NOT NULL DEFAULT 1,
                source_hash TEXT NOT NULL DEFAULT '',
                fingerprint TEXT NOT NULL,
                case_type TEXT NOT NULL DEFAULT 'positive',
                priority TEXT NOT NULL DEFAULT 'medium',
                preconditions TEXT NOT NULL DEFAULT '',
                test_data TEXT NOT NULL DEFAULT '',
                steps TEXT NOT NULL DEFAULT '[]',
                expected_result TEXT NOT NULL,
                review_status TEXT NOT NULL DEFAULT 'Draft',
                execution_status TEXT NOT NULL DEFAULT 'Not Run',
                notes TEXT NOT NULL DEFAULT '',
                is_manual_edit INTEGER NOT NULL DEFAULT 0,
                is_stale_reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE (brief_id, test_case_code),
                FOREIGN KEY (brief_id) REFERENCES project_briefs (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tc_brief ON test_cases (brief_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tc_req ON test_cases (brief_id, linked_requirement_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tc_crit ON test_cases (brief_id, linked_criterion_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tc_review ON test_cases (brief_id, review_status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tc_exec ON test_cases (brief_id, execution_status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tc_fingerprint ON test_cases (brief_id, fingerprint)"
        )

        # Module 18: Open questions flagged during generation when source info is missing/ambiguous.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS test_case_open_questions (
                id TEXT PRIMARY KEY,
                brief_id TEXT NOT NULL,
                linked_requirement_id TEXT NOT NULL DEFAULT '',
                linked_requirement_title TEXT NOT NULL DEFAULT '',
                question TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (brief_id) REFERENCES project_briefs (id) ON DELETE CASCADE
            )
            """
        )

        # Module 18: Proposed regeneration changes awaiting user accept/reject
        # so manual edits and approved cases are never silently overwritten.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS test_case_proposals (
                id TEXT PRIMARY KEY,
                brief_id TEXT NOT NULL,
                target_test_case_id TEXT NOT NULL,
                proposed_payload TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                resolved_at TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (brief_id) REFERENCES project_briefs (id) ON DELETE CASCADE,
                FOREIGN KEY (target_test_case_id) REFERENCES test_cases (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tc_proposals_brief ON test_case_proposals (brief_id, status)"
        )

        # Auth: Users supporting both roles ('owner' = full access, 'viewer' = read-only)
        # and both local email/password + Google OAuth authentication.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'owner',
                auth_provider TEXT NOT NULL DEFAULT 'local',
                google_sub TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users (email COLLATE NOCASE)"
        )

        conn.commit()
    finally:
        conn.close()
