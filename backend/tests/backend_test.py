"""Leadders backend API tests — JWT auth + AI chat + CRUD + GDPR + rate limiting."""
import os
import secrets
import sys
import time
import pytest
import requests

_orig_session = requests.Session


class _BrowserLikeSession(_orig_session):
    """Come il frontend: header anti-CSRF su ogni richiesta con cookie."""
    def __init__(self):
        super().__init__()
        self.headers["X-Requested-With"] = "XMLHttpRequest"


requests.Session = _BrowserLikeSession

from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
ADMIN_EMAIL = os.environ["ADMIN_EMAIL"]
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
ADMIN_NAME = os.environ["ADMIN_NAME"]
WEBHOOK_CRON_SECRET = os.environ["WEBHOOK_CRON_SECRET"]

sys.path.insert(0, "/app/backend")
import scoring  # noqa: E402


@pytest.fixture(scope="module")
def anon():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def token():
    data = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)
    assert "token" in data and len(data["token"]) > 50
    assert data["user"]["email"] == ADMIN_EMAIL
    return data["token"]


def _totp_secret_from_db(name):
    from pymongo import MongoClient
    c = MongoClient(os.environ["MONGO_URL"])
    u = c[os.environ["DB_NAME"]].users.find_one({"name_key": " ".join(name.lower().split())})
    return u.get("totp_secret") if u else None


def full_login(sess, name, password):
    """Login a 2 passaggi: nome e cognome + password → codice Google Authenticator (TOTP)."""
    import pyotp
    r = sess.post(f"{API}/auth/login", json={"identifier": name, "password": password})
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    step = r.json()
    assert "token" not in step, "la sessione non deve aprirsi senza codice 2FA"
    secret = step.get("secret") if step.get("setup_required") else _totp_secret_from_db(name)
    r2 = sess.post(f"{API}/auth/totp/verify", json={"mfa_token": step["mfa_token"], "code": pyotp.TOTP(secret).now()})
    assert r2.status_code == 200, f"TOTP failed: {r2.status_code} {r2.text}"
    return r2.json()


@pytest.fixture(scope="module")
def auth_sess(token):
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    return s


# ---------- Health ----------
def test_root(anon):
    r = anon.get(f"{API}/")
    assert r.status_code == 200
    assert "Leadders" in r.json().get("message", "")


# ---------- AUTH ----------
def test_login_success():
    d = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)
    assert "token" in d and isinstance(d["token"], str)
    assert d["user"]["email"] == ADMIN_EMAIL
    assert d["user"]["role"] == "admin"
    assert d["user"]["totp_enabled"] is True


def test_login_by_full_name_requires_totp():
    r = requests.post(f"{API}/auth/login", json={"identifier": os.environ["ADMIN_NAME"], "password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d.get("mfa_required") is True and "mfa_token" in d and "token" not in d


def test_totp_wrong_code_401():
    r = requests.post(f"{API}/auth/login", json={"identifier": ADMIN_NAME, "password": ADMIN_PASSWORD}).json()
    r2 = requests.post(f"{API}/auth/totp/verify", json={"mfa_token": r["mfa_token"], "code": "000000"})
    assert r2.status_code == 401


def test_login_wrong_password():
    # Use throwaway email to avoid locking real admin
    r = requests.post(f"{API}/auth/login", json={"identifier": f"Nessuno {int(time.time())}", "password": "wrong"})
    assert r.status_code == 401


def test_auth_me_without_token(anon):
    r = anon.get(f"{API}/auth/me")
    assert r.status_code in (401, 403)


def test_auth_me_with_token(auth_sess):
    r = auth_sess.get(f"{API}/auth/me")
    assert r.status_code == 200
    d = r.json()
    assert d["email"] == ADMIN_EMAIL
    assert d["role"] == "admin"


def test_auth_me_bad_token(anon):
    r = anon.get(f"{API}/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert r.status_code == 401


# ---------- AUTH GATE: all CRM endpoints must be 401 without token ----------
@pytest.mark.parametrize("method,path", [
    ("GET", "/leads"),
    ("GET", "/leads/some-id"),
    ("PATCH", "/leads/some-id/stage"),
    ("PATCH", "/leads/some-id/note"),
    ("DELETE", "/leads/some-id"),
    ("GET", "/stats"),
    ("GET", "/pipeline"),
    ("GET", "/consents"),
    ("GET", "/consents/export"),
])
def test_crm_requires_auth(anon, method, path):
    url = f"{API}{path}"
    if method == "GET":
        r = anon.get(url)
    elif method == "PATCH":
        r = anon.patch(url, json={"pipeline_stage": "Contattato"})
    elif method == "DELETE":
        r = anon.delete(url)
    assert r.status_code in (401, 403), f"{method} {path} returned {r.status_code}, expected 401/403"


# ---------- BRUTE FORCE lockout ----------
def test_brute_force_lockout():
    """Use throwaway email to avoid locking real admin."""
    bogus = f"bruteforce-{int(time.time())}@test.local"
    statuses = []
    for i in range(6):
        r = requests.post(f"{API}/auth/login", json={"identifier": bogus, "password": "wrong"})
        statuses.append(r.status_code)
    # After 5 failures, 6th should be 429 (lockout)
    assert 429 in statuses, f"Expected 429 after 5 failures, got {statuses}"


# ---------- Scoring engine ----------
def _base(**ov):
    d = {"finalita": "liquidita", "importo_richiesto": 20000, "categoria": "militare",
         "anagrafica": {"nome": "TEST", "telefono": "333", "email": "t@e.com"},
         "stipendio_netto": 1800, "finanziamenti": [],
         "contratto": {"tempo_indeterminato": True}, "invalidita": {}, "crif": {},
         "consenso_gdpr": True}
    d.update(ov)
    return d


def test_scoring_militare_qualificato():
    r = scoring.evaluate_full(_base())
    assert r["esito_algoritmo"] == "qualificato"
    assert r["pipeline_stage"] == "Nuovo"
    assert r["tier"] == "gold"
    assert r["simulazione"]["piani"][-1]["durata_mesi"] == 120


def test_scoring_ko_sotto_soglia():
    r = scoring.evaluate_full(_base(stipendio_netto=500))
    assert r["esito_algoritmo"] == "ko"


def test_scoring_consolidamento():
    r = scoring.evaluate_full(_base(finanziamenti=[{"tipo": "cq", "rata": 100}, {"tipo": "prestito", "rata": 150}]))
    assert r["esito_algoritmo"] == "consolidamento"


def test_scoring_ad_agio_cig():
    data = {"finalita": "liquidita", "categoria": "privato",
            "azienda": {"area": "nord", "dipendenti": ">=15", "forma": "srl"},
            "netto_fascia": "1501-2000", "finanziamenti": "nessuno", "importo": "15-30k",
            "contrattuale": "cig", "criticita": {}}
    assert scoring.evaluate(data)["esito_algoritmo"] == "ad-agio"


# ---------- Public chat (no auth) ----------
def test_chat_start_no_auth(anon):
    r = anon.post(f"{API}/chat/start")
    assert r.status_code == 200
    d = r.json()
    assert "session_id" in d and d["completed"] is False


def test_chat_message_no_auth(anon):
    r = anon.post(f"{API}/chat/start")
    sid = r.json()["session_id"]
    r2 = anon.post(f"{API}/chat/message", json={"session_id": sid, "text": "liquidità 20000"})
    assert r2.status_code == 200
    assert "message" in r2.json()


def test_chat_message_404(anon):
    r = anon.post(f"{API}/chat/message", json={"session_id": "nope-xyz", "text": "ciao"})
    assert r.status_code == 404


def test_chat_message_max_length(anon):
    r = anon.post(f"{API}/chat/start")
    sid = r.json()["session_id"]
    big = "a" * 2001
    r2 = anon.post(f"{API}/chat/message", json={"session_id": sid, "text": big})
    assert r2.status_code == 422


# ---------- Authed CRUD ----------
def test_list_leads_authed(auth_sess):
    r = auth_sess.get(f"{API}/leads")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_stats_authed(auth_sess):
    r = auth_sess.get(f"{API}/stats")
    assert r.status_code == 200
    for k in ("total", "qualificati", "tasso_qualifica", "valore_potenziale", "by_esito", "by_stage", "stages"):
        assert k in r.json()


def test_pipeline_authed(auth_sess):
    r = auth_sess.get(f"{API}/pipeline")
    assert r.status_code == 200
    d = r.json()
    assert "stages" in d and "board" in d


def test_get_lead_404(auth_sess):
    r = auth_sess.get(f"{API}/leads/nonexistent-xyz")
    assert r.status_code == 404


def test_update_stage_invalid(auth_sess):
    leads = auth_sess.get(f"{API}/leads").json()
    if not leads:
        pytest.skip("no leads")
    r = auth_sess.patch(f"{API}/leads/{leads[0]['id']}/stage", json={"pipeline_stage": "Fake"})
    assert r.status_code == 400


def test_update_stage_and_note(auth_sess):
    leads = auth_sess.get(f"{API}/leads").json()
    if not leads:
        pytest.skip("no leads")
    lid = leads[0]["id"]
    original = leads[0]["pipeline_stage"]
    r = auth_sess.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": "Contattato"})
    assert r.status_code == 200
    r2 = auth_sess.patch(f"{API}/leads/{lid}/note", json={"note_consulente": "TEST nota auth"})
    assert r2.status_code == 200
    assert r2.json()["note_consulente"] == "TEST nota auth"
    auth_sess.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": original})


# ---------- GDPR consents (authed) ----------
def test_consents_authed(auth_sess):
    r = auth_sess.get(f"{API}/consents")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_consents_export_csv(auth_sess):
    r = auth_sess.get(f"{API}/consents/export")
    assert r.status_code == 200
    assert "text/csv" in r.headers.get("content-type", "")
    header = r.text.split("\n")[0]
    assert "timestamp" in header
    # CSV formula-injection neutralization: no raw cell begins with = + - @ (except in quoted values)
    # Lightweight check: any dangerous char at start-of-cell should be preceded by apostrophe
    for line in r.text.split("\n")[1:]:
        for cell in line.split(","):
            stripped = cell.strip('"').lstrip()
            if stripped and stripped[0] in ("=", "+", "-", "@"):
                # should start with apostrophe prefix
                assert cell.lstrip().startswith("'") or cell.lstrip().startswith('"\''), f"Formula injection risk: {cell}"


# ---------- NEW: Google auth session validation ----------
def test_google_session_short_422(anon):
    r = anon.post(f"{API}/auth/google/session", json={"session_id": "abc"})
    assert r.status_code == 422


def test_google_session_fake_401(anon):
    # Random 32-char session_id; real Emergent service will reject
    r = anon.post(f"{API}/auth/google/session", json={"session_id": "deadbeefdeadbeefdeadbeefdeadbeef"})
    assert r.status_code == 401


# ---------- NEW: auth/me via cookie ----------
def test_auth_me_via_cookie():
    s = requests.Session()
    full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    # Cookie should be set
    assert "session_token" in s.cookies.keys() or any(c.name == "session_token" for c in s.cookies)
    # Fresh session using only cookie (no Authorization header)
    r2 = s.get(f"{API}/auth/me")
    assert r2.status_code == 200
    assert r2.json()["email"] == ADMIN_EMAIL


# ---------- NEW: Settings endpoints ----------
def test_settings_public_no_auth(anon):
    r = anon.get(f"{API}/settings/public")
    assert r.status_code == 200
    d = r.json()
    assert "landing" in d and "chatbot" in d
    # Public chatbot must only expose nome_assistente
    assert set(d["chatbot"].keys()) == {"nome_assistente"}
    assert "istruzioni_extra" not in d["chatbot"]
    assert "saluto" not in d["chatbot"]


def test_settings_get_requires_auth(anon):
    r = anon.get(f"{API}/settings")
    assert r.status_code in (401, 403)


def test_settings_get_authed(auth_sess):
    r = auth_sess.get(f"{API}/settings")
    assert r.status_code == 200
    d = r.json()
    assert "landing" in d and "chatbot" in d and "soglie" in d
    assert "saluto" in d["chatbot"]


def test_settings_put_and_reflect(auth_sess, anon):
    # PUT partial update
    custom_saluto = "Ciao TEST, benvenuto nel nostro servizio di prova."
    custom_titolo = "90 secondi"
    r = auth_sess.put(f"{API}/settings", json={
        "landing": {"titolo_evidenziato": custom_titolo},
        "chatbot": {"saluto": custom_saluto},
        "soglie": {"netto_minimo": 750},
    })
    assert r.status_code == 200
    d = r.json()
    assert d["landing"]["titolo_evidenziato"] == custom_titolo
    assert d["chatbot"]["saluto"] == custom_saluto
    assert d["soglie"]["netto_minimo"] == 750
    # Public reflects landing change
    pub = anon.get(f"{API}/settings/public").json()
    assert pub["landing"]["titolo_evidenziato"] == custom_titolo
    # chat/start returns the new saluto
    cs = anon.post(f"{API}/chat/start").json()
    assert cs["message"] == custom_saluto
    # ---- RESTORE defaults ----
    default_saluto = (
        "Ciao, benvenuto in Leadders. Sono il tuo assistente per la cessione del quinto: "
        "in 2 minuti verifico se puoi accedere alla liquidità, senza impegno. "
        "Partiamo: **a cosa ti servirebbe la liquidità?**\n"
        "[OPZIONI] Liquidità extra | Estinguere debiti | Casa / ristrutturazione | Spesa urgente | Altro"
    )
    r2 = auth_sess.put(f"{API}/settings", json={
        "landing": {"titolo_evidenziato": "60 secondi"},
        "chatbot": {"saluto": default_saluto, "nome_assistente": "Assistente Leadders"},
        "soglie": {"netto_minimo": 800},
    })
    assert r2.status_code == 200


# ---------- NEW: Users management (admin only) ----------
TEST_USER_PW_EMAIL = "test_consulente_pw@leadders.test"
TEST_USER_GO_EMAIL = "test_consulente_go@leadders.test"
TEST_USER_PASSWORD = os.environ.get("TEST_USER_PASSWORD") or (secrets.token_urlsafe(12) + "A1!")


@pytest.fixture(scope="module", autouse=True)
def cleanup_test_users(auth_sess):
    yield
    for em in (TEST_USER_PW_EMAIL, TEST_USER_GO_EMAIL):
        try:
            auth_sess.delete(f"{API}/users/{em}")
        except Exception:
            pass


def test_users_requires_admin(anon):
    r = anon.get(f"{API}/users")
    assert r.status_code in (401, 403)


def test_users_list_authed(auth_sess):
    r = auth_sess.get(f"{API}/users")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert any(u["email"] == ADMIN_EMAIL for u in r.json())


def test_create_user_with_password(auth_sess):
    # Ensure clean state
    auth_sess.delete(f"{API}/users/{TEST_USER_PW_EMAIL}")
    r = auth_sess.post(f"{API}/users", json={
        "email": TEST_USER_PW_EMAIL, "name": "TEST PW", "role": "consulente",
        "password": TEST_USER_PASSWORD,
    })
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["email"] == TEST_USER_PW_EMAIL
    assert d["role"] == "consulente"
    assert d.get("has_password") is True
    # Verify list contains it
    users = auth_sess.get(f"{API}/users").json()
    assert any(u["email"] == TEST_USER_PW_EMAIL for u in users)


def test_create_user_google_only(auth_sess):
    auth_sess.delete(f"{API}/users/{TEST_USER_GO_EMAIL}")
    r = auth_sess.post(f"{API}/users", json={
        "email": TEST_USER_GO_EMAIL, "name": "TEST GO", "role": "consulente",
    })
    assert r.status_code == 200, r.text
    d = r.json()
    assert d.get("has_password") is False
    # List reflects google_only=True
    users = auth_sess.get(f"{API}/users").json()
    me = next((u for u in users if u["email"] == TEST_USER_GO_EMAIL), None)
    assert me is not None
    assert me.get("google_only") is True


def test_create_duplicate_user_409(auth_sess):
    r = auth_sess.post(f"{API}/users", json={
        "email": TEST_USER_PW_EMAIL, "name": "dup", "role": "consulente",
        "password": TEST_USER_PASSWORD,
    })
    assert r.status_code == 409


def test_delete_self_400(auth_sess):
    r = auth_sess.delete(f"{API}/users/{ADMIN_EMAIL}")
    assert r.status_code == 400


def test_created_user_can_login():
    data = full_login(requests.Session(), "TEST PW", TEST_USER_PASSWORD)
    assert data["user"]["role"] == "consulente"


def test_login_by_email_is_rejected():
    r = requests.post(f"{API}/auth/login", json={"identifier": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 401


def test_change_password_roundtrip():
    s = requests.Session()
    full_login(s, "TEST PW", TEST_USER_PASSWORD)
    new_pw = TEST_USER_PASSWORD + "x"
    assert s.post(f"{API}/auth/change-password", json={"current_password": "wrong-pw-123", "new_password": new_pw}).status_code == 401
    assert s.post(f"{API}/auth/change-password", json={"current_password": TEST_USER_PASSWORD, "new_password": new_pw}).status_code == 200
    r = requests.post(f"{API}/auth/login", json={"identifier": "TEST PW", "password": TEST_USER_PASSWORD})
    assert r.status_code == 401
    r = requests.post(f"{API}/auth/login", json={"identifier": "test pw", "password": new_pw})
    assert r.status_code == 200 and r.json().get("mfa_required")
    assert s.post(f"{API}/auth/change-password", json={"current_password": new_pw, "new_password": TEST_USER_PASSWORD}).status_code == 200


def test_google_only_user_cannot_login_with_password():
    r = requests.post(f"{API}/auth/login", json={
        "identifier": "TEST GO", "password": "anything-nope",
    })
    # 429 = rate limit IP condiviso con i test precedenti: comunque l'accesso è negato
    assert r.status_code in (401, 429)


def test_consulente_rbac():
    # Login as consulente
    token = full_login(requests.Session(), "TEST PW", TEST_USER_PASSWORD)["token"]
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    # PUT settings → 403
    assert s.put(f"{API}/settings", json={"landing": {}}).status_code == 403
    # GET users → 403
    assert s.get(f"{API}/users").status_code == 403
    # GET settings → 200
    assert s.get(f"{API}/settings").status_code == 200
    # GET leads → 200
    assert s.get(f"{API}/leads").status_code == 200


def test_delete_created_user(auth_sess):
    r = auth_sess.delete(f"{API}/users/{TEST_USER_PW_EMAIL}")
    assert r.status_code == 200
    r2 = auth_sess.delete(f"{API}/users/{TEST_USER_GO_EMAIL}")
    assert r2.status_code == 200
    # Verify deletion
    users = auth_sess.get(f"{API}/users").json()
    assert not any(u["email"] in (TEST_USER_PW_EMAIL, TEST_USER_GO_EMAIL) for u in users)


# ========================================================================
# NEW: Reminders endpoints
# ========================================================================
def test_reminders_requires_auth(anon):
    r = anon.get(f"{API}/reminders")
    assert r.status_code in (401, 403)


def test_reminders_list_authed(auth_sess):
    r = auth_sess.get(f"{API}/reminders")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_reminders_sync_idempotent(auth_sess):
    r1 = auth_sess.post(f"{API}/reminders/sync")
    assert r1.status_code == 200
    assert "created" in r1.json()
    r2 = auth_sess.post(f"{API}/reminders/sync")
    assert r2.status_code == 200
    # Second call should always be 0 (idempotent)
    assert r2.json()["created"] == 0


def test_reminders_send_404(auth_sess):
    r = auth_sess.post(f"{API}/reminders/nonexistent-xyz/send")
    assert r.status_code == 404


def test_reminders_send_existing(auth_sess):
    reminders_list = auth_sess.get(f"{API}/reminders").json()
    if not reminders_list:
        pytest.skip("no reminders in db to send")
    rid = reminders_list[0]["id"]
    r = auth_sess.post(f"{API}/reminders/{rid}/send")
    assert r.status_code == 200
    d = r.json()
    assert d["status"] in ("sent", "failed")
    assert isinstance(d["log"], list) and len(d["log"]) > 0


def test_reminders_run_due_consulente_forbidden():
    """Consulente must NOT be able to call run-due (admin only)."""
    # Create a temp consulente
    admin_token = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)["token"]
    adm = requests.Session()
    adm.headers.update({"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"})
    tmp_email = "test_rbac_rundue@leadders.test"
    tmp_pw = "Str0ngPass123!"
    adm.delete(f"{API}/users/{tmp_email}")
    cr = adm.post(f"{API}/users", json={"email": tmp_email, "name": "TEST RBAC", "role": "consulente", "password": tmp_pw})
    assert cr.status_code == 200
    try:
        tok = full_login(requests.Session(), "TEST RBAC", tmp_pw)["token"]
        s = requests.Session()
        s.headers.update({"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
        r = s.post(f"{API}/reminders/run-due")
        assert r.status_code == 403
    finally:
        adm.delete(f"{API}/users/{tmp_email}")


def test_reminders_run_due_admin(auth_sess):
    r = auth_sess.post(f"{API}/reminders/run-due")
    assert r.status_code == 200
    d = r.json()
    assert "processed" in d and "sent" in d and "failed" in d


# ========================================================================
# NEW: Cron reminders endpoint
# ========================================================================
def test_cron_reminders_no_auth(anon):
    r = anon.post(f"{API}/cron/reminders")
    assert r.status_code == 401


def test_cron_reminders_wrong_bearer(anon):
    r = anon.post(f"{API}/cron/reminders", headers={"Authorization": "Bearer wrong-token-xyz"})
    assert r.status_code == 401


def test_cron_reminders_correct_bearer_idempotency(anon):
    import uuid as _uuid
    wid = str(_uuid.uuid4())
    headers = {"Authorization": f"Bearer {WEBHOOK_CRON_SECRET}", "X-Webhook-Id": wid}
    r1 = anon.post(f"{API}/cron/reminders", headers=headers)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1.get("accepted") is True
    assert d1.get("duplicate") is not True
    # Repeat same X-Webhook-Id -> duplicate
    r2 = anon.post(f"{API}/cron/reminders", headers=headers)
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2.get("accepted") is True
    assert d2.get("duplicate") is True


# ========================================================================
# NEW: Settings notifiche / integrazioni masking
# ========================================================================
def test_settings_includes_notifiche_integrazioni(auth_sess):
    r = auth_sess.get(f"{API}/settings")
    assert r.status_code == 200
    d = r.json()
    assert "notifiche" in d
    assert "integrazioni" in d
    assert "twilio_token" in d["notifiche"]
    assert "openapi_token" in d["integrazioni"]


def test_settings_put_mask_and_preserve_secret(auth_sess):
    # 1) Set a real secret value
    r = auth_sess.put(f"{API}/settings", json={"notifiche": {"twilio_token": "ABCDEF123456"}})
    assert r.status_code == 200
    masked = r.json()["notifiche"]["twilio_token"]
    assert masked.endswith("3456")
    assert "ABCDEF" not in masked  # proper masking
    assert "•" in masked or "*" in masked or masked.startswith("•")
    # 2) PUT back with the masked value → secret must be preserved (not overwritten)
    r2 = auth_sess.put(f"{API}/settings", json={"notifiche": {"twilio_token": masked}})
    assert r2.status_code == 200
    assert r2.json()["notifiche"]["twilio_token"].endswith("3456")
    # Verify in GET too
    r3 = auth_sess.get(f"{API}/settings")
    assert r3.json()["notifiche"]["twilio_token"].endswith("3456")
    # 3) PUT with a new clear value → overwrites
    r4 = auth_sess.put(f"{API}/settings", json={"notifiche": {"twilio_token": "ZYXWVU987654"}})
    assert r4.status_code == 200
    assert r4.json()["notifiche"]["twilio_token"].endswith("7654")
    # ---- Restore: clear secret ----
    r5 = auth_sess.put(f"{API}/settings", json={"notifiche": {"twilio_token": "", "email_consulente": ""}})
    assert r5.status_code == 200
    assert r5.json()["notifiche"]["twilio_token"] == ""


def test_settings_public_hides_notifiche_integrazioni(anon):
    r = anon.get(f"{API}/settings/public")
    assert r.status_code == 200
    d = r.json()
    assert "notifiche" not in d
    assert "integrazioni" not in d


# ========================================================================
# NEW: Settings test-email / test-sms / test-infocamere
# ========================================================================
def test_settings_test_email_ok(auth_sess):
    # Set a known safe recipient (resend sandbox)
    auth_sess.put(f"{API}/settings", json={"notifiche": {"email_consulente": "delivered@resend.dev"}})
    try:
        r = auth_sess.post(f"{API}/settings/test-email")
        assert r.status_code == 200, r.text
        d = r.json()
        assert d.get("ok") is True
        assert d.get("to") == "delivered@resend.dev"
    finally:
        auth_sess.put(f"{API}/settings", json={"notifiche": {"email_consulente": ""}})


def test_settings_test_sms_missing_phone(auth_sess):
    # Ensure phone cleared
    auth_sess.put(f"{API}/settings", json={"notifiche": {"telefono_consulente": ""}})
    r = auth_sess.post(f"{API}/settings/test-sms")
    assert r.status_code == 400


def test_settings_test_sms_no_twilio(auth_sess):
    # Phone present, Twilio NOT configured → expect 502 with 'Twilio non configurato'
    auth_sess.put(f"{API}/settings", json={
        "notifiche": {"telefono_consulente": "+393331234567", "twilio_sid": "", "twilio_token": "", "twilio_from": ""}
    })
    try:
        r = auth_sess.post(f"{API}/settings/test-sms")
        assert r.status_code == 502
        # NOTE: Public URL is behind Cloudflare which rewrites upstream 5xx bodies
        # to an HTML error page. Backend emits JSON detail "Twilio non configurato...",
        # verifiable in backend logs; status code 502 is what we assert here.
    finally:
        auth_sess.put(f"{API}/settings", json={"notifiche": {"telefono_consulente": ""}})


def test_settings_test_infocamere_missing_token(auth_sess):
    # Ensure token empty
    auth_sess.put(f"{API}/settings", json={"integrazioni": {"openapi_token": ""}})
    r = auth_sess.post(f"{API}/settings/test-infocamere")
    assert r.status_code == 400


# ---------- Security audit: CSRF / CORS ----------
def test_csrf_cookie_mutation_without_header_is_blocked():
    s = _orig_session()  # nessun header X-Requested-With, come un sito terzo
    s.headers["X-Requested-With"] = "XMLHttpRequest"
    full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    del s.headers["X-Requested-With"]
    r = s.post(f"{API}/auth/change-password", json={"current_password": "x" * 8, "new_password": "y" * 8})
    assert r.status_code == 403
    s.headers["X-Requested-With"] = "XMLHttpRequest"
    r = s.post(f"{API}/auth/change-password", json={"current_password": "x" * 8, "new_password": "y" * 8})
    assert r.status_code == 401  # passa il guard, fallisce solo la password attuale


def test_cors_does_not_reflect_foreign_origin():
    r = requests.get(f"{API}/settings/public", headers={"Origin": "https://evil.example"})
    assert r.status_code == 200
    assert r.headers.get("Access-Control-Allow-Origin") != "https://evil.example"



# ---------- SEC audit extra: openapi_base_url validation ----------
def test_settings_openapi_base_url_rejects_non_https(auth_sess):
    r = auth_sess.put(f"{API}/settings", json={"integrazioni": {"openapi_base_url": "http://169.254.169.254"}})
    assert r.status_code == 400


def test_settings_openapi_base_url_rejects_foreign_host(auth_sess):
    r = auth_sess.put(f"{API}/settings", json={"integrazioni": {"openapi_base_url": "https://evil.example"}})
    assert r.status_code == 400


def test_settings_openapi_base_url_accepts_openapi_it(auth_sess):
    r = auth_sess.put(f"{API}/settings", json={"integrazioni": {"openapi_base_url": "https://imprese.openapi.it"}})
    assert r.status_code == 200
    assert r.json()["integrazioni"]["openapi_base_url"] == "https://imprese.openapi.it"


# ---------- SEC audit extra: consulente non vede neppure la maschera dei segreti ----------
def test_consulente_settings_secrets_are_empty(auth_sess):
    # admin imposta un token fittizio
    try:
        put = auth_sess.put(f"{API}/settings", json={"notifiche": {"twilio_token": "ABCDEFGH1234"}})
        assert put.status_code == 200
        # admin vede mascherato
        admin_view = auth_sess.get(f"{API}/settings").json()
        assert admin_view["notifiche"]["twilio_token"].startswith("•")
        assert admin_view["notifiche"]["twilio_token"].endswith("1234")

        # consulente vede ''
        cons_email = f"TEST_sec_{secrets.token_hex(3)}@example.com"
        cons_pw = TEST_USER_PASSWORD
        auth_sess.post(f"{API}/users", json={"email": cons_email, "name": "TEST SECCONS", "role": "consulente", "password": cons_pw})
        try:
            tok = full_login(requests.Session(), "TEST SECCONS", cons_pw)["token"]
            cs = requests.Session(); cs.headers.update({"Authorization": f"Bearer {tok}"})
            cons_view = cs.get(f"{API}/settings").json()
            assert cons_view["notifiche"]["twilio_token"] == ""
            assert cons_view["integrazioni"]["openapi_token"] == ""
        finally:
            auth_sess.delete(f"{API}/users/{cons_email}")
    finally:
        auth_sess.put(f"{API}/settings", json={"notifiche": {"twilio_token": ""}})


# ---------- SEC audit extra: Google OAuth con session_id fasullo ----------
def test_google_session_fake_session_id_401():
    r = requests.post(f"{API}/auth/google/session", json={"session_id": "fake-" + secrets.token_hex(8)})
    assert r.status_code == 401


# ---------- SEC audit extra: Set-Cookie SameSite=lax e HttpOnly dopo TOTP ----------
# NOTA: l'ingress Kubernetes riscrive SameSite=lax -> SameSite=None; Partitioned sulla rotta
# pubblica (preview emergent). Testiamo il backend direttamente su localhost:8001 per verificare
# il comportamento applicativo (il valore in uscita dall'ingress non è controllato dal backend).
def test_totp_verify_sets_lax_httponly_cookie():
    import pyotp
    s = requests.Session()
    s.headers["X-Requested-With"] = "XMLHttpRequest"
    r = s.post("http://localhost:8001/api/auth/login", json={"identifier": ADMIN_NAME, "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    step = r.json()
    secret = _totp_secret_from_db(ADMIN_NAME)
    r2 = s.post("http://localhost:8001/api/auth/totp/verify",
                json={"mfa_token": step["mfa_token"], "code": pyotp.TOTP(secret).now()})
    assert r2.status_code == 200
    set_cookie = r2.headers.get("set-cookie", "")
    assert "session_token=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie.replace("Lax", "lax")
    assert "Secure" in set_cookie


# ---------- SEC audit extra: Bearer bypassa CSRF guard ----------
def test_csrf_guard_not_applied_with_bearer(auth_sess):
    # auth_sess usa Bearer e NON ha cookie -> deve passare il guard anche senza X-Requested-With
    s = _orig_session()
    s.headers["Authorization"] = auth_sess.headers["Authorization"]  # Bearer only
    r = s.post(f"{API}/auth/change-password", json={"current_password": "x" * 8, "new_password": "y" * 8})
    assert r.status_code == 401  # non 403, il guard non si applica
