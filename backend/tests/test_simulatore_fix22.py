"""Iteration 22: simulatore.answer rules, persona pensionato, simulazione n=1 senza notifiche + DELETE consent_log."""
import os
import sys
import time
import pytest
import requests
from pymongo import MongoClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import simulatore  # noqa: E402
from backend_test import API, ADMIN_NAME, ADMIN_PASSWORD, full_login  # noqa: E402

P = {**simulatore.persona(), "cat": "privato", "nome": "Mario Verdi", "eta": 47, "tel": "3331234567",
     "email": "mario.verdi1@example.com", "azienda": "Fincantieri", "consenso": True}


# ---- answer() unit ----
def test_nome_e_telefono_contains_name():
    a = simulatore.answer(P, "Perfetto! Un consulente ti richiamerà: mi indichi nome e numero di telefono?", [])
    assert "Mario Verdi" in a and "Esercito" not in a


def test_nome_cognome_exact():
    a = simulatore.answer(P, "Grazie! Telefono ed email li ho. Mi manca solo il tuo nome e cognome", [])
    assert a == "Mario Verdi"


def test_societa_returns_azienda():
    assert simulatore.answer(P, "Come si chiama la società per cui lavori?", []) == "Fincantieri"


def test_eta():
    assert simulatore.answer(P, "Qual è la tua età?", []) == "47"


def test_consulente_not_ente():
    a = simulatore.answer(P, "Un consulente valuterà la pratica. Qual è il tuo numero di telefono?", [])
    assert a != "Fincantieri"


def test_consenso_options():
    assert simulatore.answer(P, "Un consulente ti richiamerà. Acconsenti?", ["Sì, acconsento", "No"]) == "Sì, acconsento"
    assert simulatore.answer({**P, "consenso": False}, "Un consulente ti richiamerà. Acconsenti?", ["Sì, acconsento", "No"]) == "No"


def test_fine_intervista():
    assert simulatore.answer(P, "ok [FINE_INTERVISTA]", []) is None


def test_pensionato_ages():
    ps = []
    while len(ps) < 200:
        p = simulatore.persona()
        if p["cat"] == "pensionato":
            ps.append(p)
    ratio = sum(p["eta"] <= 75 for p in ps) / len(ps)
    print("ratio<=75", ratio)
    assert ratio >= 0.8
    assert all(p["azienda"].startswith("ex ") for p in ps)
    assert all(60 <= p["eta"] <= 82 for p in ps)


def test_task_referenced():
    assert isinstance(simulatore._TASKS, set)


# ---- integration n=1 ----
@pytest.fixture(scope="module")
def admin():
    d = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {d['token']}"})
    return s


@pytest.fixture(scope="module")
def mdb():
    env = {}
    for line in open(os.path.join(os.path.dirname(__file__), "..", ".env")):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            env[k] = v.strip('"')
    return MongoClient(env["MONGO_URL"])[env["DB_NAME"]]


def test_run_one_and_delete(admin, mdb):
    before = {d["id"] for d in mdb.leads.find({"source": "simulazione"}, {"id": 1})}
    r = admin.post(f"{API}/admin/simulazioni", json={"n": 1})
    assert r.status_code == 200, r.text
    deadline = time.time() + 180
    g = {}
    while time.time() < deadline:
        g = admin.get(f"{API}/admin/simulazioni").json()
        if not g["running"]:
            break
        time.sleep(5)
    print("FINAL", g)
    assert g["running"] is False, "timeout 3 min"
    assert g["completate"] == 1, f"errori={g['errori']} ultimo={g.get('ultimo')}"
    assert g.get("ultimo")
    new = list(mdb.leads.find({"source": "simulazione", "id": {"$nin": list(before)}}, {"_id": 0}))
    assert len(new) == 1
    lead = new[0]
    print("LEAD", lead["contatto"], lead.get("pipeline_stage"), [h["action"] for h in lead["history"]])
    assert lead["contatto"]["nome"] and lead["contatto"]["nome"] != "Senza nome"
    for h in lead["history"]:
        assert "WhatsApp inviato" not in h["action"] and "email" not in h["action"].lower()
    sess = mdb.chat_sessions.find_one({"lead_id": lead["id"]}) or {}
    sids = [d["id"] for d in mdb.chat_sessions.find({"source": "simulazione"}, {"id": 1})]
    sim_ids = [d["id"] for d in mdb.leads.find({"source": "simulazione"}, {"id": 1})]
    print("consent before delete", mdb.consent_log.count_documents({"lead_id": lead["id"]}), "session", sess.get("id"))
    presenti = admin.get(f"{API}/admin/simulazioni").json()["presenti"]
    d = admin.delete(f"{API}/admin/simulazioni")
    assert d.status_code == 200
    assert d.json()["eliminati"] == presenti
    assert mdb.leads.count_documents({"id": lead["id"]}) == 0
    assert mdb.consent_log.count_documents({"$or": [{"lead_id": {"$in": sim_ids}}, {"session_id": {"$in": sids}}]}) == 0
    assert mdb.chat_sessions.count_documents({"source": "simulazione"}) == 0
    assert mdb.activities.count_documents({"lead_id": lead["id"]}) == 0
    assert mdb.reminders.count_documents({"lead_id": lead["id"]}) == 0
