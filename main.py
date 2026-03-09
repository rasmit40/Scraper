from __future__ import annotations

import argparse
import re
from pathlib import Path

from requests import HTTPError, RequestException

from job_scraper.autofill import open_and_autofill
from job_scraper.filtering import evaluate_job_match
from job_scraper.greenhouse import fetch_greenhouse_jobs
from job_scraper.models import JobPosting
from job_scraper.storage import ensure_db, upsert_jobs

DEFAULT_KEYWORDS = ["databricks", "python", "data engineer"]


def _token_from_input(raw: str) -> str:
    value = raw.strip()
    if not value:
        raise ValueError("Empty board token")
    if "greenhouse.io" not in value:
        return value
    # Supports URLs like https://boards.greenhouse.io/acme or /acme/jobs/123.
    match = re.search(r"greenhouse\.io/([^/?#]+)", value)
    if not match:
        raise ValueError(f"Could not parse board token from: {raw}")
    return match.group(1)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape Greenhouse jobs, filter, store in SQLite, and autofill applications."
    )
    parser.add_argument(
        "--boards",
        nargs="+",
        required=True,
        help="Greenhouse board tokens or board URLs.",
    )
    parser.add_argument(
        "--db-path",
        default="jobs.db",
        help="SQLite database file path.",
    )
    parser.add_argument(
        "--keywords",
        nargs="+",
        default=DEFAULT_KEYWORDS,
        help='Broad keywords used for matching jobs. Default: "databricks python data engineer"',
    )
    parser.add_argument(
        "--required-keywords",
        nargs="+",
        default=[],
        help="Keywords that must all appear in a job posting.",
    )
    parser.add_argument(
        "--exclude-keywords",
        nargs="+",
        default=[],
        help="Keywords that disqualify a job when present.",
    )
    parser.add_argument(
        "--min-keyword-matches",
        type=int,
        default=1,
        help="Minimum number of --keywords that must match. Ignored if --keywords is empty.",
    )
    parser.add_argument("--email", help="Email used in application autofill.")
    parser.add_argument("--resume", help="Path to resume file for upload.")
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run Playwright in headless mode (no visible browser).",
    )
    parser.add_argument(
        "--skip-autofill",
        action="store_true",
        help="Scrape/filter/store only, without opening Playwright.",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    db_path = Path(args.db_path).resolve()
    board_tokens = [_token_from_input(raw) for raw in args.boards]
    keywords = [kw.lower() for kw in args.keywords]
    required_keywords = [kw.lower() for kw in args.required_keywords]
    exclude_keywords = [kw.lower() for kw in args.exclude_keywords]

    if args.min_keyword_matches < 0:
        print("[filter] --min-keyword-matches must be >= 0.")
        return 1

    ensure_db(db_path)
    all_jobs: list[JobPosting] = []
    for token in board_tokens:
        try:
            jobs = fetch_greenhouse_jobs(token)
            print(f"[scrape] {token}: {len(jobs)} jobs")
            all_jobs.extend(jobs)
        except HTTPError as exc:
            print(f"[scrape] HTTP error for {token}: {exc}")
        except RequestException as exc:
            print(f"[scrape] Request failure for {token}: {exc}")

    jobs_with_matches: list[tuple[JobPosting, list[str], bool]] = []
    matching_jobs: list[JobPosting] = []
    for job in all_jobs:
        result = evaluate_job_match(
            job=job,
            keywords=keywords,
            required_keywords=required_keywords,
            exclude_keywords=exclude_keywords,
            min_keyword_matches=args.min_keyword_matches,
        )
        jobs_with_matches.append((job, result.matched_keywords, result.is_match))
        if result.is_match:
            matching_jobs.append(job)

    upsert_jobs(db_path, jobs_with_matches)

    print(f"[filter] Matched {len(matching_jobs)} of {len(all_jobs)} jobs")
    print(f"[storage] SQLite updated: {db_path}")

    if args.skip_autofill:
        return 0

    if not matching_jobs:
        print("[autofill] No matching jobs to open.")
        return 0

    if not args.email or not args.resume:
        print("[autofill] --email and --resume are required unless --skip-autofill is used.")
        return 1

    resume_path = Path(args.resume).resolve()
    open_and_autofill(
        jobs=matching_jobs,
        email=args.email,
        resume_path=resume_path,
        headless=args.headless,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
