"""Google sign-in (OAuth 2.0) and a minimal read-only Gmail API client, using httpx."""

import base64
import hashlib
import html
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken

from . import config

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
API = "https://gmail.googleapis.com/gmail/v1/users/me"
SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
REDIRECT_PATH = "/gmail/callback"


class GmailError(Exception):
    pass


class GmailAuthRevoked(GmailError):
    """The user removed access in their Google account; they need to reconnect."""


# ---------- token encryption ----------

def _fernet() -> Fernet:
    key = base64.urlsafe_b64encode(hashlib.sha256(("gmail-token:" + config.SECRET_KEY).encode()).digest())
    return Fernet(key)


def encrypt(token: str) -> str:
    return _fernet().encrypt(token.encode()).decode()


def decrypt(token_enc: str) -> str:
    try:
        return _fernet().decrypt(token_enc.encode()).decode()
    except InvalidToken as exc:  # SECRET_KEY changed
        raise GmailAuthRevoked("Stored Gmail token can't be read; reconnect Gmail.") from exc


# ---------- OAuth ----------

def redirect_uri() -> str:
    return config.BASE_URL + REDIRECT_PATH


def auth_url(state: str, login_hint: str = "") -> str:
    params = {
        "client_id": config.GOOGLE_CLIENT_ID,
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",  # we need a refresh token for background checks
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": state,
    }
    if login_hint:
        params["login_hint"] = login_hint
    return AUTH_URL + "?" + urlencode(params)


def exchange_code(code: str, client: httpx.Client | None = None) -> dict:
    with (client or httpx.Client(timeout=15)) as c:
        r = c.post(TOKEN_URL, data={
            "code": code,
            "client_id": config.GOOGLE_CLIENT_ID,
            "client_secret": config.GOOGLE_CLIENT_SECRET,
            "redirect_uri": redirect_uri(),
            "grant_type": "authorization_code",
        })
    if r.status_code != 200:
        raise GmailError("Google sign-in failed. Try connecting again.")
    data = r.json()
    if SCOPE not in data.get("scope", "").split():
        raise GmailError("Gmail read access wasn't granted. Tick the Gmail box on Google's screen.")
    if not data.get("refresh_token"):
        raise GmailError("Google didn't return a refresh token. Remove the app at myaccount.google.com/permissions and connect again.")
    return data


def revoke(refresh_token: str) -> None:
    try:
        httpx.post(REVOKE_URL, data={"token": refresh_token}, timeout=10)
    except httpx.HTTPError:
        pass  # best effort; the token is deleted on our side anyway


# ---------- Gmail API ----------

class GmailClient:
    def __init__(self, refresh_token: str, http: httpx.Client | None = None):
        self.refresh_token = refresh_token
        self.http = http or httpx.Client(timeout=20)
        self._access_token = ""

    def close(self) -> None:
        self.http.close()

    def _token(self) -> str:
        if not self._access_token:
            r = self.http.post(TOKEN_URL, data={
                "client_id": config.GOOGLE_CLIENT_ID,
                "client_secret": config.GOOGLE_CLIENT_SECRET,
                "refresh_token": self.refresh_token,
                "grant_type": "refresh_token",
            })
            if r.status_code in (400, 401) and "invalid_grant" in r.text:
                raise GmailAuthRevoked("Gmail access was removed. Reconnect Gmail on your Profile page.")
            if r.status_code != 200:
                raise GmailError(f"Couldn't refresh Gmail access (HTTP {r.status_code}).")
            self._access_token = r.json()["access_token"]
        return self._access_token

    def _get(self, path: str, params: dict | None = None) -> dict:
        r = self.http.get(API + path, params=params, headers={"Authorization": f"Bearer {self._token()}"})
        if r.status_code == 401:
            raise GmailAuthRevoked("Gmail access was removed. Reconnect Gmail on your Profile page.")
        if r.status_code != 200:
            raise GmailError(f"Gmail returned HTTP {r.status_code}.")
        return r.json()

    def profile_email(self) -> str:
        return self._get("/profile").get("emailAddress", "")

    def list_message_ids(self, query: str, limit: int = 200) -> list[str]:
        ids, page = [], None
        while len(ids) < limit:
            params = {"q": query, "maxResults": min(100, limit - len(ids))}
            if page:
                params["pageToken"] = page
            data = self._get("/messages", params)
            ids += [m["id"] for m in data.get("messages", [])]
            page = data.get("nextPageToken")
            if not page:
                break
        return ids

    def get_message(self, msg_id: str) -> dict:
        return parse_message(self._get(f"/messages/{msg_id}", {"format": "full"}))


# ---------- message parsing ----------

def _b64(data: str) -> str:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", "ignore")


def _body(payload: dict) -> str:
    plain, rich = [], []

    def walk(part):
        mime = part.get("mimeType", "")
        data = (part.get("body") or {}).get("data")
        if data and mime == "text/plain":
            plain.append(_b64(data))
        elif data and mime == "text/html":
            rich.append(_b64(data))
        for p in part.get("parts", []) or []:
            walk(p)

    walk(payload)
    if plain:
        return "\n".join(plain)
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", "\n".join(rich))
    return html.unescape(re.sub(r"<[^>]+>", " ", text))


def parse_message(raw: dict) -> dict:
    headers = {h["name"].lower(): h["value"] for h in (raw.get("payload") or {}).get("headers", [])}
    try:
        received = parsedate_to_datetime(headers.get("date", ""))
    except (TypeError, ValueError):
        received = None
    if received is None and raw.get("internalDate"):
        received = datetime.fromtimestamp(int(raw["internalDate"]) / 1000, tz=timezone.utc)
    body = re.sub(r"\s+", " ", _body(raw.get("payload") or {})).strip()
    return {
        "id": raw.get("id", ""),
        "sender": headers.get("from", ""),
        "subject": headers.get("subject", ""),
        "snippet": html.unescape(raw.get("snippet", "")),
        "body": body[:8000],
        "received_at": received,
    }
