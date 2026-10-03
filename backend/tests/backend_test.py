"""Leadders backend API tests."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://credit-lead-system.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _submission(**overrides):
    base = {
        "finalita": "liquidita",
        "categoria": "militare",
        "sotto_categoria": None,
        "azienda": {},
        "netto_fascia": "1501-2000",
        "finanziamenti": "nessuno",
        "importo": "15-30k",
        "contrattuale": "indeterminato",
        "cig": {},
        "criticita": {},
        "contatto": {"nome": "TEST Mario", "telefono": "3331234567", "email": "test@example.com"},
        "gdpr_consenso": True,
        "gdpr_cessione": True,
    }
    base.update(overrides)
    return base


# ---------- Health ----------
def test_root(session):
    r = session.get(f"{API}/")
    assert r.status_code == 200
    assert "Leadders" in r.json().get("message", "")


# ---------- GDPR gate ----------
def test_gdpr_missing_returns_400(session):
    r = session.post(f"{API}/leads", json=_submission(gdpr_consenso=False))
    assert r.status_code == 400


# ---------- Esito routing ----------
def test_qualificato_militare(session):
    r = session.post(f"{API}/leads", json=_submission())
    assert r.status_code == 200
    d = r.json()
    assert d["esito_algoritmo"] == "qualificato"
    assert d["score_categoriale"] == 10
    assert d["pipeline_stage"] == "Da Contattare Alto"
    assert "id" in d


def test_ko_sotto_soglia(session):
    r = session.post(f"{API}/leads", json=_submission(netto_fascia="<700"))
    assert r.status_code == 200
    d = r.json()
    assert d["esito_algoritmo"] == "ko"
    assert d["pipeline_stage"] == "Non Fattibile KO"


def test_consolidamento(session):
    r = session.post(f"{API}/leads", json=_submission(finanziamenti="due-piu"))
    assert r.status_code == 200
    assert r.json()["esito_algoritmo"] == "consolidamento"


def test_adagio_cig(session):
    r = session.post(f"{API}/leads", json=_submission(contrattuale="cig", cig={"tipo": "ordinaria"}))
    assert r.status_code == 200
    assert r.json()["esito_algoritmo"] == "ad-agio"


# ---------- CRUD ----------
@pytest.fixture(scope="module")
def created_lead(session):
    r = session.post(f"{API}/leads", json=_submission())
    assert r.status_code == 200
    return r.json()


def test_list_leads(session, created_lead):
    r = session.get(f"{API}/leads")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert any(l["id"] == created_lead["id"] for l in r.json())


def test_list_leads_filter_esito(session):
    r = session.get(f"{API}/leads", params={"esito": "qualificato"})
    assert r.status_code == 200
    assert all(l["esito_algoritmo"] == "qualificato" for l in r.json())


def test_get_lead(session, created_lead):
    r = session.get(f"{API}/leads/{created_lead['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created_lead["id"]


def test_get_lead_404(session):
    r = session.get(f"{API}/leads/nonexistent-id")
    assert r.status_code == 404


def test_update_stage(session, created_lead):
    r = session.patch(f"{API}/leads/{created_lead['id']}/stage",
                      json={"pipeline_stage": "In Lavorazione"})
    assert r.status_code == 200
    assert r.json()["pipeline_stage"] == "In Lavorazione"
    # verify persistence + history
    g = session.get(f"{API}/leads/{created_lead['id']}").json()
    assert g["pipeline_stage"] == "In Lavorazione"
    assert any("In Lavorazione" in h.get("action", "") for h in g.get("history", []))


def test_update_stage_invalid(session, created_lead):
    r = session.patch(f"{API}/leads/{created_lead['id']}/stage",
                      json={"pipeline_stage": "FakeStage"})
    assert r.status_code == 400


def test_update_note(session, created_lead):
    r = session.patch(f"{API}/leads/{created_lead['id']}/note",
                      json={"note_consulente": "TEST nota"})
    assert r.status_code == 200
    g = session.get(f"{API}/leads/{created_lead['id']}").json()
    assert g["note_consulente"] == "TEST nota"


def test_stats(session):
    r = session.get(f"{API}/stats")
    assert r.status_code == 200
    d = r.json()
    for k in ("total", "qualificati", "tasso_qualifica", "valore_potenziale", "by_esito", "by_stage", "stages"):
        assert k in d


def test_pipeline(session):
    r = session.get(f"{API}/pipeline")
    assert r.status_code == 200
    d = r.json()
    assert "stages" in d and "board" in d
    assert all(s in d["board"] for s in d["stages"])


def test_delete_lead(session, created_lead):
    r = session.delete(f"{API}/leads/{created_lead['id']}")
    assert r.status_code == 200
    g = session.get(f"{API}/leads/{created_lead['id']}")
    assert g.status_code == 404
