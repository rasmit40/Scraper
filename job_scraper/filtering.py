from __future__ import annotations

import re
from dataclasses import dataclass

from .models import JobPosting

TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


def normalize_text(raw: str) -> str:
    text = TAG_RE.sub(" ", raw)
    return SPACE_RE.sub(" ", text).strip().lower()


def match_keywords(job: JobPosting, keywords: list[str]) -> list[str]:
    haystack = build_haystack(job)
    return [kw for kw in keywords if kw.lower() in haystack]


@dataclass(slots=True)
class MatchResult:
    is_match: bool
    matched_keywords: list[str]
    blocked_by_excluded: list[str]
    missing_required: list[str]


def build_haystack(job: JobPosting) -> str:
    return " ".join([job.title, job.location, normalize_text(job.content)]).lower()


def _unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    unique_items: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        unique_items.append(item)
    return unique_items


def evaluate_job_match(
    job: JobPosting,
    keywords: list[str],
    required_keywords: list[str],
    exclude_keywords: list[str],
    min_keyword_matches: int,
) -> MatchResult:
    haystack = build_haystack(job)
    include_matches = [kw for kw in keywords if kw.lower() in haystack]
    required_matches = [kw for kw in required_keywords if kw.lower() in haystack]
    missing_required = [kw for kw in required_keywords if kw.lower() not in haystack]
    blocked_by_excluded = [kw for kw in exclude_keywords if kw.lower() in haystack]

    if keywords:
        include_ok = len(include_matches) >= min_keyword_matches
    else:
        include_ok = True

    is_match = include_ok and not missing_required and not blocked_by_excluded
    matched_keywords = _unique(include_matches + required_matches)

    return MatchResult(
        is_match=is_match,
        matched_keywords=matched_keywords,
        blocked_by_excluded=blocked_by_excluded,
        missing_required=missing_required,
    )
