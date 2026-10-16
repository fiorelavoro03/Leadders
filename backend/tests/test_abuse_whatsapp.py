"""Iteration 14: anti-abuso chat, usage, WhatsApp settings, account lockout, acchiappo dominio."""
import os
import time
import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
ADMIN_NAME = os.environ["ADMIN_NAME"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
BROWSER = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0 (X11; Linux) TestAgent/14",
           "Content-Type": "application/json"}

mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def reset_login_attempts():
    key = " ".join(ADMIN_NAME.lower().split())
    mdb.login_attempts.delete_many({"identifier": {"$regex": f":{key}$"}})
    mdb.login_attempts.delete_many({"identifier": f"acct:{key}"})


def full_login():
    import pyotp
    s = requests.Session()
    s.headers.update({"X-Requested-With": "XMLHttpRequest"})
    r = s.post(f"{API}/auth/login", json={"identifier": ADMIN_NAME, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    step = r.json()
    secret = step.get("secret") if step.get("setup_required") else \
        mdb.users.find_one({"name_key": " ".join(ADMIN_NAME.lower().split())})["totp_secret"]
    r2 = s.post(f"{API}/auth/totp/verify", json={"mfa_token": step["mfa_token"], "code": pyotp.TOTP(secret).now()})
    assert r2.status_code == 200, r2.text
    return r2.json()["token"]


@pytest.fixture(scope="module")
def admin():
    reset_login_attempts()
    s = requests.Session()
    s.headers.update({**BROWSER, "Authorization": f"Bearer {full_login()}"})
    orig = s.get(f"{API}/settings").json()
    # alza temporaneamente il tetto IP (tutto il traffico di test esce dallo stesso IP)
    s.put(f"{API}/settings", json={"limiti": {"max_sessioni_ip_giorno": 100000}})
    yield s
    s.put(f"{API}/settings", json={"limiti": {**orig["limiti"], "max_sessioni_ip_giorno": 8, "max_messaggi_sessione": 30},
                                   "notifiche": {k: orig["notifiche"][k] for k in ("telefono_consulente", "nome_consulente")},
                                   "acchiappo": {"dominio": orig["acchiappo"].get("dominio", "")}})
    reset_login_attempts()


# --- chat/start anti-abuso ---
def test_chat_start_without_xrw_403(admin):
    r = requests.post(f"{API}/chat/start", json={}, headers={"User-Agent": "Mozilla/5.0 TestAgent"})
    assert r.status_code == 403


def test_chat_start_short_ua_403(admin):
    r = requests.post(f"{API}/chat/start", json={}, headers={"X-Requested-With": "XMLHttpRequest", "User-Agent": "x"})
    assert r.status_code == 403


def test_chat_start_honeypot_400(admin):
    r = requests.post(f"{API}/chat/start", json={"website": "x"}, headers=BROWSER)
    assert r.status_code == 400


def test_chat_start_ok(admin):
    r = requests.post(f"{API}/chat/start", json={}, headers=BROWSER)
    assert r.status_code == 200
    assert isinstance(r.json()["session_id"], str)


def test_chat_message_without_xrw_403(admin):
    sid = requests.post(f"{API}/chat/start", json={}, headers=BROWSER).json()["session_id"]
    r = requests.post(f"{API}/chat/message", json={"session_id": sid, "text": "ciao"},
                      headers={"User-Agent": "Mozilla/5.0 TestAgent"})
    assert r.status_code == 403


def test_chat_message_min_interval_429(admin):
    # max_messaggi_sessione=0 → nessuna chiamata LLM; il check intervallo viene prima del tetto sessione
    admin.put(f"{API}/settings", json={"limiti": {"max_messaggi_sessione": 0}})
    try:
        sid = requests.post(f"{API}/chat/start", json={}, headers=BROWSER).json()["session_id"]
        c = requests.Session()
        r1 = c.post(f"{API}/chat/message", json={"session_id": sid, "text": "a"}, headers=BROWSER)
        r2 = c.post(f"{API}/chat/message", json={"session_id": sid, "text": "b"}, headers=BROWSER)
        assert "lunghezza massima" in r1.json()["detail"]
        assert r2.status_code == 429 and "Un attimo" in r2.json()["detail"]
    finally:
        admin.put(f"{API}/settings", json={"limiti": {"max_messaggi_sessione": 30}})


def test_ip_daily_limit_429(admin):
    # conteggio corrente per l'IP visto dal backend (ultimo hop)
    sid = requests.post(f"{API}/chat/start", json={}, headers=BROWSER)
    assert sid.status_code == 200
    day = time.strftime("%Y-%m-%d", time.gmtime())
    doc = mdb.usage_daily.find_one({"day": day, "key": {"$regex": "^start:"}}, sort=[("count", -1)])
    current = doc["count"]
    admin.put(f"{API}/settings", json={"limiti": {"max_sessioni_ip_giorno": current + 1}})
    try:
        r1 = requests.post(f"{API}/chat/start", json={}, headers=BROWSER)
        r2 = requests.post(f"{API}/chat/start", json={}, headers=BROWSER)
        assert r1.status_code == 200, r1.text
        assert r2.status_code == 429, r2.text
    finally:
        admin.put(f"{API}/settings", json={"limiti": {"max_sessioni_ip_giorno": 100000}})


def test_max_messaggi_sessione_429(admin):
    admin.put(f"{API}/settings", json={"limiti": {"max_messaggi_sessione": 0}})
    try:
        sid = requests.post(f"{API}/chat/start", json={}, headers=BROWSER).json()["session_id"]
        r = requests.post(f"{API}/chat/message", json={"session_id": sid, "text": "ciao"}, headers=BROWSER)
        assert r.status_code == 429
    finally:
        admin.put(f"{API}/settings", json={"limiti": {"max_messaggi_sessione": 30}})


# --- usage ---
def test_usage_authed(admin):
    r = admin.get(f"{API}/settings/usage")
    assert r.status_code == 200
    d = r.json()
    assert set(d) >= {"giorno", "sessioni", "messaggi", "ip_attivi"}
    assert isinstance(d["sessioni"], int) and d["sessioni"] > 0


def test_usage_unauth_401():
    assert requests.get(f"{API}/settings/usage").status_code == 401


# --- WhatsApp ---
def test_test_whatsapp_no_phone_400(admin):
    admin.put(f"{API}/settings", json={"notifiche": {"telefono_consulente": ""}})
    r = admin.post(f"{API}/settings/test-whatsapp")
    assert r.status_code == 400 and "telefono" in r.json()["detail"].lower()


def test_test_whatsapp_not_configured_400(admin):
    admin.put(f"{API}/settings", json={"notifiche": {"telefono_consulente": "+39 333 1234567"}})
    r = admin.post(f"{API}/settings/test-whatsapp")
    assert r.status_code == 400 and "non configurato" in r.json()["detail"].lower()


def test_test_whatsapp_unauth():
    assert requests.post(f"{API}/settings/test-whatsapp", headers=BROWSER).status_code in (401, 403)


def test_public_whatsapp_reflects(admin):
    admin.put(f"{API}/settings", json={"notifiche": {"telefono_consulente": "+39 333 1234567", "nome_consulente": "Marco"}})
    p = requests.get(f"{API}/settings/public").json()
    assert p["whatsapp"]["telefono"] == "+39 333 1234567"
    assert p["whatsapp"]["nome_consulente"] == "Marco"
    assert "fascia_richiamo" in p["whatsapp"]
    admin.put(f"{API}/settings", json={"notifiche": {"telefono_consulente": "", "nome_consulente": ""}})
    p = requests.get(f"{API}/settings/public").json()
    assert p["whatsapp"]["telefono"] == "" and p["whatsapp"]["nome_consulente"] == ""


def test_settings_new_sections_defaults(admin):
    d = admin.get(f"{API}/settings").json()
    assert d["limiti"]["max_messaggi_giorno"] == 3000
    assert d["notifiche"]["whatsapp_cliente"] in (True, False)
    assert "dominio" in d["acchiappo"]


def test_acchiappo_dominio_persist(admin):
    admin.put(f"{API}/settings", json={"acchiappo": {"dominio": "test-dominio.example"}})
    assert requests.get(f"{API}/settings/public").json()["acchiappo"]["dominio"] == "test-dominio.example"
    admin.put(f"{API}/settings", json={"acchiappo": {"dominio": ""}})
    assert requests.get(f"{API}/settings/public").json()["acchiappo"]["dominio"] == ""


# --- login lockout per account (XFF diversi) ---
def test_account_lockout_with_rotating_xff(admin):
    reset_login_attempts()
    try:
        statuses = []
        for i in range(6):
            r = requests.post(f"{API}/auth/login", json={"identifier": ADMIN_NAME, "password": "wrong-pass"},
                              headers={"X-Forwarded-For": f"10.9.{i}.{i + 1}"})
            statuses.append(r.status_code)
        assert statuses[:5] == [401] * 5, statuses
        assert statuses[5] == 429, statuses
        acct = mdb.login_attempts.find_one({"identifier": f"acct:{' '.join(ADMIN_NAME.lower().split())}"})
        assert acct and acct["count"] >= 5
    finally:
        reset_login_attempts()
    r = requests.post(f"{API}/auth/login", json={"identifier": ADMIN_NAME, "password": ADMIN_PASSWORD})
    assert r.status_code == 200
