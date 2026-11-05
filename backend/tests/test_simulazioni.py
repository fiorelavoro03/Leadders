"""Simulazioni clienti (admin): GET/POST/DELETE /api/admin/simulazioni. Max n=2 (costo LLM)."""
import os
import time
from datetime import datetime, timezone, timedelta
import pytest
import requests
from backend_test import API, ADMIN_NAME, ADMIN_PASSWORD, full_login

SIM = {}


@pytest.fixture(scope="module")
def admin():
    d = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {d['token']}"})
    return s


def _sim_leads(admin):
    r = admin.get(f"{API}/leads")
    assert r.status_code == 200
    data = r.json()
    items = data if isinstance(data, list) else data.get("items") or data.get("leads") or []
    return [l for l in items if l.get("source") == "simulazione"]


# ---- status ----
def test_status_unauth():
    r = requests.get(f"{API}/admin/simulazioni")
    assert r.status_code == 401


def test_status_admin(admin):
    r = admin.get(f"{API}/admin/simulazioni")
    assert r.status_code == 200
    d = r.json()
    print("STATUS", d)
    assert d["running"] is False
    assert isinstance(d["presenti"], int)
    SIM["presenti_iniziali"] = d["presenti"]


# ---- validation ----
@pytest.mark.parametrize("n", [0, 200, -1])
def test_start_invalid_n(admin, n):
    r = admin.post(f"{API}/admin/simulazioni", json={"n": n})
    assert r.status_code == 422


def test_start_unauth():
    r = requests.post(f"{API}/admin/simulazioni", json={"n": 1}, headers={"X-Requested-With": "XMLHttpRequest"})
    assert r.status_code in (401, 403)


def test_delete_unauth():
    r = requests.delete(f"{API}/admin/simulazioni", headers={"X-Requested-With": "XMLHttpRequest"})
    assert r.status_code in (401, 403)


# ---- run n=2 ----
def test_run_two(admin):
    before_ids = {l["id"] for l in _sim_leads(admin)}
    t0 = datetime.now(timezone.utc) - timedelta(seconds=10)
    r = admin.post(f"{API}/admin/simulazioni", json={"n": 2})
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
    g = admin.get(f"{API}/admin/simulazioni").json()
    assert g["running"] is True and g["totale"] == 2
    r2 = admin.post(f"{API}/admin/simulazioni", json={"n": 1})
    assert r2.status_code == 409
    deadline = time.time() + 240
    while time.time() < deadline:
        g = admin.get(f"{API}/admin/simulazioni").json()
        if not g["running"]:
            break
        time.sleep(5)
    print("FINAL", g)
    assert g["running"] is False, "timeout 4 min"
    assert g["completate"] + g["errori"] == 2
    SIM["final"] = g
    new = [l for l in _sim_leads(admin) if l["id"] not in before_ids]
    print("NEW LEADS", [(l["contatto"].get("nome"), l.get("pipeline_stage"), l.get("created_at")) for l in new])
    assert len(new) == g["completate"]
    for l in new:
        assert datetime.fromisoformat(l["created_at"].replace("Z", "+00:00")) >= t0
        assert l["contatto"].get("nome")
        assert l.get("structured")
        assert l.get("pipeline_stage")
    assert g["completate"] == 2, f"errori={g['errori']} ultimo={g.get('ultimo')}"


# ---- delete ----
def test_delete_all(admin):
    presenti = admin.get(f"{API}/admin/simulazioni").json()["presenti"]
    r = admin.delete(f"{API}/admin/simulazioni")
    assert r.status_code == 200
    assert r.json()["eliminati"] == presenti
    assert admin.get(f"{API}/admin/simulazioni").json()["presenti"] == 0
    assert _sim_leads(admin) == []
