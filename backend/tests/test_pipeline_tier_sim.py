# Iter16: pipeline stages rinominati, esito finale (Erogato/Perso), tier lead, simulatore rata
import os
import sys
import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.backend_test import full_login, ADMIN_NAME, ADMIN_PASSWORD  # noqa: E402
import scoring  # noqa: E402

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
NEW_STAGES = ['Nuovo', 'Contattato', 'In delibera', 'Erogato', 'Perso', 'Valutazione Manuale', 'Non Fattibile KO']
OLD_STAGES = ["Nuovo Lead", "Da Contattare Alto", "Da Contattare Std", "In Lavorazione", "Consolidamento",
              "Incubatore Ad Agio", "Referral Attivo", "B2B Pipeline"]


@pytest.fixture(scope="module")
def s():
    d = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {d['token']}"})
    return sess


# ---- Pipeline stages ----
def test_pipeline_stages(s):
    r = s.get(f"{API}/pipeline")
    assert r.status_code == 200
    d = r.json()
    assert d["stages"] == NEW_STAGES
    assert list(d["board"].keys()) == NEW_STAGES
    order = {"gold": 0, "silver": 1, "bronze": 2}
    for st, cards in d["board"].items():
        ranks = [order.get(c.get("tier"), 3) for c in cards]
        assert ranks == sorted(ranks), f"tier sort broken in {st}"


def test_no_old_stages(s):
    leads = s.get(f"{API}/leads").json()
    assert len(leads) > 0
    bad = [l["pipeline_stage"] for l in leads if l.get("pipeline_stage") in OLD_STAGES]
    assert not bad, bad
    assert all(l.get("pipeline_stage") in NEW_STAGES for l in leads), {l.get("pipeline_stage") for l in leads}


def test_old_stage_rejected(s):
    lead = s.get(f"{API}/leads").json()[0]
    r = s.patch(f"{API}/leads/{lead['id']}/stage", json={"pipeline_stage": "Da Contattare Alto"})
    assert r.status_code == 400


# ---- Esito finale ----
def test_esito_finale_flow(s):
    lead = s.get(f"{API}/leads").json()[0]
    lid, orig = lead["id"], lead["pipeline_stage"]
    try:
        r = s.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": "Erogato",
                    "esito_finale": {"importo": "25000", "banca": "Banca Test", "note": "ok"}})
        assert r.status_code == 200, r.text
        ef = r.json()["esito_finale"]
        assert ef["importo"] == 25000.0 and ef["banca"] == "Banca Test" and ef["stato"] == "Erogato"
        assert ef["operatore"] and ef["note"] == "ok" and ef["ts"]
        g = s.get(f"{API}/leads/{lid}").json()
        assert g["pipeline_stage"] == "Erogato"
        assert any("Esito finale: Erogato" in h["action"] for h in g["history"])

        r = s.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": "Perso",
                    "esito_finale": {"motivo": "Non interessato"}})
        assert r.status_code == 200
        ef = r.json()["esito_finale"]
        assert ef["motivo"] == "Non interessato" and ef["stato"] == "Perso" and ef["importo"] is None
    finally:
        r = s.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": orig})
        assert r.status_code == 200
        g = s.get(f"{API}/leads/{lid}").json()
        assert g["pipeline_stage"] == orig
        assert g["esito_finale"]["stato"] == "Perso" and g["esito_finale"]["motivo"] == "Non interessato"


def test_esito_invalid_importo(s):
    """importo non numerico non dovrebbe produrre 500"""
    lead = s.get(f"{API}/leads").json()[0]
    lid, orig = lead["id"], lead["pipeline_stage"]
    try:
        r = s.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": "Erogato",
                    "esito_finale": {"importo": "abc"}})
        assert r.status_code in (200, 400, 422), r.status_code
    finally:
        s.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": orig})


# ---- Unit: tier + simulazione ----
BASE = {"categoria": "pubblico", "stipendio_netto": 1700, "importo_richiesto": 20000, "eta": 40,
        "anzianita_anni": 10, "contratto": {"tempo_indeterminato": True}}


def ev(**kw):
    d = dict(BASE)
    d.update(kw)
    return scoring.evaluate_full(d)


def test_tier_gold():
    r = ev()
    assert r["tier"] == "gold" and r["pipeline_stage"] == "Nuovo"


def test_tier_silver():
    assert ev(categoria="privato", azienda={"numero_dipendenti": 300})["tier"] == "silver"


def test_tier_bronze():
    assert ev(categoria="privato", azienda={"numero_dipendenti": 10})["tier"] == "bronze"


def test_tier_ko_eta():
    r = ev(eta=80)
    assert r["tier"] is None and r["pipeline_stage"] == "Non Fattibile KO"


def test_simulazione_ok():
    r = ev()
    sim = r["simulazione"]
    assert [p["durata_mesi"] for p in sim["piani"]] == [60, 84, 96, 120]
    assert sim["consigliato"] is not None
    assert sim["consigliato"]["rata"] <= r["rata"]["rata_massima"]
    assert sim["importo_massimo_120"] > 0 and sim["tan_indicativo"] == 0.065


def test_simulazione_non_sostenibile():
    r = ev(importo_richiesto=60000, stipendio_netto=800)
    sim = r["simulazione"]
    assert sim["consigliato"] is None
    assert sim["importo_massimo_120"] > 0
