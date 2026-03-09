from __future__ import annotations

from datetime import datetime
from typing import Any

import requests

from .models import JobPosting

GREENHOUSE_BOARD_API = "https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"


def _parse_dt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        # API timestamps are usually ISO8601 with Z suffix.
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def fetch_greenhouse_jobs(board_token: str, timeout_seconds: int = 30) -> list[JobPosting]:
    response = requests.get(
        GREENHOUSE_BOARD_API.format(board_token=board_token),
        params={"content": "true"},
        timeout=timeout_seconds,
    )
    response.raise_for_status()
    payload: dict[str, Any] = response.json()
    jobs: list[JobPosting] = []
    for item in payload.get("jobs", []):
        jobs.append(
            JobPosting(
                board_token=board_token,
                greenhouse_id=int(item["id"]),
                title=str(item.get("title", "")).strip(),
                location=str((item.get("location") or {}).get("name", "")).strip(),
                absolute_url=str(item.get("absolute_url", "")).strip(),
                content=str(item.get("content", "")),
                updated_at=_parse_dt(item.get("updated_at")),
            )
        )
    return jobs

