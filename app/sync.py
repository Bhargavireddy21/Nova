"""Check connected Gmail inboxes and update application statuses from replies."""

import logging
import smtplib

import httpx
import threading
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, email_rules, gmail
from .db import Application, EmailEvent, GmailAccount, SessionLocal, User

log = logging.getLogger("nova.sync")
FIRST_SYNC_DAYS = 30
_lock = threading.Lock()


def _query(since: datetime) -> str:
    # Gmail's after: takes epoch seconds. Skip what the user sent and chats.
    return f"after:{int(since.timestamp())} -in:sent -in:chats -in:drafts"


def sync_user(db: Session, account: GmailAccount, client=None) -> list[EmailEvent]:
    """Check one user's inbox. `client` is injectable for tests. Returns new events."""
    now = datetime.now(timezone.utc)
    since = account.last_checked or (now - timedelta(days=FIRST_SYNC_DAYS))
    if since.tzinfo is None:
        since = since.replace(tzinfo=timezone.utc)
    since -= timedelta(minutes=10)  # overlap so nothing slips between checks; duplicates are skipped below

    apps = list(db.scalars(select(Application).where(Application.user_id == account.user_id)))
    # Saved jobs are included so a "thanks for applying" email can mark them Applied.
    tracked = [a for a in apps if a.company]
    own_client = client is None
    events: list[EmailEvent] = []
    try:
        if not tracked:
            account.last_checked = now
            account.last_error = ""
            db.commit()
            return []
        client = client or gmail.GmailClient(gmail.decrypt(account.refresh_token_enc))
        seen = set(db.scalars(select(EmailEvent.message_id).where(EmailEvent.user_id == account.user_id)))
        for msg_id in client.list_message_ids(_query(since)):
            if msg_id in seen:
                continue
            msg = client.get_message(msg_id)
            detected = email_rules.classify(msg["subject"], msg["body"] or msg["snippet"])
            if not detected:
                continue
            app = email_rules.match_application(msg, tracked)
            if app is None:
                continue
            new = email_rules.next_status(app.status, detected)
            if new is None:
                continue
            event = EmailEvent(
                user_id=account.user_id,
                application_id=app.id,
                message_id=msg_id,
                sender=msg["sender"][:300],
                subject=msg["subject"][:500],
                snippet=msg["snippet"][:1000],
                received_at=msg["received_at"],
                old_status=app.status,
                new_status=new,
            )
            app.status = new
            if new == "Applied" and app.applied_on is None:
                app.applied_on = (msg["received_at"] or now).date()
            db.add(event)
            seen.add(msg_id)
            events.append(event)
        account.last_checked = now
        account.last_error = ""
        db.commit()
    except gmail.GmailError as exc:
        db.rollback()
        account.last_error = str(exc)[:300]
        db.commit()
        log.warning("Gmail sync failed for user %s: %s", account.user_id, exc)
    finally:
        if own_client and client is not None:
            client.close()
    return events


def notify_by_email(user: User, events: list[EmailEvent], apps: dict[int, Application]) -> None:
    """Email the user a summary of status changes. Does nothing unless SMTP is configured."""
    if not (mail_enabled() and events):
        return
    lines = []
    for e in events:
        a = apps.get(e.application_id)
        if a:
            lines.append(f"- {a.title} at {a.company}: {e.old_status} -> {e.new_status}\n  Email: \"{e.subject}\"")
    send_mail(
        user.email,
        f"Nova: {len(lines)} application update{'s' if len(lines) != 1 else ''}",
        "We found new replies in your inbox and updated your applications:\n\n"
        + "\n".join(lines)
        + f"\n\nReview or undo any change on your dashboard: {config.BASE_URL}/dashboard\n",
    )


def mail_enabled() -> bool:
    return bool(config.RESEND_API_KEY or (config.SMTP_HOST and config.MAIL_FROM))


def _send_resend(to: str, subject: str, body: str, reply_to: str) -> bool:
    payload = {"from": config.RESEND_FROM, "to": [to], "subject": subject, "text": body}
    if reply_to:
        payload["reply_to"] = reply_to
    try:
        r = httpx.post("https://api.resend.com/emails", json=payload, timeout=20,
                       headers={"Authorization": f"Bearer {config.RESEND_API_KEY}"})
    except httpx.HTTPError as exc:
        log.warning("Could not send email through Resend: %s", exc)
        return False
    if r.status_code >= 300:
        log.warning("Resend refused the email (%s): %s", r.status_code, r.text[:300])
        return False
    return True


def send_mail(to: str, subject: str, body: str, reply_to: str = "") -> bool:
    """Send a plain-text email through Resend (if RESEND_API_KEY is set) or SMTP. Does nothing unless one is
    configured; failures are logged, not raised. Returns True when the email was handed over for delivery."""
    if not (mail_enabled() and to):
        return False
    if any(c in (reply_to or "") for c in "\r\n"):
        reply_to = ""
    if config.RESEND_API_KEY:
        return _send_resend(to, subject, body, reply_to)
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = config.MAIL_FROM
    msg["To"] = to
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=20) as s:
            s.starttls()
            if config.SMTP_USER:
                s.login(config.SMTP_USER, config.SMTP_PASSWORD)
            s.send_message(msg)
        return True
    except (smtplib.SMTPException, OSError) as exc:
        log.warning("Could not send notification email: %s", exc)
        return False


def sync_account_and_notify(db: Session, account: GmailAccount) -> list[EmailEvent]:
    events = sync_user(db, account)
    if events:
        user = db.get(User, account.user_id)
        apps = {a.id: a for a in db.scalars(select(Application).where(Application.user_id == account.user_id))}
        if user:
            notify_by_email(user, events, apps)
    return events


def sync_all() -> int:
    """Check every connected inbox once. Returns the number of status changes."""
    if not config.GMAIL_ENABLED or not _lock.acquire(blocking=False):
        return 0
    total = 0
    try:
        with SessionLocal() as db:
            for account in list(db.scalars(select(GmailAccount))):
                total += len(sync_account_and_notify(db, account))
    finally:
        _lock.release()
    return total


def sync_one_in_background(user_id: int) -> None:
    def run():
        with SessionLocal() as db:
            account = db.get(GmailAccount, user_id)
            if account:
                sync_account_and_notify(db, account)

    threading.Thread(target=run, daemon=True).start()


class Scheduler:
    """Checks all inboxes every SYNC_MINUTES while the app is running."""

    def __init__(self):
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if not config.GMAIL_ENABLED or config.SYNC_MINUTES <= 0:
            return
        self._thread = threading.Thread(target=self._run, daemon=True, name="gmail-sync")
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.wait(config.SYNC_MINUTES * 60):
            try:
                sync_all()
            except Exception:  # keep the loop alive
                log.exception("Background Gmail sync failed")

    def stop(self) -> None:
        self._stop.set()


def is_stale(account: GmailAccount, minutes: int = 15) -> bool:
    last = account.last_checked
    if last is None:
        return True
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - last > timedelta(minutes=minutes)

