"""JSON API used by the Chrome extension. Authenticated with a personal token (Authorization: Bearer ...)."""

import base64
import binascii
import hashlib
import secrets
from datetime import date, datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import config, jobs
from . import resume as resume_mod
from .db import ApiToken, Application, Profile, Resume, Todo, User, get_db

router = APIRouter(prefix="/api")

TOKEN_PREFIX = "jh_"
_TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "gclid", "fbclid",
                    "refid", "trackingid", "trk", "src", "source", "ref", "lipi", "from"}


# ---------- tokens ----------

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(db: Session, user_id: int) -> str:
    token = TOKEN_PREFIX + secrets.token_urlsafe(32)
    db.add(ApiToken(user_id=user_id, token_hash=hash_token(token)))
    return token


def connection_code(token: str) -> str:
    """One string the user pastes into the extension: app address + token."""
    return base64.urlsafe_b64encode(f"{config.BASE_URL}|{token}".encode()).decode()


def token_user(authorization: str = Header(""), db: Session = Depends(get_db)) -> User:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.startswith(TOKEN_PREFIX):
        raise HTTPException(status_code=401, detail="Missing or invalid token. Reconnect the extension.")
    row = db.scalar(select(ApiToken).where(ApiToken.token_hash == hash_token(token)))
    if row is None:
        raise HTTPException(status_code=401, detail="This extension was disconnected. Reconnect it from your Profile page.")
    now = datetime.now(timezone.utc)
    last = row.last_used_at.replace(tzinfo=timezone.utc) if row.last_used_at and row.last_used_at.tzinfo is None else row.last_used_at
    if last is None or now - last > timedelta(minutes=5):
        row.last_used_at = now
        db.commit()
    user = db.get(User, row.user_id)
    if user is None:
        raise HTTPException(status_code=401)
    return user


# ---------- dates ----------

def user_now(profile: Profile | None) -> datetime:
    tz = timezone.utc
    if profile and profile.timezone:
        try:
            tz = ZoneInfo(profile.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            pass
    return datetime.now(tz)


def user_today(profile: Profile | None) -> date:
    return user_now(profile).date()


def reminder_due(profile: Profile | None) -> bool:
    """True once the user's local time has passed their end-of-day reminder time."""
    t = (profile.reminder_time if profile else "") or ""
    return bool(t) and user_now(profile).strftime("%H:%M") >= t


def pick_local_date(value: str | None, profile: Profile | None) -> date:
    """Use the browser's local date if it's plausible, else the profile's time zone."""
    fallback = user_today(profile)
    try:
        d = date.fromisoformat(value) if value else None
    except ValueError:
        d = None
    utc_today = datetime.now(timezone.utc).date()
    return d if d and abs((d - utc_today).days) <= 1 else fallback


def applied_count(db: Session, user_id: int, day: date) -> int:
    return db.scalar(
        select(func.count()).select_from(Application)
        .where(Application.user_id == user_id, Application.applied_on == day, Application.status != "Saved")
    ) or 0


# ---------- URLs ----------

def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise HTTPException(status_code=422, detail="A job page address (http/https) is required.")
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=False) if k.lower() not in _TRACKING_PARAMS]
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/") or "/", urlencode(sorted(query)), ""))


def source_key(url: str) -> str:
    return "url:" + hashlib.sha1(url.encode()).hexdigest()


# ---------- endpoints ----------

class ResumeIn(BaseModel):
    filename: str = Field(max_length=255)
    data_b64: str = Field(max_length=8_000_000)


class ApplicationIn(BaseModel):
    url: str = Field(max_length=2000)
    title: str = Field("", max_length=2000)  # trimmed to fit below
    company: str = Field("", max_length=2000)  # trimmed to fit below
    location: str = Field("", max_length=2000)  # trimmed to fit below
    salary: str = Field("", max_length=2000)  # trimmed to fit below
    description: str = Field("", max_length=60_000)
    source: str = Field("", max_length=2000)  # trimmed to fit below
    status: str = "Applied"
    local_date: str | None = None
    resume: ResumeIn | None = None
    resume_id: int | None = None


def _resume_info(r: Resume | None) -> dict | None:
    return {"id": r.id, "filename": r.filename} if r else None


@router.get("/me")
def me(local_date: str | None = None, user: User = Depends(token_user), db: Session = Depends(get_db)):
    profile = db.get(Profile, user.id)
    today = pick_local_date(local_date, profile)
    return {
        "email": user.email,
        "today": applied_count(db, user.id, today),
        "daily_goal": profile.daily_goal if profile else 3,
        "dashboard_url": config.BASE_URL + "/dashboard",
        "default_resume": _resume_info(resume_mod.default_for(db, user.id)),
    }


@router.get("/resumes")
def list_resumes(user: User = Depends(token_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.uploaded_at.desc()))
    return [{"id": r.id, "filename": r.filename, "is_default": r.is_default} for r in rows]


@router.get("/status")
def status(url: str, user: User = Depends(token_user), db: Session = Depends(get_db)):
    key = source_key(normalize_url(url))
    item = db.scalar(select(Application).where(Application.user_id == user.id, Application.source_id == key))
    return {"tracked": item is not None, "status": item.status if item else None, "id": item.id if item else None}


@router.post("/applications")
def record_application(body: ApplicationIn, user: User = Depends(token_user), db: Session = Depends(get_db)):
    status = body.status if body.status in ("Applied", "Saved") else "Applied"
    url = normalize_url(body.url)
    key = source_key(url)
    profile = db.get(Profile, user.id)
    day = pick_local_date(body.local_date, profile)
    now = datetime.now(timezone.utc)

    # Which resume was sent: the uploaded file, a chosen stored one, or the default.
    resume: Resume | None = None
    if body.resume is not None:
        try:
            data = base64.b64decode(body.resume.data_b64, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(status_code=422, detail="Resume file couldn't be read.")
        try:
            resume, _ = resume_mod.store(db, user.id, body.resume.filename, data)
        except resume_mod.ResumeError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
    elif body.resume_id is not None:
        resume = db.get(Resume, body.resume_id)
        if resume is None or resume.user_id != user.id:
            raise HTTPException(status_code=404, detail="Resume not found.")

    description = jobs.clean_text(body.description)[:20_000]
    title = jobs.clean_text(body.title)[:300] or "Untitled role"
    item = db.scalar(select(Application).where(Application.user_id == user.id, Application.source_id == key))
    created = item is None
    if created:
        item = Application(user_id=user.id, source_id=key, url=url, title=title, status=status)
        db.add(item)
    # Fill in anything we didn't know yet; never wipe what the user edited.
    item.title = item.title if not created and item.title != "Untitled role" else title
    item.company = item.company or jobs.clean_text(body.company)[:300]
    item.location = item.location or jobs.clean_text(body.location)[:300]
    item.salary = item.salary or jobs.clean_text(body.salary)[:100]
    item.source = item.source or body.source.strip()[:60]
    if description and len(description) > len(item.description or ""):
        item.description = description
        item.skills = ", ".join(jobs.extract_skills(f"{title} {description}"))
    if status == "Applied" and item.status == "Saved":
        item.status = "Applied"
    if item.status != "Saved" and item.applied_on is None:
        item.applied_on = day
        item.applied_at = now
    if resume is not None:
        item.resume_id = resume.id
    elif item.status != "Saved" and item.resume_id is None:
        default = resume_mod.default_for(db, user.id)
        item.resume_id = default.id if default else None
    try:
        db.commit()
    except IntegrityError:  # the same page was recorded twice at the same moment
        db.rollback()
        item = db.scalar(select(Application).where(Application.user_id == user.id, Application.source_id == key))
        created = False

    used = db.get(Resume, item.resume_id) if item.resume_id else None
    return {
        "id": item.id,
        "created": created,
        "status": item.status,
        "title": item.title,
        "company": item.company,
        "resume": _resume_info(used),
        "today": applied_count(db, user.id, day),
        "daily_goal": profile.daily_goal if profile else 3,
        "app_url": f"{config.BASE_URL}/applications/{item.id}",
    }


@router.get("/todos")
def todos_for_reminder(user: User = Depends(token_user), db: Session = Depends(get_db)):
    """What the extension shows in the end-of-day reminder."""
    profile = db.get(Profile, user.id)
    today = user_today(profile)
    open_items = list(db.scalars(
        select(Todo).where(Todo.user_id == user.id, Todo.done.is_(False)).order_by(Todo.created_at)
    ))
    return {
        "open": [{"id": t.id, "text": t.text} for t in open_items],
        "reminder_time": (profile.reminder_time if profile else "") or "",
        "today": today.isoformat(),
        "applied_today": applied_count(db, user.id, today),
        "daily_goal": profile.daily_goal if profile else 3,
        "dashboard_url": f"{config.BASE_URL}/dashboard#todo",
    }
