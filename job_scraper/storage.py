from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .models import JobPosting

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    board_token TEXT NOT NULL,
    greenhouse_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    location TEXT NOT NULL,
    absolute_url TEXT NOT NULL,
    content TEXT NOT NULL,
    updated_at TEXT,
    matched_keywords TEXT NOT NULL,
    is_match INTEGER NOT NULL,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    UNIQUE(board_token, greenhouse_id)
);
"""

UPSERT_SQL = """
INSERT INTO jobs (
    board_token,
    greenhouse_id,
    title,
    location,
    absolute_url,
    content,
    updated_at,
    matched_keywords,
    is_match,
    first_seen_at,
    last_seen_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(board_token, greenhouse_id) DO UPDATE SET
    title = excluded.title,
    location = excluded.location,
    absolute_url = excluded.absolute_url,
    content = excluded.content,
    updated_at = excluded.updated_at,
    matched_keywords = excluded.matched_keywords,
    is_match = excluded.is_match,
    last_seen_at = excluded.last_seen_at;
"""


def ensure_db(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(SCHEMA_SQL)
        conn.commit()


def upsert_jobs(
    db_path: Path,
    jobs_with_matches: list[tuple[JobPosting, list[str], bool]],
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    rows: list[tuple[object, ...]] = []
    for job, matches, is_match in jobs_with_matches:
        rows.append(
            (
                job.board_token,
                job.greenhouse_id,
                job.title,
                job.location,
                job.absolute_url,
                job.content,
                job.updated_at.isoformat() if job.updated_at else None,
                ",".join(matches),
                1 if is_match else 0,
                now,
                now,
            )
        )
    with sqlite3.connect(db_path) as conn:
        conn.executemany(UPSERT_SQL, rows)
        conn.commit()
