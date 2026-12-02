"""Resume files: validation, text extraction (for skill detection) and storage."""

import hashlib
import io
import re
import zipfile
from pathlib import PurePath

from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Resume

MAX_BYTES = 5 * 1024 * 1024
TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class ResumeError(Exception):
    pass


def check(filename: str, data: bytes) -> str:
    """Validate the upload and return its content type."""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in TYPES:
        raise ResumeError("Upload your resume as a PDF or Word (.docx) file.")
    if len(data) > MAX_BYTES:
        raise ResumeError("Resume must be 5 MB or smaller.")
    if ext == ".pdf" and not data.startswith(b"%PDF"):
        raise ResumeError("That file doesn't look like a PDF.")
    if ext == ".docx" and not data.startswith(b"PK"):
        raise ResumeError("That file doesn't look like a Word document.")
    return TYPES[ext]


def extract_text(content_type: str, data: bytes) -> str:
    try:
        if content_type == TYPES[".pdf"]:
            reader = PdfReader(io.BytesIO(data))
            return "\n".join((page.extract_text() or "") for page in reader.pages[:10])
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml").decode("utf-8", "ignore")
        xml = re.sub(r"</w:p>", "\n", xml)
        return re.sub(r"<[^>]+>", "", xml)
    except Exception:  # unreadable or scanned file: keep the file, skip detection
        return ""


def store(db: Session, user_id: int, filename: str, data: bytes) -> tuple[Resume, bool]:
    """Save a resume for the user, reusing the stored copy if the same file was saved before.

    Returns (resume, created). Raises ResumeError for bad files. The caller commits.
    """
    ctype = check(filename, data)
    digest = hashlib.sha256(data).hexdigest()
    existing = db.scalar(select(Resume).where(Resume.user_id == user_id, Resume.sha256 == digest))
    if existing is not None:
        return existing, False
    has_default = db.scalar(select(Resume.id).where(Resume.user_id == user_id, Resume.is_default.is_(True)))
    row = Resume(
        user_id=user_id,
        filename=PurePath(filename.replace("\\", "/")).name[:255] or "resume",
        content_type=ctype,
        data=data,
        sha256=digest,
        text=extract_text(ctype, data)[:100_000],
        is_default=has_default is None,
    )
    db.add(row)
    db.flush()
    return row, True


def default_for(db: Session, user_id: int) -> Resume | None:
    return db.scalar(select(Resume).where(Resume.user_id == user_id, Resume.is_default.is_(True)))
