"""Iter 29: GET /api/leads?limit= (clamp 1..2000, ordine created_at desc) + lead parziale visibile in top-5."""
import os
import sys

import pytest
import requests
from pymongo import MongoClient
from dotenv import dotenv_values

sys.path.insert(0, os.path.dirname(__file__))
from backend_test import full_login, ADMIN_NAME, ADMIN_PASSWORD, API  # noqa: E402

BENV = dotenv_values("/app/backend/.env")
mdb = MongoClient(BENV["MONGO_URL"])[BENV["DB_NAME"]]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
CREATED = []


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    s.headers.update({"Authorization": f"Bearer {d['token']}"})
    yield s
    for lid in CREATED:
        mdb.leads.delete_one({"id": lid})


def browser():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/json"})
    return s


# leads limit
def test_limit_5_sorted(admin):
    r = admin.get(f"{API}/leads", params={"limit": 5})
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list) and len(data) <= 5
    ts = [d.get("created_at") for d in data]
    assert ts == sorted(ts, reverse=True)
    assert all("_id" not in d for d in data)


@pytest.mark.parametrize("lim", [0, -3, 99999])
def test_limit_clamped(admin, lim):
    r = admin.get(f"{API}/leads", params={"limit": lim})
    assert r.status_code == 200, r.text
    n = len(r.json())
    if lim <= 0:
        assert n <= 1
    else:
        assert n <= 2000


def test_limit_requires_auth():
    r = requests.get(f"{API}/leads", params={"limit": 5})
    assert r.status_code == 401


def test_limit_non_int(admin):
    r = admin.get(f"{API}/leads", params={"limit": "abc"})
    assert r.status_code == 422


# partial lead appears at top
def test_partial_lead_is_newest(admin):
    b = browser()
    r = b.post(f"{API}/chat/start", json={"source": "leadders"})
    assert r.status_code == 200, r.text
    sid = r.json()["session_id"]
    r = b.post(f"{API}/chat/contatto", json={"session_id": sid, "telefono": "3391234567", "nome": "TEST_Iter29"})
    assert r.status_code == 200, r.text
    lid = r.json()["lead_id"]
    CREATED.append(lid)
    top = admin.get(f"{API}/leads", params={"limit": 5}).json()
    assert top[0]["id"] == lid
    assert top[0]["parziale"] is True
