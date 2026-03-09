from __future__ import annotations

from pathlib import Path

from playwright.sync_api import Page, TimeoutError, sync_playwright

from .models import JobPosting


def _pick_resume_input(page: Page) -> str | None:
    resume_selectors = [
        "input[type='file'][name*='resume' i]",
        "input[type='file'][id*='resume' i]",
        "input[type='file'][name*='cv' i]",
        "input[type='file'][id*='cv' i]",
        "input[type='file']",
    ]
    for selector in resume_selectors:
        locator = page.locator(selector).first
        if locator.count():
            return selector
    return None


def _fill_email(page: Page, email: str) -> bool:
    email_selectors = [
        "input[type='email']",
        "input[name*='email' i]",
        "input[id*='email' i]",
    ]
    for selector in email_selectors:
        locator = page.locator(selector).first
        if locator.count():
            locator.fill(email)
            return True
    return False


def _open_application_page(page: Page, job: JobPosting) -> None:
    application_url = f"{job.absolute_url.rstrip('/')}/application"
    page.goto(application_url, wait_until="domcontentloaded")
    if "application" in page.url:
        return
    # Fallback when a board doesn't expose the /application route.
    page.goto(job.absolute_url, wait_until="domcontentloaded")
    apply_button = page.get_by_role("link", name="Apply for this job")
    if apply_button.count():
        apply_button.first.click()
    else:
        button_fallback = page.get_by_role("button", name="Apply for this job")
        if button_fallback.count():
            button_fallback.first.click()


def open_and_autofill(
    jobs: list[JobPosting],
    email: str,
    resume_path: Path,
    headless: bool = False,
    navigation_timeout_ms: int = 30000,
) -> None:
    if not resume_path.exists():
        raise FileNotFoundError(f"Resume file not found: {resume_path}")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()
        for job in jobs:
            page = context.new_page()
            page.set_default_timeout(navigation_timeout_ms)
            try:
                _open_application_page(page, job)
                _fill_email(page, email)
                resume_selector = _pick_resume_input(page)
                if resume_selector:
                    page.locator(resume_selector).first.set_input_files(str(resume_path))
            except TimeoutError:
                print(f"[autofill] Timeout while processing {job.absolute_url}")
            except Exception as exc:
                print(f"[autofill] Failed for {job.absolute_url}: {exc}")
        if not headless and context.pages:
            # Keep pages open for manual review and submission.
            input("[autofill] Finished prefill. Press Enter to close the browser...")
        browser.close()
