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
    assert 'href="/tracker?day=2026-03-02"' in page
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
