# Nova

**Apply anywhere. Nova remembers everything.**

A web app plus a Chrome extension that records the jobs you apply to, so you don't have to type anything in. Each
person signs up with their own account, which lets friends share one deployment and keep their records private.

- **Welcome page** (`/welcome`, where logged-out visitors land): the story of a job-hunting day in seven short
  chapters, each with a live example to click (submit an application, pick a resume, hit the daily goal, let Nova read
  an email, tick off to-dos), then features, three steps to start and a short FAQ.
- **Day and Night mode:** Night (the welcome page's night-sky look with a gold accent) is the default. Anyone can
  switch with the 🌙 / ☀️ button in the top bar, or choose Day, Night or *Match my computer* on Profile → Appearance.
  The choice is kept in a cookie, so pages render in the right theme with no flash.
- **Chrome extension:** you apply on LinkedIn, Indeed, Workday, Greenhouse, Lever, Ashby, SmartRecruiters, iCIMS,
  Glassdoor and other job sites as usual. When the site confirms your application was submitted, the extension
  records it automatically:
  - the role, company, location, pay, full description and link
  - **the resume file you attached**
  - today's date

  A small notice in the corner confirms each one. On any other site, click the extension and press **Record as
  applied** or **Save for later**.
- **Per-day tracking:** the dashboard shows what you applied to today (time, role, company, resume sent), progress
  toward a daily goal, your streak, and a 14-day chart. Click any day to see that day's applications.
- **Resume library:** keep several resumes. Every application stores which one you sent, either the one you
  attached on the job site or your default. You can open any of them from the tracker.
- **Onboarding** right after sign-up asks for:
  - target role, experience level, job type and location
  - skills, expected pay (salary, never bank details) and a daily goal
  - resumes

  Skills found in a resume are added to the profile.
- **Gmail updates:** replies from companies move an application to Interview / Offer / Rejected, and you're told on
  the dashboard (see below).
- **To-do list** on the dashboard. Unfinished items carry over to the next day, and the extension shows a desktop
  notification at the end of the day (6 PM by default, changeable on the Profile page) if anything is still open.
- **Feedback button** on every page for star ratings, problem reports and ideas. Admins read them at
  `/admin/feedback`.
- **User guide** at `/guide` (the same text as [USER_GUIDE.md](USER_GUIDE.md)). It first asks *Windows or Mac?*
  and then shows only that computer's steps and pictures, including a full click-by-click Mac walkthrough. A
  "Getting started" card links to it from the top of the dashboard.
- **Applications page** (`/tracker`): today's applications plus saved jobs, filterable by status, with notes and a
  CSV export of everything. Other days open from the date picker. You can also add an application by hand.
- **Monthly record** (`/monthly`): the whole history. A calendar shows how many applications went out each day
  (★ on days the goal was met). Click a date to see that day's applications and the resume files sent, with
  download links. Below it: every application in the month, day by day, the month's total compared with the month
  before, and a month-by-month list back to the first application.

Stack:
- Python 3.12 · FastAPI · Jinja templates
- SQLAlchemy (SQLite locally, Postgres in production) · bcrypt
- Chrome extension (Manifest V3, no build step)

## Run it on your computer

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env      # then edit .env
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 and sign up.

### Install the Chrome extension

1. In the app, go to **Profile → Chrome extension** and click **Download the extension**. Unzip it.
2. In Chrome, open `chrome://extensions`, turn on **Developer mode** (top right), click **Load unpacked** and choose
   the `nova-extension` folder.
3. Pin it (puzzle icon → pin). Back on the Profile page, click **Get a connection code**, copy it, then click the
   extension and paste it.

The downloaded copy already knows your app's address. Each friend does the same steps with their own account; the
code links the extension to that person only. Connected browsers are listed on the Profile page, and **Disconnect**
stops one immediately.

How it decides you applied:
- It records only when you click a submit button (or submit a form) and the page then shows confirmation text, such
  as "Thank you for applying" or "Your application was submitted", within 5 minutes.
- Opening an old "you applied" page doesn't count.
- The job details come from the posting you looked at in that tab: the job's structured data where the site
  provides it, otherwise site-specific selectors.
- The resume is the PDF or Word file you picked or dropped on the page; cover letters are skipped. If you didn't
  attach one (for example LinkedIn Easy Apply with a saved resume), your default resume is recorded.
- Auto-recording can be turned off in the extension, and the same job is never recorded twice.

### Tests

```powershell
pytest -q
```

## Put it online for your friends (free)

1. **Database:** create a free Postgres database on [Neon](https://neon.tech) (or Supabase) and copy its connection
   string (`postgresql://...`). Tables are created on first start.
2. **Code:** push this folder to a GitHub repository. The `.gitignore` keeps `.env` and the local database out.
3. **Hosting:** on [Render](https://render.com), choose **New → Blueprint** and pick the repository. `render.yaml`
   sets everything up:
   - Render asks for `DATABASE_URL` (paste the Neon string) and `ADMIN_EMAILS` (your email, so you can read
     feedback). The app refuses to start on Render without it,
     because Render's free disk is wiped on each deploy.
   - `SECRET_KEY` and `CRON_SECRET` are generated for you. The public address is detected automatically. Set
     `BASE_URL` only if you add a custom domain.
   - Add the optional Gmail and SMTP settings later under the service's **Environment** tab.
4. Share the link. Friends sign up, then install the extension from their Profile page.

Free Render services sleep after 15 minutes idle, so the first visit after a break takes about 30 seconds.

### Read feedback (admins)

Set `ADMIN_EMAILS` to your account's email (comma-separate several). Those accounts get a **Feedback** link in the
menu that opens `/admin/feedback`, with every review, problem and idea, the average rating, and **Mark resolved**.

**Feedback by email:** set `FEEDBACK_EMAIL` and `RESEND_API_KEY` (a free [Resend](https://resend.com) key; Render's free plan blocks
SMTP, so SMTP settings only work on paid plans or other hosts) and every piece of feedback is emailed there, and to the admins, with **Reply-To** set to the person who
sent it, so you can answer by replying. The address stays in the environment only: it is never shown in the app
and is not in the code.

**Who has signed up (admins only):** the **Users** menu opens `/admin/users`: every account, when they signed up,
their last login, how many times they've logged in and how many applications they've recorded. **Download Excel
sheet** gives an `.xlsx`; the private live link (needs `ADMIN_SHEET_KEY`, which Render generates) can be connected
to Excel with **Data → From Web** so the sheet refreshes itself. Ordinary users never see any of this.

## Connect Gmail (automatic status updates)

Each user can connect their Gmail with **read-only** access. Every 15 minutes the app looks for new replies from
companies they've saved or applied to and moves the application to **Applied**, **Interview**, **Offer** or
**Rejected**. Changes show at the top of the dashboard (with a red count in the menu), each with the email's subject and
preview and an **Undo** button. If SMTP is set up, users also get an email summary. Statuses never move backwards
automatically, and an Offer is never overwritten.

Setup (once, by you):

1. Go to https://console.cloud.google.com/ and create a project.
2. **APIs & Services → Library**: enable the **Gmail API**.
3. **APIs & Services → OAuth consent screen**: choose **External**, fill in the app name and your email, add the
   scope `https://www.googleapis.com/auth/gmail.readonly`, and under **Test users** add your friends' Gmail
   addresses (up to 100). The app stays in "Testing", so no Google review is needed for this group.
   Note: in Testing mode Google expires the connection after 7 days, so users reconnect weekly from their
   Profile page. Publishing the app and passing Google's verification removes that limit.
4. **APIs & Services → Credentials → Create credentials → OAuth client ID**: type **Web application**. Add the
   authorised redirect URI `http://127.0.0.1:8000/gmail/callback` for local use and
   `https://<your-app>.onrender.com/gmail/callback` for production.
5. Put the client ID and secret in `.env` (or Render) as `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`, and set
   `BASE_URL` to the app's address (on Render this is automatic unless you use a custom domain).
6. Optional notification emails: fill the `SMTP_*` settings (for example Gmail SMTP with an app password, or a free
   Brevo/Resend account).

On Render's free plan the app sleeps when nobody uses it, so the 15-minute checker pauses too. Opening the
dashboard triggers a check, and you can keep checks running by creating a free job on https://cron-job.org that
sends `POST https://<your-app>.onrender.com/cron/sync` every 15 minutes with header `X-Cron-Secret: <CRON_SECRET>`.

Privacy: only the subject, sender and preview of emails that changed an application are stored. Refresh tokens are
encrypted with a key derived from `SECRET_KEY` (so changing `SECRET_KEY` means everyone reconnects). **Disconnect
Gmail** on the Profile page revokes access at Google and deletes the token.

How emails are read: the sender, subject and body are matched against the company names in the user's tracker, and
phrases like "invite you to an interview", "unfortunately … other candidates" or "pleased to extend an offer" decide
the new status. It's rule-based, so it will occasionally miss or misread an email. That's what Undo is for.

## Notes

- Passwords are stored as bcrypt hashes. Sessions are signed cookies (`SECRET_KEY`), secure-only in production.
- Every application, resume and token belongs to one user; all reads and writes are filtered by that user.
- Extension access uses personal tokens. Only a hash is stored, the code is shown once, and each one can be revoked.
  The extension can only call the app's `/api` endpoints.
- Resumes (PDF or DOCX, up to 5 MB) are stored in the database, so they survive redeploys. An identical file is
  stored once. "Pay" means salary; the app never asks for bank or card details.
- "Today" follows each user's time zone, taken from their browser.
- Tables are created automatically on start. New columns listed in `_ADDED_COLUMNS` in `app/db.py` are added to
  existing databases on start; other schema changes need a manual migration.
- The guide pictures are generated by `python scripts/make_guide_images.py`. Edit that script and rerun it to change
  them.
- Job sites change their pages often. When a site isn't recognised, the extension falls back to the page title,
  and you can correct anything on the application's page.

## Ideas for later

- Use the Claude API to summarise each recorded posting into must-have / nice-to-have requirements.
- Use the Claude API to read ambiguous emails instead of keyword rules.
- Outlook / Microsoft 365 inbox support.
- A weekly email summary.
- Password reset by email.
