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
