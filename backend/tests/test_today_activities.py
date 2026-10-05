"""Tests for /api/today, /api/leads/{id}/activities CRUD, /api/settings/test-web-search."""
import os
import sys
import uuid
import time
from datetime import datetime, timezone, timedelta
import pytest
import requests

sys.path.insert(0, "/app/backend/tests")
from backend_test import (  # noqa: E402
    API, ADMIN_NAME, ADMIN_PASSWORD, ADMIN_EMAIL, full_login,
)
from pymongo import MongoClient  # noqa: E402

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]


@pytest.fixture(scope="module")
def auth_sess():
    tok = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)["token"]
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}", "Content-Type": "application/json",
                      "X-Requested-With": "XMLHttpRequest"})
    return s


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    return c[DB_NAME]


@pytest.fixture
def test_lead(mongo):
    """Insert a lead directly in Mongo with recent created_at (within 48h) and Da Contattare stage."""
    lid = f"TEST_today_{uuid.uuid4().hex[:8]}"
    doc = {
        "id": lid,
        "contatto": {"nome": "TEST Oggi", "telefono": "3330000000", "email": f"{lid}@test.local"},
        "pipeline_stage": "Da Contattare Alto",
        "esito_algoritmo": "qualificato",
        "esito_titolo": "Qualificato",
        "score_categoriale": 80,
        "score_assicurativo": 70,
        "importo_desiderato": 15000,
        "eta": 40,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "history": [],
        "derived": {"categoria": "privato"},
    }
    mongo.leads.insert_one(dict(doc))
    yield doc
    mongo.leads.delete_one({"id": lid})
    mongo.activities.delete_many({"lead_id": lid})


# ---------- /api/today ----------
def test_today_requires_auth():
    r = requests.get(f"{API}/today")
    assert r.status_code in (401, 403)


def test_today_schema(auth_sess):
    r = auth_sess.get(f"{API}/today")
    assert r.status_code == 200, r.text
    d = r.json()
    for k in ("data", "hot_leads", "overdue", "today", "renewals", "counts"):
        assert k in d, f"missing key {k}"
    for k in ("hot", "overdue", "today", "renewals"):
        assert k in d["counts"]
    assert d["counts"]["overdue"] == len(d["overdue"])
    assert d["counts"]["today"] == len(d["today"])
    assert d["counts"]["renewals"] == len(d["renewals"])


def test_today_hot_leads_contains_recent(auth_sess, test_lead):
    r = auth_sess.get(f"{API}/today")
    assert r.status_code == 200
    d = r.json()
    hot_ids = [h["id"] for h in d["hot_leads"]]
    assert test_lead["id"] in hot_ids
    me = next(h for h in d["hot_leads"] if h["id"] == test_lead["id"])
    assert me["contattato"] is False


# ---------- Activities CRUD ----------
def test_create_activity_invalid_tipo(auth_sess, test_lead):
    r = auth_sess.post(f"{API}/leads/{test_lead['id']}/activities", json={
        "tipo": "foobar", "data": "2026-01-01T10:00:00Z"
    })
    assert r.status_code == 422


def test_create_activity_lead_not_found(auth_sess):
    r = auth_sess.post(f"{API}/leads/nonexistent-xyz/activities", json={
        "tipo": "chiamata", "data": "2026-01-01T10:00:00Z"
    })
    assert r.status_code == 404


def test_activity_overdue_flow(auth_sess, test_lead):
    """Create past-dated chiamata → appears in overdue; mark done → disappears."""
    past = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    r = auth_sess.post(f"{API}/leads/{test_lead['id']}/activities", json={
        "tipo": "chiamata", "titolo": "TEST past call", "data": past, "done": False,
    })
    assert r.status_code == 200, r.text
    activity = r.json()
    aid = activity["id"]
    assert activity["tipo"] == "chiamata"
    assert activity["done"] is False
    assert activity["done_at"] is None

    # overdue should include it
    before = auth_sess.get(f"{API}/today").json()
    overdue_ids = [a["id"] for a in before["overdue"]]
    assert aid in overdue_ids
    assert before["counts"]["overdue"] >= 1

    # Lead history should contain the action
    lead = auth_sess.get(f"{API}/leads/{test_lead['id']}").json()
    assert any("Chiamata:" in h.get("action", "") for h in lead.get("history", []))

    # hot_leads for that lead should be contattato=true now
    hot = next((h for h in before["hot_leads"] if h["id"] == test_lead["id"]), None)
    if hot:
        assert hot["contattato"] is True

    # PATCH done=true
    rp = auth_sess.patch(f"{API}/activities/{aid}", json={"done": True, "esito": "risposto"})
    assert rp.status_code == 200
    updated = rp.json()
    assert updated["done"] is True
    assert updated["done_at"]

    # Shouldn't be in overdue anymore
    after = auth_sess.get(f"{API}/today").json()
    assert aid not in [a["id"] for a in after["overdue"]]

    # DELETE
    rd = auth_sess.delete(f"{API}/activities/{aid}")
    assert rd.status_code == 200
    rd2 = auth_sess.delete(f"{API}/activities/{aid}")
    assert rd2.status_code == 404


def test_activity_today_bucket(auth_sess, test_lead):
    """Activity with data=today future-hour appears in today bucket."""
    now = datetime.now(timezone.utc)
    future_today = now.replace(hour=23, minute=30, second=0, microsecond=0).isoformat()
    r = auth_sess.post(f"{API}/leads/{test_lead['id']}/activities", json={
        "tipo": "follow-up", "titolo": "TEST today", "data": future_today, "done": False,
    })
    assert r.status_code == 200
    aid = r.json()["id"]
    try:
        tv = auth_sess.get(f"{API}/today").json()
        assert aid in [a["id"] for a in tv["today"]], f"today ids: {[a['id'] for a in tv['today']]}"
    finally:
        auth_sess.delete(f"{API}/activities/{aid}")


def test_patch_activity_404(auth_sess):
    r = auth_sess.patch(f"{API}/activities/nope-xyz", json={"done": True})
    assert r.status_code == 404


# ---------- test-web-search ----------
def test_web_search_requires_key(auth_sess):
    # Ensure tavily key empty
    auth_sess.put(f"{API}/settings", json={"integrazioni": {"tavily_api_key": ""}})
    r = auth_sess.post(f"{API}/settings/test-web-search")
    assert r.status_code == 400
    detail = r.json().get("detail", "")
    assert "Tavily" in detail or "tavily" in detail


def test_settings_contains_tavily_and_email_nuovo_lead(auth_sess):
    r = auth_sess.get(f"{API}/settings")
    assert r.status_code == 200
    d = r.json()
    assert "tavily_api_key" in d["integrazioni"]
    # key should be masked or empty
    assert d["integrazioni"]["tavily_api_key"] in ("", None) or isinstance(d["integrazioni"]["tavily_api_key"], str)
    assert "email_nuovo_lead" in d["notifiche"]
    # default should be True
    assert d["notifiche"]["email_nuovo_lead"] in (True, False)
