from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class JobPosting:
    board_token: str
    greenhouse_id: int
    title: str
    location: str
    absolute_url: str
    content: str
    updated_at: datetime | None

