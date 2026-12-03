import os

from app import config
from tests.conftest import connect_extension, signup


def test_todo_list_add_toggle_delete_and_api(client):
    signup(client, "todo@example.com")
    client.post("/todos", data={"text": "  Call   Northwind  "})
    client.post("/todos", data={"text": "Tailor resume"})
    page = client.get("/dashboard").text
    assert "Call Northwind" in page and "Tailor resume" in page

    todo_id = page.split('action="/todos/')[1].split("/")[0]
    client.post(f"/todos/{todo_id}/toggle")
    h = connect_extension(client)
    data = client.get("/api/todos", headers=h).json()
    assert [t["text"] for t in data["open"]] == ["Tailor resume"]
    assert data["reminder_time"] == "18:00" and data["dashboard_url"].endswith("/dashboard#todo")

    client.post("/todos/clear-done")
    assert "Call Northwind" not in client.get("/dashboard").text

    # Someone else can't touch it.
    other = client.get("/dashboard").text.split('action="/todos/')[1].split("/")[0]
    client.post("/logout")
    signup(client, "todo2@example.com")
    assert client.post(f"/todos/{other}/delete").status_code == 404


def test_reminder_time_setting(client):
    signup(client, "rem@example.com", reminder_time="")
    assert "End-of-day reminder is off" in client.get("/dashboard").text
    client.post("/profile", data={"target_role": "X", "reminder_time": "17:30", "timezone": "UTC"})
    assert "Reminder at 17:30" in client.get("/dashboard").text
    client.post("/profile", data={"target_role": "X", "reminder_time": "99:99", "timezone": "UTC"})
    assert "End-of-day reminder is off" in client.get("/dashboard").text


def test_feedback_is_saved_and_only_admins_see_it(client, monkeypatch):
    signup(client, "fan@example.com")
    assert "Feedback" in client.get("/dashboard").text  # the button is on every page
    r = client.post("/feedback", data={"kind": "Review", "rating": "5", "message": "Love it", "page": "/tracker"},
                    follow_redirects=False)
    assert r.headers["location"] == "/tracker"
    # Empty feedback is refused; outside redirects are not followed.
    r = client.post("/feedback", data={"page": "https://evil.example"}, follow_redirects=False)
    assert r.headers["location"] == "/dashboard"

    assert client.get("/admin/feedback").status_code == 404
    monkeypatch.setattr(config, "ADMIN_EMAILS", {"fan@example.com"})
    page = client.get("/admin/feedback").text
    assert "Love it" in page and "5.0 ★" in page
    fid = page.split('action="/admin/feedback/')[1].split("/")[0]
    client.post(f"/admin/feedback/{fid}/resolve")
    assert "Love it" not in client.get("/admin/feedback").text
    assert "Love it" in client.get("/admin/feedback?show=all").text


def test_feedback_is_emailed_privately_with_reply_to(client, monkeypatch):
    from app import main, sync

    sent = []
    monkeypatch.setattr(config, "FEEDBACK_EMAIL", "owner@example.com")
    monkeypatch.setattr(config, "RESEND_API_KEY", "re_test")
    monkeypatch.setattr(sync, "send_mail", lambda to, subject, body, reply_to="": sent.append((to, subject, body, reply_to)))

    class NowThread:  # run the email "thread" straight away
        def __init__(self, target, args, daemon):
            self.target, self.args = target, args

        def start(self):
            self.target(*self.args)

    monkeypatch.setattr(main.threading, "Thread", NowThread)
    signup(client, "writer@example.com")
    client.post("/feedback", data={"kind": "Problem", "rating": "2", "message": "Indeed didn't record\nmore detail",
                                   "page": "/tracker"})
    assert len(sent) == 1
    to, subject, body, reply_to = sent[0]
    assert to == "owner@example.com" and reply_to == "writer@example.com"
    assert subject == "Nova problem: Indeed didn't record"
    assert "★★☆☆☆ (2/5)" in body and "/tracker" in body and "more detail" in body

    # The address is private: never shown on any page.
    for path in ("/dashboard", "/profile", "/guide", "/monthly", "/tracker"):
        assert "owner@example.com" not in client.get(path).text
    client.post("/logout")
    for path in ("/welcome", "/login", "/signup"):
        assert "owner@example.com" not in client.get(path).text


def test_mail_goes_through_resend_https_when_key_is_set(monkeypatch):
    from app import sync

    calls = []

    class Ok:
        status_code = 200
        text = "{}"

    monkeypatch.setattr(config, "RESEND_API_KEY", "re_test_key")
    monkeypatch.setattr(sync.httpx, "post", lambda url, **kw: calls.append((url, kw)) or Ok())
    assert sync.send_mail("owner@example.com", "Nova review: hi", "body", reply_to="jamie@example.com") is True
    url, kw = calls[0]
    assert url == "https://api.resend.com/emails"
    assert kw["headers"]["Authorization"] == "Bearer re_test_key"
    assert kw["json"]["to"] == ["owner@example.com"] and kw["json"]["reply_to"] == "jamie@example.com"
    # A refused email is reported, not raised.
    Ok.status_code = 403
    assert sync.send_mail("owner@example.com", "s", "b") is False
    monkeypatch.setattr(config, "RESEND_API_KEY", "")
    monkeypatch.setattr(config, "SMTP_HOST", "")
    assert sync.send_mail("owner@example.com", "s", "b") is False


def test_signup_refuses_email_with_spaces_or_line_breaks(client):
    for bad in ("a b@example.com", "a@example.com\r\nBcc: x@example.com"):
        r = client.post("/signup", data={"email": bad, "password": "password123"})
        assert "Enter a valid email address." in r.text


def test_signups_sheet_is_admin_only_and_tracks_logins(client, monkeypatch):
    import io as _io
    from openpyxl import load_workbook

    monkeypatch.setattr(config, "ADMIN_EMAILS", {"boss@example.com"})
    monkeypatch.setattr(config, "ADMIN_SHEET_KEY", "k" * 40)
    client.post("/signup", data={"email": "member@example.com", "password": "password123"})
    client.post("/logout")
    client.post("/login", data={"email": "member@example.com", "password": "password123"})
    # An ordinary user can't see any of it.
    assert client.get("/admin/users").status_code == 404
    assert client.get("/admin/users.xlsx").status_code == 404
    assert "Users</a>" not in client.get("/dashboard").text
    client.post("/logout")
    # Without the right key the live link is invisible.
    assert client.get("/admin/signups.csv").status_code == 404
    assert client.get("/admin/signups.csv?key=wrong").status_code == 404
    feed = client.get("/admin/signups.csv?key=" + "k" * 40)
    assert feed.status_code == 200 and "member@example.com" in feed.text
    row = next(l for l in feed.text.splitlines() if "member@example.com" in l).split(",")
    assert row[6] == "2"  # signed up + logged in again

    client.post("/signup", data={"email": "boss@example.com", "password": "password123"})
    page = client.get("/admin/users").text
    assert "member@example.com" in page and "admin/signups.csv?key=" in page
    x = client.get("/admin/users.xlsx")
    ws = load_workbook(_io.BytesIO(x.content)).active
    emails = [c.value for c in ws["B"]]
    assert emails[0] == "Email" and "member@example.com" in emails and "boss@example.com" in emails

    monkeypatch.setattr(config, "ADMIN_SHEET_KEY", "")
    assert client.get("/admin/signups.csv?key=").status_code == 404
