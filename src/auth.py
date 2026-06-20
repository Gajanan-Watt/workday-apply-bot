import os
import time
import logging

WORKDAY_EMAIL    = os.getenv("WORKDAY_EMAIL", "")
WORKDAY_PASSWORD = os.getenv("WORKDAY_PASSWORD", "")


def ensure_logged_in(page, login_url: str) -> bool:
    """
    Navigate to the Workday portal login page and sign in if not already authenticated.
    Workday portals share no session across companies, so login_url is per-target.
    """
    page.goto(login_url, timeout=30_000)
    time.sleep(2)

    # Already on the jobs listing — no login needed (guest apply flow)
    if "jobs" in page.url.lower() and "signin" not in page.url.lower():
        logging.info("[auth] Guest / already-authenticated session detected.")
        return True

    # Attempt sign-in if credentials are set
    if not WORKDAY_EMAIL or not WORKDAY_PASSWORD:
        logging.info("[auth] No credentials set — proceeding as guest applicant.")
        return True

    try:
        page.fill("input[type='email'], input[name='username']", WORKDAY_EMAIL, timeout=5_000)
        page.fill("input[type='password']", WORKDAY_PASSWORD, timeout=5_000)
        page.click("button[type='submit']", timeout=5_000)
        time.sleep(3)
        logging.info("[auth] Signed in successfully.")
        return True
    except Exception as exc:
        logging.warning(f"[auth] Login attempt failed: {exc}")
        return False
