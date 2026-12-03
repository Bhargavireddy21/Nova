import os

from dotenv import load_dotenv

load_dotenv()


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if os.getenv("RENDER") and not url.startswith(("postgres://", "postgresql")):
        # Render's free disk is wiped on every deploy, so a SQLite file there would lose everyone's data.
        raise RuntimeError("Set DATABASE_URL to a Postgres URL (e.g. from neon.tech) in Render's Environment settings.")
    url = url or "sqlite:///./jobhunt.db"
    # Hosted Postgres providers hand out postgres:// or postgresql:// URLs;
    # SQLAlchemy needs the driver named to use psycopg 3.
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-insecure-key")
DATABASE_URL = _database_url()
DEFAULT_COUNTRY = os.getenv("DEFAULT_COUNTRY", "ca")
SECURE_COOKIES = os.getenv("SECURE_COOKIES", "false").lower() == "true"

# Public address of the app, used for the Google sign-in redirect and links in emails.
# On Render it defaults to the service's own https://<name>.onrender.com address.
BASE_URL = (os.getenv("BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "http://127.0.0.1:8000").rstrip("/")

# Gmail connection (Google Cloud OAuth client, type "Web application").
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GMAIL_ENABLED = bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)
# Minutes between automatic inbox checks; 0 turns the background checker off.
SYNC_MINUTES = int(os.getenv("SYNC_MINUTES", "15"))
# Optional: lets an outside scheduler (e.g. cron-job.org) trigger a check with header X-Cron-Secret.
CRON_SECRET = os.getenv("CRON_SECRET", "")

# Optional SMTP settings for "your application status changed" emails.
# Email over HTTPS with Resend (resend.com). Use this on Render's free plan, which blocks SMTP ports.
# Without your own domain, Resend delivers only to the address you signed up with: right for feedback.
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
RESEND_FROM = os.getenv("RESEND_FROM", "Nova <onboarding@resend.dev>").strip()
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
MAIL_FROM = os.getenv("MAIL_FROM", SMTP_USER)

# Countries offered in the profile form.
COUNTRIES = {
    "ca": "Canada",
    "us": "United States",
    "gb": "United Kingdom",
    "in": "India",
    "au": "Australia",
    "nz": "New Zealand",
    "de": "Germany",
    "fr": "France",
    "nl": "Netherlands",
    "sg": "Singapore",
    "za": "South Africa",
}

# Where every piece of feedback is emailed. Set it in the environment (never in code: the repository is public)
# and it is never shown in the app.
FEEDBACK_EMAIL = os.getenv("FEEDBACK_EMAIL", "").strip()

# Secret key for the live sign-ups sheet link (Excel "From Web" refreshes from it). Empty turns the link off.
ADMIN_SHEET_KEY = os.getenv("ADMIN_SHEET_KEY", "").strip()

# Emails (comma separated) that can read feedback at /admin/feedback and get an email for each one (if SMTP is set).
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
