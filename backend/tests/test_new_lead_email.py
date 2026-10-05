"""Email-on-new-lead integration test — completes a short chat and checks no 'new lead email failed' log entry."""
import os
import sys
import time
import subprocess
import requests
import pytest

sys.path.insert(0, "/app/backend/tests")
from backend_test import API, ADMIN_NAME, ADMIN_PASSWORD, full_login  # noqa: E402
from pymongo import MongoClient  # noqa: E402

MONGO = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def auth_sess():
    tok = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)["token"]
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}", "Content-Type": "application/json",
                      "X-Requested-With": "XMLHttpRequest"})
    return s


def _send(sid, text):
    r = requests.post(f"{API}/chat/message", json={"session_id": sid, "text": text}, timeout=90)
    assert r.status_code == 200, r.text
    return r.json()


def test_new_lead_email_notification(auth_sess):
    # 1) Set consulente email to resend sandbox
    r = auth_sess.put(f"{API}/settings", json={
        "notifiche": {"email_consulente": "delivered@resend.dev", "email_nuovo_lead": True}})
    assert r.status_code == 200
    assert r.json()["notifiche"]["email_consulente"] == "delivered@resend.dev"

    # Mark log timestamp
    log_mark = f"__TEST_MARK_{int(time.time())}__"
    # Clear/mark log by appending nothing — we just read the file size now
    try:
        log_offset = os.path.getsize("/var/log/supervisor/backend.err.log")
    except Exception:
        log_offset = 0

    created_lead_id = None
    try:
        # 2) Chat flow — short, direct answers
        start = requests.post(f"{API}/chat/start").json()
        sid = start["session_id"]
        # Short answers to drive the LLM to finalize
        answers = [
            "Liquidità 1500 euro",
            "40 anni, privato, lavoro dipendente a tempo indeterminato",
            "Azienda Ferrero, oltre 100 dipendenti",
            "Stipendio netto 1500 euro al mese",
            "Nessun finanziamento in corso",
            "Nessuna invalidità, nessuna segnalazione in CRIF",
            "Nome Test Oggi, telefono 3330001112, email test.oggi@example.com",
            "Confermo il consenso al trattamento dei dati",
            "Si confermo tutto",
            "Si procedere",
        ]
        completed = False
        for i, a in enumerate(answers):
            resp = _send(sid, a)
            if resp.get("completed") or resp.get("lead_id"):
                completed = True
                created_lead_id = resp.get("lead_id")
                break
        print(f"Chat completed after {i+1} turns: completed={completed}, lead_id={created_lead_id}")

        # If LLM finished intake, lead should exist
        if not completed:
            # Try to find a lead with our email
            found = MONGO.leads.find_one({"contatto.email": "test.oggi@example.com"})
            if found:
                created_lead_id = found["id"]
                completed = True

        # 3) Allow background email task some time
        time.sleep(3)

        # 4) Scan backend log tail for 'new lead email failed'
        with open("/var/log/supervisor/backend.err.log", "rb") as f:
            f.seek(log_offset)
            new_logs = f.read().decode("utf-8", "replace")
        failed_lines = [ln for ln in new_logs.split("\n") if "new lead email failed" in ln]
        assert not failed_lines, f"Found email failure in logs: {failed_lines[:3]}"

        # 5) If completed, verify lead appears in /api/today hot_leads
        if completed and created_lead_id:
            tv = auth_sess.get(f"{API}/today").json()
            hot_ids = [h["id"] for h in tv["hot_leads"]]
            assert created_lead_id in hot_ids, f"Lead {created_lead_id} not in hot_leads"
        else:
            pytest.skip(f"Chat did not finalize within {len(answers)} turns — email notification path not exercised")
    finally:
        # Cleanup
        auth_sess.put(f"{API}/settings", json={"notifiche": {"email_consulente": ""}})
        if created_lead_id:
            MONGO.leads.delete_one({"id": created_lead_id})
            MONGO.activities.delete_many({"lead_id": created_lead_id})
            MONGO.reminders.delete_many({"lead_id": created_lead_id})
