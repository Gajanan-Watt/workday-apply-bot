import os
import logging
from twilio.rest import Client

_account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
_auth_token  = os.getenv("TWILIO_AUTH_TOKEN", "")
_from_number = os.getenv("TWILIO_FROM_NUMBER", "")
_to_number   = os.getenv("TWILIO_TO_NUMBER", "")


def _sms(body: str):
    if not all([_account_sid, _auth_token, _from_number, _to_number]):
        return
    try:
        Client(_account_sid, _auth_token).messages.create(
            body=body, from_=_from_number, to=_to_number
        )
    except Exception as exc:
        logging.warning(f"[notifier] SMS failed: {exc}")


def notify_applied(title: str, company: str, url: str):
    msg = f"[Workday Bot] Applied: {title} @ {company}\n{url}"
    logging.info(msg)
    _sms(msg)


def notify_run_summary(applied: int, skipped: int, failed: int):
    msg = f"[Workday Bot] Run done — Applied: {applied} | Skipped: {skipped} | Failed: {failed}"
    logging.info(msg)
    _sms(msg)
