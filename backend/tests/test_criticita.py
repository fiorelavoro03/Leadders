"""Criticità aziendali: GET /api/criticita, PATCH /api/leads/{id}/verifica-azienda, stats.criticita_aperte."""
import os
import pytest
import requests
from pymongo import MongoClient

from backend_test import API, ADMIN_NAME, ADMIN_PASSWORD, ADMIN_EMAIL, full_login

DEMO_ID = "b39466a1-4305-499d-8cc0-0305724ada56"
CONS_EMAIL = "test_cons_criticita@example.com"
CONS_NAME = "Test Consulente Criticita"
CONS_PWD = "TestPwd123!"


def _db():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def adm():
    s = requests.Session()
    d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {d['token']}"})
    yield s
    # restore demo lead
    s.patch(f"{API}/leads/{DEMO_ID}/verifica-azienda", json={"stato": "aperta", "assegnato_a": "", "note": ""})
    s.patch(f"{API}/leads/{DEMO_ID}/stage", json={"pipeline_stage": "Valutazione Manuale"})


def _patch(s, body, lid=DEMO_ID):
    return s.patch(f"{API}/leads/{lid}/verifica-azienda", json=body)


def _find(items):
    return next((i for i in items if i["id"] == DEMO_ID), None)


# List
def test_list_unauth():
    r = requests.get(f"{API}/criticita")
    assert r.status_code == 401


def test_list_contains_demo(adm):
    # ensure starting state
    assert _patch(adm, {"stato": "aperta", "assegnato_a": ""}).status_code == 200
    r = adm.get(f"{API}/criticita")
    assert r.status_code == 200
    d = r.json()
    card = _find(d["items"])
    assert card, "lead demo assente"
    assert card["criticita"] == ["crisi aziendale", "cassa integrazione cigs in corso dal 2025"]
    assert card["verifica"]["stato"] == "aperta"
    assert card["azienda"] == "Acciaierie Demo SpA"
    assert card["rischio"] == "alto"
    assert d["conteggi"]["aperta"] >= 1
    assert set(d["conteggi"]) == {"aperta", "in_verifica", "fattibile", "non_fattibile"}
    assert len(d["consulenti"]) >= 1
    assert all("password_hash" not in u and "totp_secret" not in u for u in d["consulenti"])


def test_stats_criticita_aperte(adm):
    r = adm.get(f"{API}/stats")
    assert r.status_code == 200
    assert r.json()["criticita_aperte"] >= 1


# Assign + note
def test_assign_and_note(adm):
    r = _patch(adm, {"assegnato_a": ADMIN_EMAIL})
    assert r.status_code == 200, r.text
    lead = r.json()
    v = lead["verifica_azienda"]
    assert v["assegnato_a"] == ADMIN_EMAIL.lower()
    assert v["stato"] == "in_verifica"
    assert any("Verifica azienda assegnata a" in h["action"] for h in lead["history"])
    r = _patch(adm, {"note": "verificato con HR: CIG termina a marzo"})
    assert r.status_code == 200
    assert r.json()["verifica_azienda"]["note"] == "verificato con HR: CIG termina a marzo"
    iv = adm.get(f"{API}/criticita", params={"stato": "in_verifica"}).json()["items"]
    assert _find(iv) and _find(iv)["verifica"]["note"] == "verificato con HR: CIG termina a marzo"
    ap = adm.get(f"{API}/criticita", params={"stato": "aperta"}).json()["items"]
    assert _find(ap) is None
    assert adm.get(f"{API}/stats").json()["criticita_aperte"] >= 1


# Consulente permissions
def test_consulente_forbidden(adm):
    adm.delete(f"{API}/users/{CONS_EMAIL}")
    r = adm.post(f"{API}/users", json={"email": CONS_EMAIL, "name": CONS_NAME, "role": "consulente", "password": CONS_PWD})
    assert r.status_code == 200, r.text
    try:
        s = requests.Session()
        d = full_login(s, CONS_NAME, CONS_PWD)
        assert d["user"]["role"] == "consulente"
        s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {d['token']}"})
        assert s.get(f"{API}/criticita").status_code == 200
        assert _patch(s, {"assegnato_a": CONS_EMAIL}).status_code == 403
        assert _patch(s, {"assegnato_a": ""}).status_code == 403
        # lead assigned to admin, not to him
        assert _patch(s, {"stato": "fattibile"}).status_code == 403
        assert _patch(s, {"stato": "non_fattibile"}).status_code == 403
        # note allowed for any authenticated user
        r = _patch(s, {"note": "verificato con HR: CIG termina a marzo"})
        assert r.status_code == 200
        # assign to consulente -> he can decide
        assert _patch(adm, {"assegnato_a": CONS_EMAIL}).status_code == 200
        r = _patch(s, {"stato": "fattibile"})
        assert r.status_code == 200
        assert r.json()["verifica_azienda"]["decisa_da"] == CONS_NAME
        # reset for next test
        assert _patch(adm, {"stato": "in_verifica", "assegnato_a": ADMIN_EMAIL}).status_code == 200
        adm.patch(f"{API}/leads/{DEMO_ID}/stage", json={"pipeline_stage": "Valutazione Manuale"})
    finally:
        assert adm.delete(f"{API}/users/{CONS_EMAIL}").status_code == 200


# Decisions
def test_fattibile_then_non_fattibile(adm):
    r = _patch(adm, {"stato": "fattibile"})
    assert r.status_code == 200
    lead = r.json()
    assert lead["verifica_azienda"]["stato"] == "fattibile"
    assert lead["verifica_azienda"]["decisa_da"]
    assert lead["verifica_azienda"]["decisa_il"]
    assert lead["pipeline_stage"] == "Nuovo"
    assert any("Verifica azienda: Fattibile" in h["action"] for h in lead["history"])
    got = adm.get(f"{API}/leads/{DEMO_ID}").json()
    assert got["pipeline_stage"] == "Nuovo"
    r = _patch(adm, {"stato": "non_fattibile"})
    assert r.status_code == 200
    assert r.json()["pipeline_stage"] == "Non Fattibile KO"
    assert r.json()["verifica_azienda"]["stato"] == "non_fattibile"
    # restore
    r = _patch(adm, {"stato": "aperta", "assegnato_a": ""})
    assert r.status_code == 200
    assert r.json()["verifica_azienda"]["stato"] == "aperta"
    assert r.json()["verifica_azienda"]["assegnato_a"] is None
    r = adm.patch(f"{API}/leads/{DEMO_ID}/stage", json={"pipeline_stage": "Valutazione Manuale"})
    assert r.status_code == 200
    assert adm.get(f"{API}/leads/{DEMO_ID}").json()["pipeline_stage"] == "Valutazione Manuale"


# Errors
def test_errors(adm):
    other = _db().leads.find_one({"$or": [{"criticita_azienda": {"$exists": False}}, {"criticita_azienda": []},
                                          {"criticita_azienda": None}]}, {"id": 1})
    assert other, "nessun lead senza criticità"
    assert _patch(adm, {"note": "x"}, other["id"]).status_code == 400
    assert _patch(adm, {"stato": "boh"}).status_code == 422
    assert _patch(adm, {"note": "x"}, "nonexistent-id").status_code == 404
    assert _patch(adm, {"assegnato_a": "nobody@nowhere.it"}).status_code == 404
