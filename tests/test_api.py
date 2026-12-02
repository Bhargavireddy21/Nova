import base64
from datetime import date

from tests.conftest import connect_extension, make_docx, signup

JOB = {
    "url": "https://www.linkedin.com/jobs/view/123/?trk=abc&utm_source=x",
    "title": "Data Engineer",
    "company": "Acme Air",
    "location": "Toronto, ON",
    "salary": "CAD 85,000 - 105,000 / year",
    "description": "<p>We need Python, SQL and <b>Databricks</b>.</p>",
    "source": "LinkedIn",
}


def test_api_requires_token(client):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers={"Authorization": "Bearer jh_nope"}).status_code == 401


def test_extension_records_application_with_attached_resume(client):
    signup(client, "ext@example.com")
    h = connect_extension(client)
    today = date.today().isoformat()

    me = client.get(f"/api/me?local_date={today}", headers=h).json()
    assert me["today"] == 0 and me["daily_goal"] == 3

    resume = {"filename": "C:\\fakepath\\Sam-Resume.docx",
              "data_b64": base64.b64encode(make_docx("Python Spark")).decode()}
    r = client.post("/api/applications", headers=h, json={**JOB, "local_date": today, "resume": resume}).json()
    assert r["created"] and r["status"] == "Applied" and r["today"] == 1
    assert r["resume"]["filename"] == "Sam-Resume.docx"

    # Same job again (different tracking params): no duplicate, today stays 1.
    r2 = client.post("/api/applications", headers=h,
                     json={**JOB, "url": "https://www.linkedin.com/jobs/view/123", "local_date": today}).json()
    assert not r2["created"] and r2["id"] == r["id"] and r2["today"] == 1

    st = client.get("/api/status", params={"url": JOB["url"]}, headers=h).json()
    assert st["tracked"] and st["status"] == "Applied"

    # Recorded details show in the tracker, with skills from the description and the resume file.
    page = client.get("/tracker").text
    assert "Acme Air" in page and "Databricks" in page and "Sam-Resume.docx" in page and "LinkedIn" in page
    detail = client.get(f"/applications/{r['id']}").text
    assert "We need Python, SQL and Databricks." in detail

    # The captured resume is in the library and reused (not duplicated) when sent again.
    resumes = client.get("/api/resumes", headers=h).json()
    assert [x["filename"] for x in resumes] == ["Sam-Resume.docx"]


def test_default_resume_used_when_none_attached_and_saved_jobs_not_counted(client):
    signup(client, "ext2@example.com")
    client.post("/resumes", files=[("files", ("main.docx", make_docx("SQL"), "application/octet-stream"))])
    h = connect_extension(client)

    saved = client.post("/api/applications", headers=h, json={**JOB, "url": "https://jobs.lever.co/acme/1", "status": "Saved"}).json()
    assert saved["status"] == "Saved" and saved["resume"] is None and saved["today"] == 0

    applied = client.post("/api/applications", headers=h, json={**JOB, "url": "https://jobs.lever.co/acme/1"}).json()
    assert applied["status"] == "Applied" and applied["resume"]["filename"] == "main.docx" and applied["today"] == 1


def test_token_revocation_and_isolation(client):
    signup(client, "ext3@example.com")
    h = connect_extension(client)
    client.post("/api/applications", headers=h, json=JOB)

    # Another user's token can't see it.
    client.post("/logout")
    signup(client, "ext4@example.com")
    h2 = connect_extension(client)
    assert client.get("/api/status", params={"url": JOB["url"]}, headers=h2).json()["tracked"] is False

    # Revoking the token stops it working.
    page = client.get("/profile").text
    token_id = page.split('action="/extension/tokens/')[1].split("/")[0]
    client.post(f"/extension/tokens/{token_id}/revoke")
    assert client.get("/api/me", headers=h2).status_code == 401


def test_rejects_non_web_urls_and_bad_resume(client):
    signup(client, "ext5@example.com")
    h = connect_extension(client)
    assert client.post("/api/applications", headers=h, json={**JOB, "url": "javascript:alert(1)"}).status_code == 422
    bad = {"filename": "x.exe", "data_b64": base64.b64encode(b"MZ").decode()}
    assert client.post("/api/applications", headers=h, json={**JOB, "resume": bad}).status_code == 422


def test_long_fields_are_trimmed_not_rejected(client):
    signup(client, "long@example.com")
    h = connect_extension(client)
    r = client.post("/api/applications", headers=h, json={
        **JOB, "url": "https://example.com/jobs/long", "title": "T" * 900, "company": "C" * 900,
        "location": "L" * 900, "salary": "$" + "9" * 500, "source": "S" * 200})
    assert r.status_code == 200 and r.json()["title"] == "T" * 300
