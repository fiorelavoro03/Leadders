"""Tests for new 'external company agent' feature (criticita_azienda / azienda_analysis)."""
import os
import sys
import time
import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

sys.path.insert(0, "/app/backend")
import scoring  # noqa: E402


@pytest.fixture(scope="module")
def mongo():
    return MongoClient(MONGO_URL)[DB_NAME]


# ------- Unit: scoring._apply_company_analysis -------
def _priv_base():
    return {
        "categoria": "privato", "stipendio_netto": 1500, "eta": 40,
        "azienda": {"nome": "Acme", "numero_dipendenti": 200, "area": "nord"},
        "finanziamenti": [], "crif": {}, "invalidita": {},
        "contratto": {"tempo_indeterminato": True},
    }


def test_scoring_without_company_analysis_unchanged():
    r = scoring.evaluate_full(_priv_base())
    assert r["esito_algoritmo"] == "qualificato"
    assert r["pipeline_stage"] in ("Da Contattare Alto", "Nuovo")  # stage unificati in "Nuovo"
    assert not r.get("criticita_azienda")
    assert "flag-azienda-criticita" not in r["tags"]


def test_scoring_with_company_criticita_moves_to_manuale():
    data = _priv_base()
    data["azienda_analysis"] = {
        "cassa_integrazione": "straordinaria",
        "crisi_aziendale": True,
        "rischio": "alto",
    }
    r = scoring.evaluate_full(data)
    assert r["esito_algoritmo"] == "qualificato", f"must NOT be KO, got {r['esito_algoritmo']}"
    assert r["pipeline_stage"] == "Valutazione Manuale"
    crit = r.get("criticita_azienda") or []
    assert any("crisi aziendale" in c for c in crit), crit
    assert any("cassa integrazione straordinaria" in c for c in crit), crit
    assert "flag-azienda-criticita" in r["tags"]


def test_scoring_company_only_rischio_alto():
    data = _priv_base()
    data["azienda_analysis"] = {"rischio": "alto"}
    r = scoring.evaluate_full(data)
    assert "rischio aziendale alto" in (r.get("criticita_azienda") or [])
    assert r["pipeline_stage"] == "Valutazione Manuale"


# ------- Integration: chat flow with LLM (Alitalia / Ferrero) -------
ALITALIA_FLOW = [
    "20000 euro per debiti",
    "45",
    "Privato",
    "Sì",
    "Lavoro alla Alitalia, circa 2000 dipendenti",
]
FERRERO_FLOW = [
    "20000 euro per debiti",
    "45",
    "Privato",
    "Sì",
    "Lavoro in Ferrero, circa 6000 dipendenti",
]


def _run_chat(messages, max_turns=8):
    s = requests.Session()
    start = s.post(f"{API}/chat/start").json()
    sid = start["session_id"]
    last_reply = start.get("message", "")
    for text in messages[:max_turns]:
        r = s.post(f"{API}/chat/message", json={"session_id": sid, "text": text})
        assert r.status_code == 200, r.text
        d = r.json()
        last_reply = d.get("message", "")
        time.sleep(0.5)
    return sid, last_reply


def test_chat_detects_alitalia_company_criticita(mongo):
    sid, last_reply = _run_chat(ALITALIA_FLOW)
    # allow a small window for async persistence
    doc = None
    for _ in range(5):
        doc = mongo.chat_sessions.find_one({"id": sid})
        if doc and doc.get("azienda_analysis"):
            break
        time.sleep(1)
    assert doc is not None, "session non trovata"
    az = doc.get("azienda_analysis")
    assert az is not None, f"azienda_analysis mancante. Ultima reply: {last_reply[:200]}"
    nome = (az.get("nome_rilevato") or "").lower()
    assert "alitalia" in nome or "ita" in nome, f"nome_rilevato={nome!r}"
    # criticita o cassa_integrazione popolate (Alitalia -> CIGS storica, procedure)
    crit = az.get("criticita") or []
    cig = (az.get("cassa_integrazione") or "").lower()
    procedure = (az.get("procedure_concorsuali") or "").lower()
    assert crit or cig not in ("", "nessuna nota") or procedure not in ("", "nessuna nota"), (
        f"nessuna criticita rilevata per Alitalia: crit={crit} cig={cig!r} proc={procedure!r}"
    )
    # il bot non deve dire KO/non fattibile
    low = last_reply.lower()
    assert "non fattibile" not in low and "ko" not in low, f"reply con KO: {last_reply}"


def test_chat_healthy_company_ferrero(mongo):
    sid, last_reply = _run_chat(FERRERO_FLOW)
    doc = None
    for _ in range(5):
        doc = mongo.chat_sessions.find_one({"id": sid})
        if doc and doc.get("azienda_analysis"):
            break
        time.sleep(1)
    assert doc is not None
    az = doc.get("azienda_analysis") or {}
    # presente ma criticita probabilmente vuote (azienda sana)
    assert az, "azienda_analysis dovrebbe essere presente per Ferrero"
    nome = (az.get("nome_rilevato") or "").lower()
    assert "ferrero" in nome, f"nome_rilevato={nome!r}"
    # last_reply must not contain KO/non fattibile
    assert "non fattibile" not in last_reply.lower()
