import time
import logging


def get_job_listings(page, target: dict, prefs: dict) -> list[dict]:
    """
    Scrape job listings from a single Workday company portal.
    Returns a list of job dicts: {job_id, title, company, url, location}.
    """
    keywords = prefs.get("search", {}).get("keywords", [])
    exclude  = [kw.lower() for kw in prefs.get("search", {}).get("exclude_keywords", [])]
    company  = target.get("name", "Unknown")
    base_url = target.get("url", "")

    jobs = []

    for keyword in keywords:
        search_url = f"{base_url}?q={keyword.replace(' ', '%20')}"
        logging.info(f"[search] {company} — searching: {keyword}")
        page.goto(search_url, timeout=30_000)
        time.sleep(3)

        # Workday renders job cards with data-automation-id="jobTitle"
        cards = page.query_selector_all("[data-automation-id='jobTitle']")
        if not cards:
            logging.info(f"[search] No listings found for '{keyword}' at {company}.")
            continue

        for card in cards:
            title = card.inner_text().strip()
            if any(ex in title.lower() for ex in exclude):
                continue

            href = card.get_attribute("href") or ""
            if not href:
                parent = card.query_selector("xpath=ancestor::a")
                href   = parent.get_attribute("href") if parent else ""

            if not href:
                continue

            job_url = href if href.startswith("http") else f"https://{page.url.split('/')[2]}{href}"
            job_id  = job_url.split("/")[-1].split("?")[0]

            jobs.append({
                "job_id":  f"{company}_{job_id}",
                "title":   title,
                "company": company,
                "url":     job_url,
            })

    # Deduplicate by job_id
    seen, unique = set(), []
    for j in jobs:
        if j["job_id"] not in seen:
            seen.add(j["job_id"])
            unique.append(j)

    logging.info(f"[search] {company} — {len(unique)} unique listings found.")
    return unique
