import sqlite3
import logging
from datetime import date
from src.paths import DB_PATH, DATA_DIR
import os


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    with _conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applied_jobs (
                job_id     TEXT PRIMARY KEY,
                title      TEXT,
                company    TEXT,
                url        TEXT,
                status     TEXT DEFAULT 'applied',
                reason     TEXT,
                applied_at TEXT DEFAULT (date('now')),
                failed_at  TEXT
            )
        """)


def _conn():
    return sqlite3.connect(DB_PATH)


def already_applied(job_id: str) -> bool:
    with _conn() as conn:
        row = conn.execute("SELECT 1 FROM applied_jobs WHERE job_id = ?", (job_id,)).fetchone()
    return row is not None


def mark_applied(job_id, title, company, url):
    with _conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO applied_jobs (job_id, title, company, url, status) VALUES (?,?,?,?,'applied')",
            (job_id, title, company, url),
        )
    logging.info(f"[tracker] Applied: {title} @ {company}")


def mark_failed(job_id, title, company, url, reason="unknown"):
    with _conn() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO applied_jobs
               (job_id, title, company, url, status, reason, failed_at)
               VALUES (?,?,?,?,'failed',?, date('now'))""",
            (job_id, title, company, url, reason),
        )
    logging.warning(f"[tracker] Failed: {title} @ {company} — {reason}")


def get_daily_count() -> int:
    with _conn() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM applied_jobs WHERE status='applied' AND applied_at = date('now')"
        ).fetchone()
    return row[0] if row else 0


def get_failed_jobs() -> list[dict]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT job_id, title, company, url, reason, failed_at FROM applied_jobs WHERE status='failed' ORDER BY failed_at DESC LIMIT 20"
        ).fetchall()
    return [dict(zip(["job_id", "title", "company", "url", "reason", "failed_at"], r)) for r in rows]
