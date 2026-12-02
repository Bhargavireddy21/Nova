from datetime import date

from tests.conftest import signup


def test_night_is_the_default_and_day_can_be_chosen(client):
    page = client.get("/login").text
    assert 'data-theme="dark"' in page and "data-theme-toggle" in page

    r = client.post("/theme", data={"theme": "light", "back": "/login"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"
    assert 'data-theme="light"' in client.get("/login").text

    client.post("/theme", data={"theme": "auto", "back": "/login"})
    assert 'data-theme-pref="auto"' in client.get("/login").text


def test_theme_ignores_bad_values_and_off_site_redirects(client):
    r = client.post("/theme", data={"theme": "neon", "back": "//evil.example"}, follow_redirects=False)
    assert r.headers["location"] == "/dashboard"
    assert "nova_theme" not in r.headers.get("set-cookie", "")


def test_profile_has_appearance_choices(client):
    signup(client, "look@example.com")
    page = client.get("/profile").text
    assert 'id="appearance"' in page
    for value in ("light", "dark", "auto"):
        assert f'value="{value}" data-theme-choice' in page


def test_monthly_record_counts_each_day_and_the_month(client):
    signup(client, "month@example.com")
    for day in ("2026-03-02", "2026-03-02", "2026-03-15"):
        client.post("/applications/add", data={"title": "Role", "status": "Applied", "applied_on": day})
    client.post("/applications/add", data={"title": "Old", "status": "Applied", "applied_on": "2026-02-27"})
    client.post("/applications/add", data={"title": "Just saved", "status": "Saved"})

    page = client.get("/monthly?month=2026-03").text
    assert "March 2026" in page
    assert 'aria-label="Monday, March 02: 2 applications"' in page
    assert 'aria-label="Sunday, March 15: 1 application"' in page
    assert 'href="/monthly?month=2026-03&amp;day=2026-03-02#day"' in page
    # Month total (3), last month's (1), and the 12-month history.
    assert '<span class="tile-value">3</span>' in page
    assert "1 in February" in page
    assert 'href="/monthly?month=2026-02"' in page


def test_monthly_never_shows_the_future_and_dashboard_links_to_it(client):
    signup(client, "future@example.com")
    future = date.today().replace(year=date.today().year + 2).strftime("%Y-%m")
    page = client.get(f"/monthly?month={future}").text
    assert date.today().strftime("%B %Y") in page
    assert client.get("/monthly?month=garbage").status_code == 200
    dash = client.get("/dashboard").text
    assert 'href="/monthly"' in dash and "This month" in dash


def test_clicking_a_past_day_shows_its_applications_and_files(client):
    from tests.conftest import make_docx

    signup(client, "files@example.com")
    client.post("/resumes", files=[("files", ("data-eng.docx", make_docx("SQL"), "application/octet-stream"))])
    page = client.get("/profile").text
    resume_id = page.split('href="/resumes/')[1].split('"')[0]
    for title in ("Data Engineer", "Analytics Engineer"):
        client.post("/applications/add", data={"title": title, "company": "Acme", "status": "Applied",
                                               "applied_on": "2026-04-07", "resume_id": resume_id})
    client.post("/applications/add", data={"title": "No File Role", "status": "Applied", "applied_on": "2026-04-07"})
    client.post("/applications/add", data={"title": "Other Day", "status": "Applied", "applied_on": "2026-04-08"})

    page = client.get("/monthly?day=2026-04-07").text  # the month comes from the day
    assert "April 2026" in page and "Tuesday, April 07, 2026" in page
    assert "3 applications" in page
    assert "Data Engineer" in page and "Analytics Engineer" in page and "No File Role" in page
    assert "Other Day" not in page
    # Hand-added applications without a pick get the default resume, so the one file covers all three.
    assert f'href="/resumes/{resume_id}"' in page and "data-eng.docx" in page
    assert '<span class="file-count">3 applications</span>' in page
    assert 'aria-current="date"' in page

    # A day with nothing, and a past month with no day picked.
    assert "No applications on this day." in client.get("/monthly?day=2026-04-09").text
    assert "Click a date in the calendar" in client.get("/monthly?month=2026-04").text
