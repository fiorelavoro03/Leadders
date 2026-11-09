"""Iter 28: lead parziale (chat/contatto), webhook firmato, cron recupero, tracking settings, regex cellulare in chat."""
import asyncio
import hashlib
import hmac
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
import requests
from pymongo import MongoClient
from dotenv import dotenv_values

from backend_test import full_login, ADMIN_NAME, ADMIN_PASSWORD, API

BENV = dotenv_values("/app/backend/.env")
CRON_SECRET = BENV["WEBHOOK_CRON_SECRET"]
mdb = MongoClient(BENV["MONGO_URL"])[BENV["DB_NAME"]]
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
CREATED_LEADS = []


def anon():
    s = requests.Session()
    s.headers.update({"X-Requested-With": "XMLHttpRequest", "User-Agent": UA, "Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    s.headers.update({"Authorization": f"Bearer {d['token']}", "Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module", autouse=True)
def restore_settings():
    orig = mdb.settings.find_one({"key": "site"}, {"_id": 0}) or {}
    snap = {k: orig.get(k) for k in ("webhook", "recupero", "tracking")}
    yield
    s = requests.Session()
    d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    s.headers.update({"Authorization": f"Bearer {d['token']}"})
    payload = {k: v for k, v in snap.items() if v is not None}
    defaults = {"webhook": {"attivo": False, "url": "", "secret": ""}, "recupero": {"attivo": False},
                "tracking": {"meta_pixel_id": "", "meta_capi_token": "", "ga4_measurement_id": "", "ga4_api_secret": "", "tiktok_pixel_id": "", "tiktok_access_token": ""}}
    for k, v in defaults.items():
        payload.setdefault(k, v)
    s.put(f"{API}/settings", json=payload)
    for lid in CREATED_LEADS:
        mdb.leads.delete_one({"id": lid})


def start_session():
    r = anon().post(f"{API}/chat/start", json={"source": "leadders"})
    assert r.status_code == 200, r.text
    return r.json()["session_id"]


# ---------- chat/contatto: lead parziale ----------
class TestContatto:
    def test_partial_lead_created(self, admin):
        sid = start_session()
        r = anon().post(f"{API}/chat/contatto", json={"session_id": sid, "telefono": "333 1234567", "nome": "TEST_Parziale", "page_url": "https://x/", "event_id": "TEST_evt1"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["ok"] is True and isinstance(d["lead_id"], str)
        CREATED_LEADS.append(d["lead_id"])
        g = admin.get(f"{API}/leads/{d['lead_id']}")
        assert g.status_code == 200, g.text
        L = g.json()
        assert L["parziale"] is True
        assert L["esito_algoritmo"] == "incompleto"
        assert L["contatto"]["telefono"] == "+393331234567"
        assert L["pipeline_stage"] == "Nuovo"
        # second call same session -> same lead
        r2 = anon().post(f"{API}/chat/contatto", json={"session_id": sid, "telefono": "333 1234568"})
        assert r2.status_code == 200
        assert r2.json()["lead_id"] == d["lead_id"]
        assert mdb.leads.count_documents({"id": d["lead_id"]}) == 1
        sess = mdb.chat_sessions.find_one({"id": sid})
        assert sess["lead_id"] == d["lead_id"]
        assert sess["contatto_parziale"]["telefono"] == "+393331234567"

    def test_invalid_phone_and_missing_session(self):
        sid = start_session()
        r = anon().post(f"{API}/chat/contatto", json={"session_id": sid, "telefono": "abcdefg"})
        assert r.status_code in (400, 422), r.text
        r = anon().post(f"{API}/chat/contatto", json={"session_id": "nope-nope", "telefono": "3331234567"})
        assert r.status_code == 404


# ---------- settings: public/masking ----------
class TestSettings:
    def test_public_tracking_only_ids(self, admin):
        r = admin.put(f"{API}/settings", json={"tracking": {"meta_pixel_id": "TEST123", "meta_capi_token": "tokmeta9999", "ga4_measurement_id": "G-TEST",
                                                              "ga4_api_secret": "ga4sec8888", "tiktok_pixel_id": "", "tiktok_access_token": "tiktok7777"},
                                                 "webhook": {"secret": "whsecret1234"}})
        assert r.status_code == 200, r.text
        pub = requests.get(f"{API}/settings/public").json()
        assert set(pub["tracking"].keys()) == {"meta_pixel_id", "ga4_measurement_id", "tiktok_pixel_id"}
        assert pub["tracking"]["meta_pixel_id"] == "TEST123"
        txt = json.dumps(pub)
        for sec in ("tokmeta9999", "ga4sec8888", "tiktok7777", "whsecret1234"):
            assert sec not in txt
        g = admin.get(f"{API}/settings").json()
        assert g["webhook"]["secret"].startswith("••••") and g["webhook"]["secret"].endswith("1234")
        for k, tail in (("meta_capi_token", "9999"), ("ga4_api_secret", "8888"), ("tiktok_access_token", "7777")):
            assert g["tracking"][k].startswith("••••") and g["tracking"][k].endswith(tail)
        # re-sending masked value must not overwrite
        admin.put(f"{API}/settings", json={"tracking": g["tracking"]})
        db_doc = mdb.settings.find_one({"key": "site"})
        assert db_doc["tracking"]["meta_capi_token"] == "tokmeta9999"

    def test_webhook_url_localhost_rejected(self, admin):
        r = admin.put(f"{API}/settings", json={"webhook": {"attivo": True, "url": "http://127.0.0.1:9999/hook", "secret": "s3cret"}})
        print("localhost webhook:", r.status_code, r.text[:200])
        assert r.status_code >= 400

    def test_webhook_public_url_accepted(self, admin):
        """Un URL pubblico https (es. httpbin / Zapier / Make) DEVE essere accettato."""
        r = admin.put(f"{API}/settings", json={"webhook": {"attivo": False, "url": "https://httpbin.org/post", "secret": "s3cret"}})
        print("public webhook PUT:", r.status_code, r.text[:200])
        assert r.status_code == 200, r.text
        t = admin.post(f"{API}/settings/test-webhook")
        print("test-webhook:", t.status_code, t.text[:200])
        assert t.status_code == 200 and t.json().get("ok") is True


# ---------- webhook signature (unit, in-process with local receiver) ----------
def test_send_webhook_signature_unit(monkeypatch):
    sys.path.insert(0, "/app/backend")
    import outbound, company_data
    got = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            got["body"] = self.rfile.read(int(self.headers["Content-Length"]))
            got["headers"] = dict(self.headers)
            self.send_response(200); self.end_headers()

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    monkeypatch.setattr(outbound, "pinned_url", lambda u: (u, "127.0.0.1", "127.0.0.1"))
    lead = {"id": "TEST_x", "parziale": True, "contatto": {"telefono": "+393331234567"}, "esito_algoritmo": "incompleto"}
    st = asyncio.run(outbound.send_webhook({"attivo": True, "url": f"http://127.0.0.1:{srv.server_port}/hook", "secret": "s3cret"}, lead, "lead.partial"))
    assert st == 200
    h = got["headers"]
    assert h["X-Leadders-Event"] == "lead.partial"
    ts = h["X-Leadders-Timestamp"]
    exp = hmac.new(b"s3cret", f"{ts}.".encode() + got["body"], hashlib.sha256).hexdigest()
    assert h["X-Leadders-Signature"] == f"sha256={exp}"
    assert json.loads(got["body"])["lead"]["parziale"] is True


# ---------- cron recupero ----------
class TestCron:
    def test_no_token(self):
        assert requests.post(f"{API}/cron/recupero").status_code == 401
        assert requests.post(f"{API}/cron/recupero", headers={"Authorization": "Bearer wrong"}).status_code == 401

    def test_disabled_skipped(self, admin):
        admin.put(f"{API}/settings", json={"recupero": {"attivo": False}})
        r = requests.post(f"{API}/cron/recupero", headers={"Authorization": f"Bearer {CRON_SECRET}"})
        assert r.status_code == 200 and r.json()["accepted"] is True
        rid = r.json()["run_id"]
        time.sleep(2)
        run = mdb.cron_runs.find_one({"run_id": rid})
        assert run["result"] == {"skipped": "disattivato"}

    def test_enabled_twilio_missing(self, admin):
        sid = start_session()
        rc = anon().post(f"{API}/chat/contatto", json={"session_id": sid, "telefono": "3330001111", "nome": "TEST_Cron"})
        assert rc.status_code == 200
        CREATED_LEADS.append(rc.json()["lead_id"])
        # backdate session so it becomes eligible
        mdb.chat_sessions.update_one({"id": sid}, {"$set": {"updated_at": "2020-01-01T00:00:00+00:00"}})
        admin.put(f"{API}/settings", json={"recupero": {"attivo": True, "minuti_attesa": 15, "canale": "sms"}})
        r = requests.post(f"{API}/cron/recupero", headers={"Authorization": f"Bearer {CRON_SECRET}"})
        assert r.status_code == 200
        rid = r.json()["run_id"]
        time.sleep(4)
        run = mdb.cron_runs.find_one({"run_id": rid})
        print("cron result:", run.get("result"))
        assert "result" in run and run["result"]["errori"] >= 1
        s = mdb.chat_sessions.find_one({"id": sid})
        assert "recupero_inviato" in s
        admin.put(f"{API}/settings", json={"recupero": {"attivo": False}})
        # idempotency via x-webhook-id
        r2 = requests.post(f"{API}/cron/recupero", headers={"Authorization": f"Bearer {CRON_SECRET}", "X-Webhook-Id": rid})
        assert r2.json().get("duplicate") is True


# ---------- chat/message regex cellulare ----------
def test_chat_message_phone_regex():
    sid = start_session()
    s = anon()
    r = s.post(f"{API}/chat/message", json={"session_id": sid, "text": "Liquidità extra"})
    print("msg1:", r.status_code, r.text[:200])
    assert r.status_code == 200, r.text
    r = s.post(f"{API}/chat/message", json={"session_id": sid, "text": "il mio numero è 3391234567"})
    print("msg2:", r.status_code, r.text[:200])
    assert r.status_code == 200, r.text
    sess = mdb.chat_sessions.find_one({"id": sid})
    assert sess["contatto_parziale"]["telefono"] == "+393391234567"
