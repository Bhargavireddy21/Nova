from datetime import datetime, timezone
from types import SimpleNamespace

from app import email_rules, gmail
from app.db import Application, EmailEvent, GmailAccount, SessionLocal, User
from app.sync import sync_user


def app_(company, status="Applied", title="Data Engineer", id=1):
    return SimpleNamespace(id=id, company=company, status=status, title=title)


def test_classify():
    assert email_rules.classify("Your application", "Unfortunately we have decided to move forward with other candidates") == "Rejected"
    assert email_rules.classify("Interview invitation", "We'd like to invite you to an interview next week") == "Interview"
    assert email_rules.classify("Next steps", "Please share your availability for a 30 minute phone screen") == "Interview"
    assert email_rules.classify("Offer", "We are pleased to extend an offer for the role") == "Offer"
    assert email_rules.classify("Thanks!", "Thank you for applying to Acme. We will contact you if selected for an interview.") == "Applied"
    assert email_rules.classify("Newsletter", "Ten tips for your weekend") is None


def test_match_prefers_sender_company():
    apps = [app_("Acme Air Inc.", id=1), app_("Globex", id=2)]
    msg = {"sender": "Acme Air Recruiting <jobs@acmeair.com>", "subject": "Your application", "body": "..."}
    assert email_rules.match_application(msg, apps).id == 1
    msg = {"sender": "no-reply@myworkday.com", "subject": "Globex: application update", "body": ""}
    assert email_rules.match_application(msg, apps).id == 2
    msg = {"sender": "news@medium.com", "subject": "Daily digest", "body": "stories"}
    assert email_rules.match_application(msg, apps) is None


def test_next_status_never_goes_backwards():
    assert email_rules.next_status("Applied", "Interview") == "Interview"
    assert email_rules.next_status("Interview", "Applied") is None
    assert email_rules.next_status("Interview", "Rejected") == "Rejected"
    assert email_rules.next_status("Offer", "Rejected") is None
    assert email_rules.next_status("Rejected", "Interview") is None
    assert email_rules.next_status("Saved", "Applied") == "Applied"


def test_token_encryption_roundtrip():
    assert gmail.decrypt(gmail.encrypt("1//refresh-token")) == "1//refresh-token"


def test_parse_message_reads_plain_text_body():
    import base64

    body = base64.urlsafe_b64encode(b"We would like to invite you to an interview.").decode().rstrip("=")
    raw = {
        "id": "m1", "snippet": "We would like&#39;s",
        "payload": {
            "headers": [{"name": "From", "value": "Acme <hr@acme.com>"}, {"name": "Subject", "value": "Interview"},
                        {"name": "Date", "value": "Mon, 30 Nov 2026 10:00:00 +0000"}],
            "mimeType": "multipart/alternative",
            "parts": [{"mimeType": "text/plain", "body": {"data": body}}],
        },
    }
    m = gmail.parse_message(raw)
    assert m["sender"] == "Acme <hr@acme.com>" and "invite you to an interview" in m["body"]
    assert m["received_at"].year == 2026


class FakeGmail:
    def __init__(self, messages):
        self.messages = {m["id"]: m for m in messages}

    def list_message_ids(self, query, limit=200):
        assert "after:" in query
        return list(self.messages)

    def get_message(self, msg_id):
        return self.messages[msg_id]

    def close(self):
        pass


def test_sync_updates_status_once_and_records_event(client):  # client fixture creates the tables
    with SessionLocal() as db:
        user = User(email="sync@example.com", password_hash="x")
        db.add(user)
        db.flush()
        acme = Application(user_id=user.id, title="Data Engineer", company="Acme Air", status="Applied")
        other = Application(user_id=user.id, title="Analyst", company="Globex", status="Interview")
        db.add_all([acme, other, GmailAccount(user_id=user.id, email="me@gmail.com", refresh_token_enc="x")])
        db.commit()

        now = datetime.now(timezone.utc)
        fake = FakeGmail([
            {"id": "a", "sender": "Acme Air <careers@acmeair.com>", "subject": "Interview invitation",
             "snippet": "We'd like to invite you to an interview", "body": "We'd like to invite you to an interview",
             "received_at": now},
            {"id": "b", "sender": "Globex Talent <talent@globex.com>", "subject": "Thanks for applying",
             "snippet": "Thank you for your application", "body": "Thank you for your application", "received_at": now},
            {"id": "c", "sender": "Friend <pal@gmail.com>", "subject": "lunch?", "snippet": "", "body": "", "received_at": now},
        ])
        account = db.get(GmailAccount, user.id)
        events = sync_user(db, account, client=fake)

        assert [(e.old_status, e.new_status) for e in events] == [("Applied", "Interview")]  # Globex not moved back
        db.refresh(acme)
        assert acme.status == "Interview"
        assert account.last_checked is not None

        # A second check doesn't repeat the change.
        assert sync_user(db, account, client=fake) == []
        assert db.query(EmailEvent).filter_by(user_id=user.id).count() == 1


def test_dashboard_shows_update_and_undo_restores_status(client):
    client.post("/signup", data={"email": "undo@example.com", "password": "password123"})
    client.post("/profile", data={"target_role": "Data Engineer"})
    client.post("/applications/add", data={"title": "Data Engineer", "company": "Initech", "status": "Applied"})
    with SessionLocal() as db:
        user = db.query(User).filter_by(email="undo@example.com").one()
        item = db.query(Application).filter_by(user_id=user.id).one()
        item.status = "Rejected"
        db.add(EmailEvent(user_id=user.id, application_id=item.id, message_id="z", sender="hr@initech.com",
                          subject="Update on your application", old_status="Applied", new_status="Rejected"))
        db.commit()
        event_id = db.query(EmailEvent).filter_by(message_id="z").one().id

    r = client.get("/dashboard")
    assert "New from your inbox" in r.text and "Update on your application" in r.text

    client.post(f"/updates/{event_id}/undo")
    r = client.get("/tracker")
    assert "Applied <span>1</span>" in r.text
    assert "New from your inbox" not in client.get("/dashboard").text


def test_cron_endpoint_requires_secret(client):
    assert client.post("/cron/sync").status_code == 403
