import io
import os
import tempfile
import zipfile

# Configure before the app is imported.
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["SYNC_MINUTES"] = "0"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def signup(c, email, profile=True, **profile_fields):
    c.post("/signup", data={"email": email, "password": "password123"})
    if profile:
        c.post("/profile", data={"target_role": "Data Engineer", "daily_goal": "3", "timezone": "America/Toronto",
                                 **profile_fields})


def make_docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", f"<w:document><w:body><w:p><w:t>{text}</w:t></w:p></w:body></w:document>")
    return buf.getvalue()


def connect_extension(c) -> dict:
    """Get a connection code like a user would and return API headers for it."""
    import base64

    r = c.post("/extension/connect")
    code = r.text.split('id="code" readonly value="')[1].split('"')[0]
    _, token = base64.urlsafe_b64decode(code).decode().split("|")
    return {"Authorization": f"Bearer {token}"}
