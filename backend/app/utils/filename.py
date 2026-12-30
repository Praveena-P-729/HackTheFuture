"""Filename sanitization helpers for exported documents."""

import re


def build_export_filename(project_title: str, extension: str) -> str:
    """Create a safe attachment filename from a project title."""
    ext = extension.lstrip(".").lower()
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", (project_title or "").strip())
    cleaned = cleaned.strip("_")
    if not cleaned:
        cleaned = "Project"
    cleaned = cleaned[:60].rstrip("_")
    return f"{cleaned}_Project_Brief.{ext}"
