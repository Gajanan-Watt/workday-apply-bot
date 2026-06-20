import time
import logging
import os


class WorkdayApplyHandler:
    """
    Drives the multi-step Workday application form.

    Workday's apply flow is roughly:
      1. Job detail page → click "Apply"
      2. Create/sign-in account or continue as guest
      3. Multi-page form (My Information → My Experience → Application Questions → Review)
      4. Submit
    """

    def apply(self, page, job: dict, profile: dict, prefs: dict | None) -> tuple[bool, str]:
        url = job.get("url", "")
        logging.info(f"[apply] Opening: {job['title']} @ {job['company']}")

        try:
            page.goto(url, timeout=30_000)
            time.sleep(2)

            if not self._click_apply_button(page):
                return False, "apply_button_not_found"

            time.sleep(2)
            self._handle_account_prompt(page, profile)
            time.sleep(2)

            max_pages = 15
            for _ in range(max_pages):
                current = page.url
                filled = self._fill_current_page(page, profile)
                if not filled:
                    logging.warning("[apply] Could not fill page — stopping.")
                    return False, "form_fill_failed"

                if self._is_review_page(page):
                    return self._submit(page)

                if not self._click_next(page):
                    return False, "next_button_not_found"

                time.sleep(2)
                if page.url == current:
                    logging.warning("[apply] Page did not advance — possible validation error.")
                    return False, "page_stuck"

            return False, "max_pages_exceeded"

        except Exception as exc:
            logging.error(f"[apply] Exception: {exc}")
            return False, str(exc)

    # ── Internal helpers ────────────────────────────────────────────────────

    def _click_apply_button(self, page) -> bool:
        selectors = [
            "[data-automation-id='applyButton']",
            "a:has-text('Apply')",
            "button:has-text('Apply')",
        ]
        for sel in selectors:
            btn = page.query_selector(sel)
            if btn:
                btn.click()
                logging.info("[apply] Clicked apply button.")
                return True
        return False

    def _handle_account_prompt(self, page, profile: dict):
        """Dismiss sign-in modals and auto-fill email for guest flow."""
        try:
            guest_btn = page.query_selector("button:has-text('Apply Manually'), button:has-text('Continue')", timeout=3_000)
            if guest_btn:
                guest_btn.click()
                time.sleep(1)
        except Exception:
            pass

        try:
            email_input = page.query_selector("input[type='email']", timeout=3_000)
            if email_input:
                email_input.fill(profile["personal"]["email"])
        except Exception:
            pass

    def _fill_current_page(self, page, profile: dict) -> bool:
        """Best-effort fill for whichever Workday form page is currently visible."""
        personal = profile.get("personal", {})
        answers  = profile.get("default_answers", {})

        field_map = {
            "[data-automation-id='legalNameSection_firstName']": personal.get("first_name", ""),
            "[data-automation-id='legalNameSection_lastName']":  personal.get("last_name", ""),
            "[data-automation-id='email']":                      personal.get("email", ""),
            "[data-automation-id='phone-number']":               personal.get("phone", ""),
            "[data-automation-id='addressSection_addressLine1']": personal.get("address", {}).get("street", ""),
            "[data-automation-id='addressSection_city']":         personal.get("address", {}).get("city", ""),
            "[data-automation-id='addressSection_postalCode']":   personal.get("address", {}).get("zip", ""),
        }

        for selector, value in field_map.items():
            if not value:
                continue
            try:
                el = page.query_selector(selector)
                if el and el.is_visible():
                    el.fill(value)
            except Exception:
                pass

        self._upload_resume(page, profile)
        self._handle_yes_no_questions(page, answers)

        return True

    def _upload_resume(self, page, profile: dict):
        resume_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            profile.get("resume_path", "resume.pdf"),
        )
        if not os.path.exists(resume_path):
            return
        try:
            file_input = page.query_selector("input[type='file']")
            if file_input:
                file_input.set_input_files(resume_path)
                logging.info("[apply] Resume uploaded.")
        except Exception as exc:
            logging.warning(f"[apply] Resume upload failed: {exc}")

    def _handle_yes_no_questions(self, page, answers: dict):
        """Click Yes/No radio buttons based on keyword matching against default_answers."""
        sponsorship_required = answers.get("require_sponsorship", False)

        try:
            radios = page.query_selector_all("div[data-automation-id='radioGroup']")
            for radio in radios:
                label_text = radio.inner_text().lower()
                if "sponsorship" in label_text or "visa" in label_text:
                    choice = "Yes" if sponsorship_required else "No"
                elif "authorized" in label_text or "eligible" in label_text:
                    choice = "Yes"
                else:
                    continue

                btn = radio.query_selector(f"label:has-text('{choice}')")
                if btn:
                    btn.click()
        except Exception:
            pass

    def _is_review_page(self, page) -> bool:
        review_indicators = [
            "[data-automation-id='reviewAndSubmitButton']",
            "button:has-text('Submit')",
            "h2:has-text('Review')",
        ]
        for sel in review_indicators:
            if page.query_selector(sel):
                return True
        return False

    def _click_next(self, page) -> bool:
        next_selectors = [
            "[data-automation-id='nextButton']",
            "button:has-text('Next')",
            "button:has-text('Save and Continue')",
        ]
        for sel in next_selectors:
            btn = page.query_selector(sel)
            if btn and btn.is_visible():
                btn.click()
                logging.info("[apply] Clicked Next.")
                return True
        return False

    def _submit(self, page) -> tuple[bool, str]:
        submit_selectors = [
            "[data-automation-id='reviewAndSubmitButton']",
            "button:has-text('Submit')",
        ]
        for sel in submit_selectors:
            btn = page.query_selector(sel)
            if btn and btn.is_visible():
                btn.click()
                time.sleep(3)
                logging.info("[apply] Application submitted.")
                return True, "success"
        return False, "submit_button_not_found"
