import os
from contextlib import contextmanager
from playwright.sync_api import sync_playwright
from src.paths import PROFILE_DIR

@contextmanager
def browser_page():
    with sync_playwright() as p:
        os.makedirs(PROFILE_DIR, exist_ok=True)
        browser = p.chromium.launch_persistent_context(
            PROFILE_DIR,
            headless=False,
            args=["--start-maximized"],
            no_viewport=True,
        )
        page = browser.new_page()
        try:
            yield page
        finally:
            browser.close()
