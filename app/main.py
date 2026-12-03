import csv
import hmac
import re
import threading
import io
import json
import secrets
import zipfile
from collections import Counter
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import available_timezones

import bcrypt
import markdown
from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from . import api, config, gmail, jobs, sync
from . import resume as resume_mod
from .db import (
    EXPERIENCE_LEVELS,
    JOB_TYPES,
    STATUSES,
    ApiToken,
    Application,
    FEEDBACK_KINDS,
    EmailEvent,
    Feedback,
    GmailAccount,
    Profile,
    Resume,
    SessionLocal,
    Todo,
    User,
    get_db,
    init_db,
)

BASE = Path(__file__).parent
EXTENSION_DIR = BASE.parent / "extension"
TIMEZONES = available_timezones()
GUIDE_COOKIE = "nova_guide"
THEME_COOKIE = "nova_theme"
THEMES = ("light", "dark", "auto")  # Day, Night, match the computer


def _load_guide() -> tuple[str, str]:
    """The user guide is USER_GUIDE.md (also readable on GitHub), rendered once at start-up."""
    md = markdown.Markdown(extensions=["tables", "toc"], extension_configs={"toc": {"toc_depth": "2-2"}})
    html = md.convert((BASE.parent / "USER_GUIDE.md").read_text(encoding="utf-8"))
    # Image paths are relative to the repository (so they show on GitHub); in the app they're served from /static.
    html = html.replace('src="app/static/', 'src="/static/').replace("<img ", '<img loading="lazy" ')
    return _tag_os(html), _tag_os_toc(md.toc)


# Parts of the guide that only apply to one kind of computer. The guide page asks "Windows or Mac?" and hides the rest.
GUIDE_MAC_ONLY = "setting-up-on-a-mac-step-by-step"
GUIDE_WINDOWS_ONLY = "4-install-the-chrome-extension"


def _tag_os(html: str) -> str:
    out = []
    for part in re.split(r'(?=<h2 id=")', html):
        if part.startswith(f'<h2 id="{GUIDE_MAC_ONLY}"'):
            part = f'<section class="os-mac">{part}</section>'
        elif part.startswith(f'<h2 id="{GUIDE_WINDOWS_ONLY}"'):
            part = f'<section class="os-win">{part}</section>'
        out.append(part)
    html = "".join(out)
    # Side-by-side pictures: one column per computer.
    html = re.sub(r"<table>(\s*<thead>\s*<tr>\s*<th>Windows</th>\s*<th>Mac</th>)", r'<table class="os-table">\1', html)
    # Bullets that start with "Windows:" or "Mac:".
    html = html.replace("<li><strong>Windows:</strong>", '<li class="os-win"><strong>Windows:</strong>')
    html = html.replace("<li><strong>Mac:</strong>", '<li class="os-mac"><strong>Mac:</strong>')
    html = html.replace("<p>On a Mac the button says", '<p class="os-mac">On a Mac the button says')
    html = html.replace("<blockquote>\n<p><strong>On a Mac?</strong>", '<blockquote class="os-mac">\n<p><strong>On a Mac?</strong>')
    return html


def _tag_os_toc(toc: str) -> str:
    toc = toc.replace(f'<li><a href="#{GUIDE_MAC_ONLY}"', f'<li class="os-mac"><a href="#{GUIDE_MAC_ONLY}"')
    return toc.replace(f'<li><a href="#{GUIDE_WINDOWS_ONLY}"', f'<li class="os-win"><a href="#{GUIDE_WINDOWS_ONLY}"')


GUIDE_HTML, GUIDE_TOC = _load_guide()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    scheduler = sync.Scheduler()
    scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(title="Nova", lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=config.SECRET_KEY,
    same_site="lax",
    https_only=config.SECURE_COOKIES,
    max_age=60 * 60 * 24 * 14,
)
# The Chrome extension calls /api with a bearer token (no cookies), so allowing extension origins is safe.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"chrome-extension://[a-p]{32}",
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,
)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
app.include_router(api.router)
templates = Jinja2Templates(directory=BASE / "templates")


def _localtime(dt, tzname: str = "UTC", fmt: str = "%H:%M") -> str:
    """Show a stored UTC time in the user's own time zone."""
    if dt is None:
        return ""
    from datetime import timezone as _tz
    from zoneinfo import ZoneInfo

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=_tz.utc)
    try:
        dt = dt.astimezone(ZoneInfo(tzname or "UTC"))
    except Exception:
        pass
    return dt.strftime(fmt)


templates.env.filters["localtime"] = _localtime


def _asset(path: str) -> str:
    """/static URL with a short content hash, so browsers fetch the new file after each update."""
    import hashlib
    try:
        digest = hashlib.sha1((BASE / "static" / path).read_bytes()).hexdigest()[:10]
    except OSError:
        return f"/static/{path}"
    return f"/static/{path}?v={digest}"


templates.env.globals["asset"] = _asset


# ---------- helpers ----------

def flash(request: Request, message: str) -> None:
    request.session["flash"] = message


def render(request: Request, name: str, user: User | None = None, **ctx):
    alerts = 0
    if user is not None:
        with SessionLocal() as s:
            alerts = s.scalar(
                select(func.count()).select_from(EmailEvent).where(EmailEvent.user_id == user.id, EmailEvent.seen.is_(False))
            ) or 0
    ctx.update(user=user, flash=request.session.pop("flash", None), statuses=STATUSES, alerts=alerts,
               is_admin=is_admin(user), feedback_kinds=FEEDBACK_KINDS, theme=theme_of(request))
    return templates.TemplateResponse(request, name, ctx)


def theme_of(request: Request) -> str:
    value = request.cookies.get(THEME_COOKIE, "")
    return value if value in THEMES else "dark"  # Night by default, like the welcome page


def is_admin(user: User | None) -> bool:
    return bool(user and user.email.lower() in config.ADMIN_EMAILS)


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    uid = request.session.get("uid")
    user = db.get(User, uid) if uid else None
    if user is None:
        request.session.pop("uid", None)
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return user


def owned_application(app_id: int, user: User, db: Session) -> Application:
    item = db.get(Application, app_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(status_code=404)
    return item


def safe_url(url: str) -> str:
    url = (url or "").strip()
    return url if url.startswith(("https://", "http://")) else ""


def safe_back(back: str, default: str) -> str:
    # Only allow redirects to our own pages.
    return back if back.startswith(("/tracker", "/dashboard", "/applications/")) and not back.startswith("//") else default


def skill_key(s: str) -> str:
    return s.strip().lower()


def user_resumes(db: Session, user_id: int) -> list[Resume]:
    return list(db.scalars(select(Resume).where(Resume.user_id == user_id).order_by(Resume.uploaded_at.desc())))


def owned_resume_id(db: Session, user_id: int, value: str) -> int | None:
    try:
        rid = int(value)
    except (TypeError, ValueError):
        return None
    r = db.get(Resume, rid)
    return r.id if r and r.user_id == user_id else None


def parse_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


# ---------- auth ----------

@app.get("/")
def home(request: Request):
    return redirect("/dashboard" if request.session.get("uid") else "/welcome")


@app.get("/welcome")
def welcome(request: Request, db: Session = Depends(get_db)):
    uid = request.session.get("uid")
    return render(request, "welcome.html", user=db.get(User, uid) if uid else None)


@app.get("/signup")
def signup_form(request: Request):
    return render(request, "signup.html")


@app.post("/signup")
def signup(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    email = email.strip().lower()
    error = None
    if "@" not in email or len(email) > 255 or any(c.isspace() or ord(c) < 32 for c in email):
        error = "Enter a valid email address."
    elif not 8 <= len(password.encode()) <= 72:
        error = "Password must be 8 to 72 characters."
    elif db.scalar(select(User).where(User.email == email)):
        error = "An account with that email already exists. Log in instead."
    if error:
        return render(request, "signup.html", error=error, email=email)

    user = User(email=email, password_hash=bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
                last_login_at=datetime.now(timezone.utc), login_count=1)
    db.add(user)
    db.commit()
    request.session.clear()
    request.session["uid"] = user.id
    return redirect("/profile?welcome=1")


@app.get("/login")
def login_form(request: Request):
    return render(request, "login.html")


@app.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    pw = password.encode()
    if user is None or len(pw) > 72 or not bcrypt.checkpw(pw, user.password_hash.encode()):
        return render(request, "login.html", error="Wrong email or password.", email=email)
    user.last_login_at = datetime.now(timezone.utc)
    user.login_count = (user.login_count or 0) + 1
    db.commit()
    request.session.clear()
    request.session["uid"] = user.id
    return redirect("/dashboard" if db.get(Profile, user.id) else "/profile?welcome=1")


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return redirect("/login")


# ---------- profile ----------

@app.get("/profile")
def profile_form(
    request: Request,
    welcome: int = 0,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.get(Profile, user.id) or Profile(country=config.DEFAULT_COUNTRY, daily_goal=3, job_type="Full-time")
    mine = {skill_key(s) for s in profile.skill_list}
    known = {skill_key(s) for s in jobs.SKILL_PATTERNS}
    resumes = user_resumes(db, user.id)
    used = Counter(
        db.scalars(select(Application.resume_id).where(Application.user_id == user.id, Application.resume_id.is_not(None)))
    )
    tokens = list(db.scalars(select(ApiToken).where(ApiToken.user_id == user.id).order_by(ApiToken.created_at.desc())))
    return render(
        request,
        "profile.html",
        user=user,
        profile=profile,
        welcome=bool(welcome) or db.get(Profile, user.id) is None,
        my_skills=mine,
        all_skills=list(jobs.SKILL_PATTERNS),
        other_skills=", ".join(s for s in profile.skill_list if skill_key(s) not in known),
        resumes=resumes,
        resume_use=used,
        tokens=tokens,
        new_code=request.session.pop("new_code", None),
        gmail_account=db.get(GmailAccount, user.id),
        gmail_enabled=config.GMAIL_ENABLED,
        countries=config.COUNTRIES,
        levels=EXPERIENCE_LEVELS,
        job_types=JOB_TYPES,
    )


@app.post("/profile")
async def save_profile(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    form = await request.form()
    target_role = str(form.get("target_role", "")).strip()[:200]
    if not target_role:
        flash(request, "Tell us the role you're looking for.")
        return redirect("/profile?welcome=1")

    picked = [s for s in form.getlist("skills") if s in jobs.SKILL_PATTERNS]
    extra = [s.strip()[:40] for s in str(form.get("other_skills", "")).split(",") if s.strip()]
    seen, skills = set(), []
    for s in picked + extra:
        if skill_key(s) not in seen:
            seen.add(skill_key(s))
            skills.append(s)

    country = str(form.get("country", ""))
    level = str(form.get("experience_level", ""))
    job_type = str(form.get("job_type", ""))
    try:
        goal = min(max(int(form.get("daily_goal", 3)), 1), 50)
    except ValueError:
        goal = 3

    profile = db.get(Profile, user.id)
    is_new = profile is None
    if is_new:
        profile = Profile(user_id=user.id)
        db.add(profile)
    profile.full_name = str(form.get("full_name", "")).strip()[:120]
    profile.target_role = target_role
    profile.experience_level = level if level in EXPERIENCE_LEVELS else ""
    profile.job_type = job_type if job_type in JOB_TYPES else "Any"
    profile.country = country if country in config.COUNTRIES else config.DEFAULT_COUNTRY
    profile.location = str(form.get("location", "")).strip()[:200]
    profile.open_to_remote = form.get("open_to_remote") == "on"
    profile.daily_goal = goal
    if "reminder_time" in form:  # an empty value turns the reminder off; a missing field leaves it alone
        reminder = str(form.get("reminder_time", "")).strip()
        profile.reminder_time = reminder if re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", reminder) else ""
    elif is_new:
        profile.reminder_time = "18:00"
    tz = str(form.get("timezone", ""))
    if tz in TIMEZONES:
        profile.timezone = tz
    try:
        pay = int(str(form.get("expected_pay", "")).replace(",", "").strip() or 0)
    except ValueError:
        pay = 0
    profile.expected_pay = pay if 0 < pay < 10_000_000 else None
    profile.pay_period = "hour" if form.get("pay_period") == "hour" else "year"

    # Optional resume uploads: add them to the library and pick up the skills found in them.
    message = None
    for upload in form.getlist("resume"):
        if not getattr(upload, "filename", ""):
            continue
        data = await upload.read(resume_mod.MAX_BYTES + 1)
        try:
            row, _ = resume_mod.store(db, user.id, upload.filename, data)
        except resume_mod.ResumeError as exc:
            message = str(exc)
            continue
        found = [s for s in jobs.extract_skills(row.text) if skill_key(s) not in seen]
        seen.update(skill_key(s) for s in found)
        skills += found
        message = (f"Resume saved. Found and added these skills from it: {', '.join(found)}." if found
                   else "Resume saved." if row.text else
                   "Resume saved, but we couldn't read text from it (scanned PDF?). Pick your skills by hand.")
    profile.skills = ", ".join(skills)
    db.commit()
    if is_new:
        flash(request, "You're all set! Install the Chrome extension below and your applications will record themselves.")
        return redirect("/profile#extension")
    flash(request, message or "Profile saved.")
    return redirect("/profile" if message and "Resume saved" not in message else "/dashboard")


# ---------- resumes ----------

@app.post("/resumes")
async def upload_resumes(
    request: Request,
    files: list[UploadFile],
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    added, errors = 0, []
    for f in files:
        if not f.filename:
            continue
        try:
            _, created = resume_mod.store(db, user.id, f.filename, await f.read(resume_mod.MAX_BYTES + 1))
            added += created
        except resume_mod.ResumeError as exc:
            errors.append(f"{f.filename}: {exc}")
    db.commit()
    flash(request, "; ".join(errors) if errors else f"{added} resume{'s' if added != 1 else ''} added.")
    return redirect("/profile#resumes")


@app.get("/resumes/{resume_id}")
def download_resume(resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Resume, resume_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404)
    safe_name = "".join(c for c in row.filename if c.isalnum() or c in "._- ") or "resume"
    return Response(
        row.data,
        media_type=row.content_type,
        headers={"Content-Disposition": f'inline; filename="{safe_name}"', "X-Content-Type-Options": "nosniff"},
    )


@app.post("/resumes/{resume_id}/default")
def make_default_resume(request: Request, resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Resume, resume_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404)
    for r in db.scalars(select(Resume).where(Resume.user_id == user.id)):
        r.is_default = r.id == row.id
    db.commit()
    flash(request, f"{row.filename} is now your default resume.")
    return redirect("/profile#resumes")


@app.post("/resumes/{resume_id}/delete")
def delete_resume(request: Request, resume_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Resume, resume_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404)
    for a in db.scalars(select(Application).where(Application.resume_id == row.id)):
        a.resume_id = None
    was_default = row.is_default
    db.delete(row)
    db.flush()
    if was_default:
        newest = db.scalar(select(Resume).where(Resume.user_id == user.id).order_by(Resume.uploaded_at.desc()))
        if newest:
            newest.is_default = True
    db.commit()
    flash(request, f"Removed {row.filename}.")
    return redirect("/profile#resumes")


# ---------- Chrome extension ----------

@app.post("/extension/connect")
def extension_connect(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    token = api.new_token(db, user.id)
    db.commit()
    # Shown once on the next page load; only a hash is kept.
    request.session["new_code"] = api.connection_code(token)
    return redirect("/profile#extension")


@app.post("/extension/tokens/{token_id}/revoke")
def extension_revoke(request: Request, token_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(ApiToken, token_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=404)
    db.delete(row)
    db.commit()
    flash(request, "Extension disconnected.")
    return redirect("/profile#extension")


@app.get("/extension.zip")
def extension_zip():
    """The Chrome extension, pre-set to this server's address."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(EXTENSION_DIR.rglob("*")):
            if path.is_file():
                z.write(path, Path("nova-extension") / path.relative_to(EXTENSION_DIR))
        z.writestr("nova-extension/server.json", json.dumps({"app_url": config.BASE_URL}))
    return Response(
        buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="nova-extension.zip"'},
    )


# ---------- dashboard ----------

@app.get("/dashboard")
def dashboard(
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.get(Profile, user.id)
    if profile is None:
        return redirect("/profile?welcome=1")

    items = list(
        db.scalars(select(Application).where(Application.user_id == user.id).order_by(Application.updated_at.desc()))
    )
    counts = Counter(a.status for a in items)
    applied = [a for a in items if a.status != "Saved"]
    responded = counts["Interview"] + counts["Offer"] + counts["Rejected"]
    today = api.user_today(profile)
    # Open to-dos (they carry over) plus the ones ticked off today.
    todos = list(db.scalars(
        select(Todo).where(Todo.user_id == user.id, (Todo.done.is_(False)) | (Todo.done_on == today))
        .order_by(Todo.done, Todo.created_at)
    ))

    # Applications sent per day, last 14 days.
    per_day = Counter(a.applied_on for a in applied if a.applied_on)
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    daily = [{"day": d, "count": per_day.get(d, 0)} for d in days]
    day_max = max([d["count"] for d in daily] + [profile.daily_goal, 1])
    done_today = per_day.get(today, 0)
    this_week = sum(per_day.get(today - timedelta(days=i), 0) for i in range(7))
    this_month = sum(n for d, n in per_day.items() if (d.year, d.month) == (today.year, today.month))
    # Days in a row with at least one application (today counts once it has one).
    start = today if done_today else today - timedelta(days=1)
    streak = 0
    while per_day.get(start - timedelta(days=streak), 0):
        streak += 1

    # Skills employers asked for across the jobs you applied to, vs your skills.
    mine = {skill_key(s) for s in profile.skill_list}
    demand = Counter(s.strip() for a in items for s in a.skills.split(",") if s.strip())
    top_skills = [{"name": s, "count": n, "have": skill_key(s) in mine} for s, n in demand.most_common(10)]
    skill_max = max([s["count"] for s in top_skills] + [1])

    follow_ups = [a for a in items if a.status == "Applied" and a.applied_on and a.applied_on <= today - timedelta(days=7)]

    pipeline = [{"status": st, "count": counts.get(st, 0)} for st in STATUSES]
    pipe_max = max([p["count"] for p in pipeline] + [1])

    resumes = {r.id: r for r in user_resumes(db, user.id)}
    today_items = sorted((a for a in applied if a.applied_on == today),
                         key=lambda a: a.applied_at or a.created_at, reverse=True)
    extension_connected = (db.scalar(
        select(func.count()).select_from(ApiToken).where(ApiToken.user_id == user.id)
    ) or 0) > 0

    # Email updates: changes made from the inbox that the user hasn't reviewed yet.
    account = db.get(GmailAccount, user.id)
    if account and config.GMAIL_ENABLED and sync.is_stale(account):
        sync.sync_one_in_background(user.id)  # the app may have been asleep (free hosting)
    by_id = {a.id: a for a in items}
    updates = [
        (e, by_id.get(e.application_id))
        for e in db.scalars(
            select(EmailEvent)
            .where(EmailEvent.user_id == user.id, EmailEvent.seen.is_(False))
            .order_by(EmailEvent.created_at.desc())
        )
    ]
    return render(
        request,
        "dashboard.html",
        user=user,
        profile=profile,
        updates=[(e, a) for e, a in updates if a is not None],
        gmail_account=account,
        gmail_enabled=config.GMAIL_ENABLED,
        extension_connected=extension_connected,
        total=len(items),
        applied_count=len(applied),
        interviews=counts["Interview"] + counts["Offer"],
        offers=counts["Offer"],
        response_rate=round(100 * responded / len(applied)) if applied else None,
        done_today=done_today,
        this_week=this_week,
        this_month=this_month,
        streak=streak,
        goal_pct=min(100, round(100 * done_today / profile.daily_goal)),
        daily=daily,
        day_max=day_max,
        today_items=today_items,
        resumes=resumes,
        pipeline=pipeline,
        pipe_max=pipe_max,
        top_skills=top_skills,
        skill_max=skill_max,
        missing_skills=[s["name"] for s in top_skills if not s["have"]][:5],
        follow_ups=follow_ups[:5],
        today=today,
        guide_hidden=request.cookies.get(GUIDE_COOKIE) == "hidden",
        todos=todos,
        todo_open=sum(1 for t in todos if not t.done),
        reminder_due=api.reminder_due(profile),
    )


# ---------- to-do list ----------

def owned_todo(todo_id: int, user: User, db: Session) -> Todo:
    item = db.get(Todo, todo_id)
    if item is None or item.user_id != user.id:
        raise HTTPException(status_code=404)
    return item


@app.post("/todos")
def add_todo(text: str = Form(""), user: User = Depends(current_user), db: Session = Depends(get_db)):
    text = " ".join(text.split())[:300]
    if text:
        db.add(Todo(user_id=user.id, text=text, created_on=api.user_today(db.get(Profile, user.id))))
        db.commit()
    return redirect("/dashboard#todo")


@app.post("/todos/{todo_id}/toggle")
def toggle_todo(todo_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = owned_todo(todo_id, user, db)
    item.done = not item.done
    item.done_on = api.user_today(db.get(Profile, user.id)) if item.done else None
    db.commit()
    return redirect("/dashboard#todo")


@app.post("/todos/{todo_id}/delete")
def delete_todo(todo_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned_todo(todo_id, user, db))
    db.commit()
    return redirect("/dashboard#todo")


@app.post("/todos/clear-done")
def clear_done_todos(user: User = Depends(current_user), db: Session = Depends(get_db)):
    for item in db.scalars(select(Todo).where(Todo.user_id == user.id, Todo.done.is_(True))):
        db.delete(item)
    db.commit()
    return redirect("/dashboard#todo")


# ---------- feedback ----------

FEEDBACK_PAGES = ("/dashboard", "/tracker", "/profile", "/guide", "/applications/")


def feedback_recipients() -> list[str]:
    """Every piece of feedback goes to FEEDBACK_EMAIL, plus any admins."""
    return sorted({e.lower() for e in [config.FEEDBACK_EMAIL, *config.ADMIN_EMAILS] if e})


def _email_feedback(item: Feedback) -> None:
    stars = ("★" * item.rating + "☆" * (5 - item.rating) + f" ({item.rating}/5)\n") if item.rating else ""
    preview = (item.message or "(no message, rating only)").splitlines()[0][:60]
    body = (
        f"New {item.kind.lower()} on Nova\n\n"
        f"From: {item.email or 'a user'}\n"
        f"Page: {item.page or '-'}\n"
        f"{('Rating: ' + stars) if stars else ''}\n"
        f"{item.message or '(no message, rating only)'}\n\n"
        f"Reply to this email to answer {item.email or 'them'} directly.\n"
        f"All feedback: {config.BASE_URL}/admin/feedback\n"
    )
    for to in feedback_recipients():
        sync.send_mail(to, f"Nova {item.kind.lower()}: {preview}", body, reply_to=item.email or "")


@app.post("/feedback")
def send_feedback(
    request: Request,
    kind: str = Form("Idea"),
    rating: str = Form(""),
    message: str = Form(""),
    page: str = Form(""),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    message = message.strip()[:4000]
    stars = int(rating) if rating.isdigit() and 1 <= int(rating) <= 5 else None
    back = page if page.startswith(FEEDBACK_PAGES) and not page.startswith("//") else "/dashboard"
    if not message and stars is None:
        flash(request, "Write a message or pick a star rating, then send again.")
        return redirect(back)
    item = Feedback(user_id=user.id, email=user.email, kind=kind if kind in FEEDBACK_KINDS else "Other",
                    rating=stars, message=message, page=page[:200])
    db.add(item)
    db.commit()
    if sync.mail_enabled() and feedback_recipients():
        threading.Thread(target=_email_feedback, args=(item,), daemon=True).start()
    flash(request, "Thanks for your feedback! It goes straight to the Nova team.")
    return redirect(back)


def admin_user(user: User = Depends(current_user)) -> User:
    if not is_admin(user):
        raise HTTPException(status_code=404)
    return user


@app.get("/admin/feedback")
def admin_feedback(request: Request, show: str = "open", user: User = Depends(admin_user), db: Session = Depends(get_db)):
    items = list(db.scalars(select(Feedback).order_by(Feedback.created_at.desc())))
    ratings = [f.rating for f in items if f.rating]
    shown = [f for f in items if not f.resolved] if show == "open" else items
    return render(
        request, "admin_feedback.html", user=user, items=shown, show=show,
        total=len(items), open_count=sum(1 for f in items if not f.resolved),
        avg_rating=round(sum(ratings) / len(ratings), 1) if ratings else None, rating_count=len(ratings),
        kind_counts=Counter(f.kind for f in items),
    )


@app.post("/admin/feedback/{item_id}/resolve")
def resolve_feedback(item_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    item = db.get(Feedback, item_id)
    if item is None:
        raise HTTPException(status_code=404)
    item.resolved = not item.resolved
    db.commit()
    return redirect("/admin/feedback")


# ---------- admin: who has signed up (private to admins) ----------

SHEET_COLUMNS = ["#", "Email", "Name", "Looking for", "Signed up (UTC)", "Last login (UTC)", "Times logged in",
                 "Applications recorded", "Profile done"]


def _naive(dt):
    return dt.replace(tzinfo=None) if dt else None


def signup_rows(db: Session) -> list[list]:
    counts = dict(db.execute(
        select(Application.user_id, func.count()).where(Application.status != "Saved").group_by(Application.user_id)
    ).all())
    profiles = {p.user_id: p for p in db.scalars(select(Profile))}
    rows = []
    for i, u in enumerate(db.scalars(select(User).order_by(User.created_at, User.id)), start=1):
        p = profiles.get(u.id)
        rows.append([i, u.email, (p.full_name if p else "") or "", (p.target_role if p else "") or "",
                     _naive(u.created_at), _naive(u.last_login_at), u.login_count or 0, counts.get(u.id, 0),
                     "Yes" if p else "No"])
    return rows


def signups_xlsx(rows: list[list]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Sign-ups"
    ws.append(SHEET_COLUMNS)
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0F1A35")
    for col, width in zip("ABCDEFGHI", (5, 34, 22, 26, 19, 19, 15, 21, 13)):
        ws.column_dimensions[col].width = width
    for r in ws.iter_rows(min_row=2, min_col=5, max_col=6):
        for cell in r:
            cell.number_format = "yyyy-mm-dd hh:mm"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def sheet_link(request: Request) -> str:
    return f"{config.BASE_URL}/admin/signups.csv?key={config.ADMIN_SHEET_KEY}" if config.ADMIN_SHEET_KEY else ""


@app.get("/admin/users")
def admin_users(request: Request, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    rows = signup_rows(db)
    week = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)  # stored times are UTC
    return render(
        request, "admin_users.html", user=user, rows=rows, total=len(rows),
        new_week=sum(1 for r in rows if r[4] and r[4] >= week),
        active_week=sum(1 for r in rows if r[5] and r[5] >= week),
        with_apps=sum(1 for r in rows if r[7]), sheet_link=sheet_link(request),
    )


@app.get("/admin/users.xlsx")
def admin_users_xlsx(user: User = Depends(admin_user), db: Session = Depends(get_db)):
    return Response(
        signups_xlsx(signup_rows(db)),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="nova-signups-{date.today()}.xlsx"',
                 "Cache-Control": "no-store"},
    )


@app.get("/admin/signups.csv")
def admin_signups_feed(key: str = "", db: Session = Depends(get_db)):
    """Live feed for Excel (Data > From Web). Only works with the secret ADMIN_SHEET_KEY."""
    if not config.ADMIN_SHEET_KEY or not hmac.compare_digest(key.encode(), config.ADMIN_SHEET_KEY.encode()):
        raise HTTPException(status_code=404)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(SHEET_COLUMNS)
    for r in signup_rows(db):
        w.writerow([v.strftime("%Y-%m-%d %H:%M") if isinstance(v, datetime) else v for v in r])
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})


# ---------- appearance ----------

@app.post("/theme")
def set_theme(theme: str = Form(""), back: str = Form("/dashboard")):
    # Day / Night mode. Normally set instantly in the browser; this is the no-JavaScript path.
    own_page = back.startswith("/") and not back.startswith(("//", "/\\"))  # never redirect off-site
    resp = redirect(back if own_page else "/dashboard")
    if theme in THEMES:
        resp.set_cookie(THEME_COOKIE, theme, max_age=60 * 60 * 24 * 365, samesite="lax")
    return resp


# ---------- user guide ----------

@app.get("/guide")
def guide(request: Request, db: Session = Depends(get_db)):
    uid = request.session.get("uid")
    user = db.get(User, uid) if uid else None
    return render(request, "guide.html", user=user, guide_html=GUIDE_HTML, guide_toc=GUIDE_TOC)


@app.post("/guide/{action}")
def guide_card(action: str, user: User = Depends(current_user)):
    # Shrinks (or brings back) the "Getting started" card on the dashboard.
    if action not in ("hide", "show"):
        raise HTTPException(status_code=404)
    resp = redirect("/dashboard")
    if action == "hide":
        resp.set_cookie(GUIDE_COOKIE, "hidden", max_age=60 * 60 * 24 * 365, samesite="lax", httponly=True)
    else:
        resp.delete_cookie(GUIDE_COOKIE)
    return resp


# ---------- monthly record ----------

def month_start(d: date) -> date:
    return d.replace(day=1)


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    return date(y, m + 1, 1)


def parse_month(value: str) -> date | None:
    try:
        y, m = value.split("-")
        return date(int(y), int(m), 1)
    except (ValueError, AttributeError):
        return None


@app.get("/monthly")
def monthly(
    request: Request,
    month: str = "",
    day: str = "",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.get(Profile, user.id)
    if profile is None:
        return redirect("/profile?welcome=1")
    today = api.user_today(profile)
    this_month = month_start(today)
    picked = parse_date(day)
    if picked and picked > today:
        picked = None
    first = parse_month(month) or (month_start(picked) if picked else this_month)
    first = min(first, this_month)  # nothing to show in the future
    nxt = add_months(first, 1)
    goal = max(1, profile.daily_goal or 1)

    applied = [
        a for a in db.scalars(select(Application).where(Application.user_id == user.id, Application.applied_on.is_not(None)))
        if a.status != "Saved"
    ]
    per_day = Counter(a.applied_on for a in applied)
    per_month = Counter(month_start(a.applied_on) for a in applied)
    in_month = [a for a in applied if first <= a.applied_on < nxt]

    # Calendar grid, weeks starting on Sunday. None = padding before the 1st / after the last day.
    days_in_month = (nxt - first).days
    lead = (first.weekday() + 1) % 7
    cells: list[dict | None] = [None] * lead
    for i in range(days_in_month):
        d = first + timedelta(days=i)
        n = per_day.get(d, 0)
        level = 0 if n == 0 else 3 if n >= goal else 2 if n * 2 >= goal else 1
        cells.append({"day": d, "count": n, "level": level, "goal": n >= goal, "future": d > today, "today": d == today})
    cells += [None] * (-len(cells) % 7)
    weeks = [cells[i:i + 7] for i in range(0, len(cells), 7)]

    total = len(in_month)
    elapsed = days_in_month if first < this_month else today.day  # days so far this month
    active = sum(1 for c in cells if c and c["count"])
    best = max((c for c in cells if c and c["count"]), key=lambda c: c["count"], default=None)
    prev_total = per_month.get(add_months(first, -1), 0)
    statuses = Counter(a.status for a in in_month)

    # The day someone clicked (today by default in the current month): its applications and the files sent.
    if picked is None or month_start(picked) != first:
        picked = today if first == this_month else None
    day_items = sorted((a for a in in_month if a.applied_on == picked),
                       key=lambda a: a.applied_at or a.created_at, reverse=True) if picked else []
    resumes = {r.id: r for r in user_resumes(db, user.id)}
    files = Counter(a.resume_id for a in day_items if a.resume_id in resumes)
    day_files = [{"resume": resumes[rid], "count": n} for rid, n in files.most_common()]
    no_file = sum(1 for a in day_items if a.resume_id not in resumes)

    # Every month since the first application (at least the last 12), newest first.
    oldest = min(per_month) if per_month else this_month
    start = min(oldest, add_months(this_month, -11))
    history, m = [], this_month
    while m >= start:
        history.append({"month": m, "count": per_month.get(m, 0)})
        m = add_months(m, -1)
    history_max = max([h["count"] for h in history] + [1])

    # Every application in the month, grouped by day (newest day first).
    month_groups: dict = {}
    for a in sorted(in_month, key=lambda a: (a.applied_on, a.applied_at or a.created_at), reverse=True):
        month_groups.setdefault(a.applied_on, []).append(a)

    return render(
        request,
        "monthly.html",
        user=user,
        profile=profile,
        first=first,
        today=today,
        prev_month=add_months(first, -1) if add_months(first, -1) >= add_months(oldest, -1) else None,
        next_month=nxt if nxt <= this_month else None,
        is_current=first == this_month,
        weeks=weeks,
        total=total,
        prev_total=prev_total,
        prev_label=add_months(first, -1).strftime("%B"),
        picked=picked,
        day_items=day_items,
        day_files=day_files,
        no_file=no_file,
        resumes=resumes,
        elapsed=elapsed,
        active=active,
        goal_days=sum(1 for c in cells if c and c["goal"]),
        best=best,
        per_active_day=round(total / active, 1) if active else 0,
        responses=statuses["Interview"] + statuses["Offer"],
        history=history,
        history_max=history_max,
        month_groups=list(month_groups.items()),
        all_time=len(applied),
        since=oldest if per_month else None,
        goal=goal,
    )


# ---------- tracker ----------

@app.get("/tracker")
def tracker(
    request: Request,
    status: str = "",
    day: str = "",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.get(Profile, user.id)
    today = api.user_today(profile)
    items = list(db.scalars(select(Application).where(Application.user_id == user.id)))
    # Only the current day here; the whole history lives on the Monthly page.
    picked = parse_date(day) or today
    picked = min(picked, today)
    on_day = [a for a in items if a.applied_on == picked or (a.applied_on is None and picked == today)]
    counts = Counter(a.status for a in on_day)
    shown = [a for a in on_day if a.status == status] if status in STATUSES else on_day
    # Group by the day applied, newest first; jobs only saved (no date) at the end.
    groups: dict = {}
    for a in shown:
        groups.setdefault(a.applied_on, []).append(a)
    for rows in groups.values():
        rows.sort(key=lambda a: a.applied_at or a.created_at, reverse=True)
    ordered = sorted(groups.items(), key=lambda kv: (kv[0] is None, -(kv[0].toordinal() if kv[0] else 0)))
    resume_list = user_resumes(db, user.id)
    return render(
        request,
        "tracker.html",
        user=user,
        groups=ordered,
        shown=len(shown),
        counts=counts,
        total=len(on_day),
        all_time=sum(1 for a in items if a.applied_on),
        current=status if status in STATUSES else "",
        day=picked,
        today=today,
        resumes={r.id: r for r in resume_list},
        resume_list=resume_list,
    )


@app.post("/applications/add")
def add_manual(
    request: Request,
    title: str = Form(...),
    company: str = Form(""),
    location: str = Form(""),
    url: str = Form(""),
    salary: str = Form(""),
    status: str = Form("Applied"),
    applied_on: str = Form(""),
    notes: str = Form(""),
    resume_id: str = Form(""),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    status = status if status in STATUSES else "Saved"
    profile = db.get(Profile, user.id)
    default = resume_mod.default_for(db, user.id)
    rid = owned_resume_id(db, user.id, resume_id) or (default.id if default and status != "Saved" else None)
    item = Application(
        user_id=user.id,
        title=title.strip()[:300] or "Untitled role",
        company=company.strip()[:300],
        location=location.strip()[:300],
        url=safe_url(url)[:2000],
        salary=salary.strip()[:100],
        status=status,
        applied_on=parse_date(applied_on) or (api.user_today(profile) if status != "Saved" else None),
        notes=notes.strip(),
        source="Added by hand",
        resume_id=rid,
    )
    db.add(item)
    db.commit()
    flash(request, f"Added: {item.title}")
    return redirect("/tracker")


@app.post("/applications/{app_id}/status")
def set_status(
    request: Request,
    app_id: int,
    status: str = Form(...),
    back: str = Form("/tracker"),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    item = owned_application(app_id, user, db)
    if status in STATUSES:
        item.status = status
        if status != "Saved" and item.applied_on is None:
            item.applied_on = api.user_today(db.get(Profile, user.id))
        db.commit()
    return redirect(safe_back(back, "/tracker"))


@app.get("/applications/{app_id}")
def edit_form(
    request: Request,
    app_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    history = list(
        db.scalars(
            select(EmailEvent).where(EmailEvent.application_id == app_id, EmailEvent.user_id == user.id)
            .order_by(EmailEvent.created_at.desc())
        )
    )
    item = owned_application(app_id, user, db)
    return render(request, "edit.html", user=user, item=item, history=history,
                  resume_list=user_resumes(db, user.id))


@app.post("/applications/{app_id}")
def edit(
    request: Request,
    app_id: int,
    title: str = Form(...),
    company: str = Form(""),
    location: str = Form(""),
    url: str = Form(""),
    salary: str = Form(""),
    status: str = Form("Saved"),
    applied_on: str = Form(""),
    notes: str = Form(""),
    resume_id: str = Form(""),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    item = owned_application(app_id, user, db)
    item.resume_id = owned_resume_id(db, user.id, resume_id)
    item.title = title.strip()[:300] or item.title
    item.company = company.strip()[:300]
    item.location = location.strip()[:300]
    item.url = safe_url(url)[:2000]
    item.salary = salary.strip()[:100]
    item.status = status if status in STATUSES else item.status
    item.applied_on = parse_date(applied_on)
    item.notes = notes.strip()
    db.commit()
    flash(request, f"Updated: {item.title}")
    return redirect("/tracker")


@app.post("/applications/{app_id}/delete")
def delete(
    request: Request,
    app_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    item = owned_application(app_id, user, db)
    db.delete(item)
    db.commit()
    flash(request, f"Deleted: {item.title}")
    return redirect("/tracker")


@app.get("/tracker/export.csv")
def export_csv(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.scalars(
        select(Application).where(Application.user_id == user.id)
        .order_by(Application.applied_on.desc().nulls_last(), Application.created_at.desc())
    )
    buf = io.StringIO()
    w = csv.writer(buf)
    resumes = {r.id: r.filename for r in user_resumes(db, user.id)}
    w.writerow(["Applied on", "Title", "Company", "Location", "Status", "Pay", "Resume sent", "Source", "Skills",
                "Link", "Notes", "Recorded on"])
    for a in items:
        row = [a.applied_on or "", a.title, a.company, a.location, a.status, a.salary, resumes.get(a.resume_id, ""),
               a.source, a.skills, a.url, a.notes, a.created_at.date() if a.created_at else ""]
        # Stop spreadsheet apps from running cells as formulas.
        w.writerow(["'" + str(v) if str(v)[:1] in "=+-@" else v for v in row])
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="job-applications.csv"'},
    )


# ---------- Gmail ----------

@app.get("/gmail/connect")
def gmail_connect(request: Request, user: User = Depends(current_user)):
    if not config.GMAIL_ENABLED:
        flash(request, "Gmail isn't set up on this server yet (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET).")
        return redirect("/profile")
    state = secrets.token_urlsafe(24)
    request.session["gmail_state"] = state
    return RedirectResponse(gmail.auth_url(state, login_hint=user.email), status_code=303)


@app.get("/gmail/callback")
def gmail_callback(
    request: Request,
    state: str = "",
    code: str = "",
    error: str = "",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    expected = request.session.pop("gmail_state", None)
    if not expected or not secrets.compare_digest(state, expected):
        flash(request, "Gmail connection expired. Please try again.")
        return redirect("/profile")
    if error or not code:
        flash(request, "Gmail wasn't connected.")
        return redirect("/profile")
    try:
        tokens = gmail.exchange_code(code)
        client = gmail.GmailClient(tokens["refresh_token"])
        try:
            address = client.profile_email()
        finally:
            client.close()
    except gmail.GmailError as exc:
        flash(request, str(exc))
        return redirect("/profile")

    account = db.get(GmailAccount, user.id) or GmailAccount(user_id=user.id)
    account.email = address[:255]
    account.refresh_token_enc = gmail.encrypt(tokens["refresh_token"])
    account.last_error = ""
    account.last_checked = None  # first check looks back 30 days
    db.add(account)
    db.commit()
    sync.sync_one_in_background(user.id)
    flash(request, f"Gmail connected ({address}). We're checking the last 30 days for replies now.")
    return redirect("/dashboard")


@app.post("/gmail/disconnect")
def gmail_disconnect(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    account = db.get(GmailAccount, user.id)
    if account:
        try:
            gmail.revoke(gmail.decrypt(account.refresh_token_enc))
        except gmail.GmailError:
            pass
        db.delete(account)
        db.commit()
        flash(request, "Gmail disconnected. We no longer have access to your inbox.")
    return redirect("/profile")


@app.post("/gmail/sync")
def gmail_sync_now(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    account = db.get(GmailAccount, user.id)
    if account is None or not config.GMAIL_ENABLED:
        return redirect("/profile")
    events = sync.sync_account_and_notify(db, account)
    if account.last_error:
        flash(request, account.last_error)
    else:
        flash(request, f"Inbox checked: {len(events)} application{'s' if len(events) != 1 else ''} updated.")
    return redirect("/dashboard")


@app.post("/updates/{event_id}/undo")
def undo_update(request: Request, event_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    event = db.get(EmailEvent, event_id)
    if event is None or event.user_id != user.id:
        raise HTTPException(status_code=404)
    item = db.get(Application, event.application_id) if event.application_id else None
    if item is not None and not event.undone and item.status == event.new_status:
        item.status = event.old_status
        flash(request, f"Undone: {item.title} is back to {event.old_status}.")
    event.undone = True
    event.seen = True
    db.commit()
    return redirect("/dashboard")


@app.post("/updates/{event_id}/ok")
def accept_update(event_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    event = db.get(EmailEvent, event_id)
    if event is None or event.user_id != user.id:
        raise HTTPException(status_code=404)
    event.seen = True
    db.commit()
    return redirect("/dashboard")


@app.post("/updates/ok-all")
def accept_all(user: User = Depends(current_user), db: Session = Depends(get_db)):
    for e in db.scalars(select(EmailEvent).where(EmailEvent.user_id == user.id, EmailEvent.seen.is_(False))):
        e.seen = True
    db.commit()
    return redirect("/dashboard")


@app.post("/cron/sync")
def cron_sync(x_cron_secret: str = Header("")):
    if not config.CRON_SECRET or not secrets.compare_digest(x_cron_secret, config.CRON_SECRET):
        raise HTTPException(status_code=403)
    return {"updated": sync.sync_all()}


@app.get("/healthz")
def healthz():
    return {"ok": True}
