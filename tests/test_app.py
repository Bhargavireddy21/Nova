from app import jobs
from tests.conftest import make_docx, signup


def test_skill_extraction():
    text = "We need 3+ years with Python, SQL, Spark and Azure Data Factory. Databricks a plus."
    skills = jobs.extract_skills(text)
    for skill in ["Python", "SQL", "Spark", "Azure", "Data Factory", "Databricks"]:
        assert skill in skills
    assert jobs.extract_experience(text).startswith("3+ years")


def test_pages_need_login(client):
    r = client.get("/tracker", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"


def test_search_is_gone(client):
    signup(client, "nosearch@example.com")
    assert client.get("/search").status_code == 404
    assert "Find jobs" not in client.get("/dashboard").text


def test_users_cannot_see_each_others_applications(client):
    signup(client, "b@example.com")
    client.post("/applications/add", data={"title": "Secret Role", "company": "Hidden Co"})
    r = client.get("/tracker")
    assert "Secret Role" in r.text
    app_id = r.text.split('href="/applications/')[1].split('"')[0]

    client.post("/logout")
    signup(client, "c@example.com")
    assert "Secret Role" not in client.get("/tracker").text
    assert client.get(f"/applications/{app_id}").status_code == 404
    assert client.post(f"/applications/{app_id}/delete").status_code == 404


def test_login_rejects_wrong_password(client):
    signup(client, "d@example.com", profile=False)
    client.post("/logout")
    r = client.post("/login", data={"email": "d@example.com", "password": "wrong-password"})
    assert "Wrong email or password" in r.text
    r = client.post("/login", data={"email": "D@example.com", "password": "password123"}, follow_redirects=False)
    assert r.headers["location"] == "/profile?welcome=1"  # no profile yet


def test_onboarding_resume_library_and_daily_dashboard(client):
    client.post("/signup", data={"email": "f@example.com", "password": "password123"})
    r = client.get("/profile")
    assert "Tell us what you" in r.text
    assert client.get("/dashboard", follow_redirects=False).headers["location"] == "/profile?welcome=1"

    r = client.post(
        "/profile",
        data={"full_name": "Sam Lee", "target_role": "Data Engineer", "skills": ["Python", "SQL"],
              "daily_goal": "4", "timezone": "America/Toronto"},
        files={"resume": ("cv.docx", make_docx("Built Spark and Databricks pipelines on Azure"), "application/octet-stream")},
    )
    # New users land on the extension setup.
    assert r.url.path == "/profile" and "Get a connection code" in r.text
    assert "cv.docx" in r.text and "Default" in r.text
    assert "Spark" in r.text  # skill found in the resume was added

    # A second resume joins the library; the first stays default.
    client.post("/resumes", files=[("files", ("data-eng.docx", make_docx("Kafka"), "application/octet-stream"))])
    r = client.get("/profile")
    assert "cv.docx" in r.text and "data-eng.docx" in r.text

    # Adding an application by hand records today's date and the default resume.
    client.post("/applications/add", data={"title": "Analyst", "company": "Co", "status": "Applied"})
    r = client.get("/dashboard")
    assert "Hi Sam" in r.text
    assert "1<small> / 4</small>" in r.text  # applied today / daily goal
    assert "📄 cv.docx" in r.text

    r = client.get("/tracker")
    assert "Today" in r.text and "📄 cv.docx" in r.text


def test_resume_rejects_wrong_file_type(client):
    signup(client, "g@example.com")
    r = client.post("/resumes", files=[("files", ("cv.exe", b"MZ...", "application/octet-stream"))])
    assert "PDF or Word" in r.text


def test_open_redirect_blocked(client):
    signup(client, "e@example.com")
    client.post("/applications/add", data={"title": "X"})
    app_id = client.get("/tracker").text.split('href="/applications/')[1].split('"')[0]
    r = client.post(f"/applications/{app_id}/status", data={"status": "Interview", "back": "https://evil.example"},
                    follow_redirects=False)
    assert r.headers["location"] == "/tracker"


def test_extension_zip_has_manifest_and_server_address(client):
    import io
    import json
    import zipfile

    r = client.get("/extension.zip")
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = z.namelist()
    assert "nova-extension/manifest.json" in names and "nova-extension/content.js" in names
    assert json.loads(z.read("nova-extension/server.json"))["app_url"].startswith("http")


def test_user_guide_page_and_dashboard_card(client):
    # The guide is readable before signing up.
    r = client.get("/guide")
    assert r.status_code == 200 and "Install the Chrome extension" in r.text and 'id="troubleshooting"' in r.text

    signup(client, "guide@example.com")
    page = client.get("/dashboard").text
    assert "Getting started with Nova" in page and 'href="/guide"' in page

    # Hiding shrinks it to a one-line link that stays on top of the dashboard.
    client.post("/guide/hide")
    page = client.get("/dashboard").text
    assert "Getting started with Nova" not in page and "Read the user guide" in page
    client.post("/guide/show")
    assert "Getting started with Nova" in client.get("/dashboard").text


def test_desktop_app_is_switched_off(client):
    assert client.get("/manifest.webmanifest").status_code == 404
    assert client.get("/sw.js").status_code == 404
    signup(client, "app@example.com")
    page = client.get("/dashboard").text
    assert 'rel="manifest"' not in page and "data-install" not in page
    assert 'id="desktop-app"' not in client.get("/profile").text
    assert "desktop app" not in client.get("/guide").text.lower()

def test_welcome_page_is_the_front_door(client):
    r = client.get("/", follow_redirects=False)
    assert r.headers["location"] == "/welcome"
    page = client.get("/welcome").text
    assert "Nova remembers everything" in page and 'href="/signup"' in page and "welcome.js" in page
    signup(client, "front@example.com")
    assert client.get("/", follow_redirects=False).headers["location"] == "/dashboard"
    assert "Open your dashboard" in client.get("/welcome").text


def test_guide_asks_windows_or_mac_and_tags_each_part(client):
    page = client.get("/guide").text
    assert "Which computer are you setting up?" in page
    assert 'data-os-pick="win"' in page and 'data-os-pick="mac"' in page
    assert '<section class="os-mac"><h2 id="setting-up-on-a-mac-step-by-step"' in page
    assert '<section class="os-win"><h2 id="4-install-the-chrome-extension"' in page
    assert page.count('<table class="os-table">') >= 4
    assert '<li class="os-mac"><strong>Mac:</strong>' in page and '<li class="os-win"><strong>Windows:</strong>' in page
    assert '<li class="os-mac"><a href="#setting-up-on-a-mac-step-by-step"' in page
