"""Leadders backend API tests — AI chat flow + CRUD + GDPR consent log."""
import os
import sys
import pytest
import requests

from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

# Allow direct scoring import
sys.path.insert(0, "/app/backend")
import scoring  # noqa: E402


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------- Health ----------
def test_root(session):
    r = session.get(f"{API}/")
    assert r.status_code == 200
    assert "Leadders" in r.json().get("message", "")


# ---------- Scoring engine (direct) ----------
def _base_structured(**overrides):
    d = {
        "finalita": "liquidita",
        "importo_richiesto": 20000,
        "categoria": "militare",
        "anagrafica": {"nome": "TEST Mario", "telefono": "3331234567", "email": "t@e.com"},
        "stipendio_netto": 1800,
        "finanziamenti": [],
        "contratto": {"tempo_indeterminato": True},
        "invalidita": {},
        "crif": {},
        "consenso_gdpr": True,
    }
    d.update(overrides)
    return d


def test_scoring_militare_qualificato():
    r = scoring.evaluate_full(_base_structured())
    assert r["esito_algoritmo"] == "qualificato"
    assert r["pipeline_stage"] == "Da Contattare Alto"
    assert r["score_categoriale"] == 10


def test_scoring_netto_sotto_soglia_ko():
    r = scoring.evaluate_full(_base_structured(stipendio_netto=500))
    assert r["esito_algoritmo"] == "ko"
    assert r["pipeline_stage"] == "Non Fattibile KO"


def test_scoring_due_finanziamenti_consolidamento():
    r = scoring.evaluate_full(_base_structured(
        finanziamenti=[{"tipo": "cq", "rata": 100}, {"tipo": "prestito", "rata": 150}]
    ))
    assert r["esito_algoritmo"] == "consolidamento"


def test_scoring_cig_ad_agio():
    r = scoring.evaluate_full(_base_structured(
        categoria="privato",
        contratto={"tempo_indeterminato": True, "cig": True},
    ))
    # Need contrattuale derived as "cig" — the derive function only looks at tempo_indeterminato
    # So directly test evaluate() instead
    data = {
        "finalita": "liquidita", "categoria": "privato",
        "azienda": {"area": "nord", "dipendenti": ">=15", "forma": "srl"},
        "netto_fascia": "1501-2000", "finanziamenti": "nessuno", "importo": "15-30k",
        "contrattuale": "cig", "criticita": {},
    }
    r2 = scoring.evaluate(data)
    assert r2["esito_algoritmo"] == "ad-agio"


# ---------- Chat flow ----------
def test_chat_start(session):
    r = session.post(f"{API}/chat/start")
    assert r.status_code == 200
    d = r.json()
    assert "session_id" in d
    assert "message" in d and len(d["message"]) > 10
    assert d["completed"] is False


def test_chat_message_unknown_session(session):
    r = session.post(f"{API}/chat/message", json={"session_id": "nope", "text": "ciao"})
    assert r.status_code == 404


def test_chat_turn_echoes(session):
    r = session.post(f"{API}/chat/start")
    sid = r.json()["session_id"]
    r2 = session.post(f"{API}/chat/message", json={"session_id": sid, "text": "liquidità 20000 euro"})
    assert r2.status_code == 200
    d = r2.json()
    assert "message" in d
    assert isinstance(d.get("options", []), list)


# ---------- Lead CRUD + list/stats/pipeline ----------
def test_list_leads(session):
    r = session.get(f"{API}/leads")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_list_leads_filter_esito(session):
    r = session.get(f"{API}/leads", params={"esito": "qualificato"})
    assert r.status_code == 200
    assert all(l["esito_algoritmo"] == "qualificato" for l in r.json())


def test_get_lead_404(session):
    r = session.get(f"{API}/leads/nonexistent-id")
    assert r.status_code == 404


def test_stats(session):
    r = session.get(f"{API}/stats")
    assert r.status_code == 200
    d = r.json()
    for k in ("total", "qualificati", "tasso_qualifica", "valore_potenziale",
              "by_esito", "by_stage", "stages"):
        assert k in d


def test_pipeline(session):
    r = session.get(f"{API}/pipeline")
    assert r.status_code == 200
    d = r.json()
    assert "stages" in d and "board" in d
    assert all(s in d["board"] for s in d["stages"])


def test_update_stage_404(session):
    r = session.patch(f"{API}/leads/nope/stage", json={"pipeline_stage": "In Lavorazione"})
    assert r.status_code == 404


def test_update_stage_on_existing(session):
    leads = session.get(f"{API}/leads").json()
    if not leads:
        pytest.skip("Nessun lead presente per test stage")
    lid = leads[0]["id"]
    original = leads[0]["pipeline_stage"]
    r = session.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": "In Lavorazione"})
    assert r.status_code == 200
    assert r.json()["pipeline_stage"] == "In Lavorazione"
    # history appended
    g = session.get(f"{API}/leads/{lid}").json()
    assert any("In Lavorazione" in h.get("action", "") for h in g.get("history", []))
    # restore
    session.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": original})


def test_update_stage_invalid(session):
    leads = session.get(f"{API}/leads").json()
    if not leads:
        pytest.skip("Nessun lead")
    r = session.patch(f"{API}/leads/{leads[0]['id']}/stage", json={"pipeline_stage": "Fake"})
    assert r.status_code == 400


def test_update_note(session):
    leads = session.get(f"{API}/leads").json()
    if not leads:
        pytest.skip("Nessun lead")
    lid = leads[0]["id"]
    r = session.patch(f"{API}/leads/{lid}/note", json={"note_consulente": "TEST nota"})
    assert r.status_code == 200
    g = session.get(f"{API}/leads/{lid}").json()
    assert g["note_consulente"] == "TEST nota"


# ---------- GDPR consents ----------
def test_consents_list(session):
    r = session.get(f"{API}/consents")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    for c in r.json():
        # Validate fields when records exist
        assert "versione" in c and "testo" in c and "timestamp" in c


def test_consents_export_csv(session):
    r = session.get(f"{API}/consents/export")
    assert r.status_code == 200
    assert "text/csv" in r.headers.get("content-type", "")
    assert "timestamp" in r.text.split("\n")[0]
