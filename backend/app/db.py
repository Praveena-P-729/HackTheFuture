"""SQLite database initialization and connection management."""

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


def init_db(db_path: Optional[str] = None) -> None:
    """Create project_briefs table and indexes if they do not exist."""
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
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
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
        conn.commit()
    finally:
        conn.close()
