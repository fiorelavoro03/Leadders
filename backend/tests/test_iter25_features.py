"""Iter25: chat prefill (hero simulator), scheda PDF, recensioni settings, logo/favicon."""
import os
import copy
import pytest
import requests
from backend_test import full_login, ADMIN_NAME, ADMIN_PASSWORD, API, BASE_URL

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
HDR = {"X-Requested-With": "XMLHttpRequest", "User-Agent": UA, "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def admin():
    from pymongo import MongoClient
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].login_attempts.delete_many({})
    tok = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)["token"]
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}", **HDR})
    return s


# ---- Chat prefill ----
def test_chat_start_with_prefill():
    r = requests.post(f"{API}/chat/start", headers=HDR, json={
        "source": "leadders", "website": "",
        "prefill": {"importo": 20000, "durata_mesi": 120, "profilo": "Pensionato"}})
    if r.status_code == 429:
        pytest.skip("IP cap 429")
    assert r.status_code == 200, r.text
    m = r.json()["message"]
    assert "20.000 €" in m and "120 mesi" in m and "ho già registrato" in m


def test_chat_start_without_prefill():
    r = requests.post(f"{API}/chat/start", headers=HDR, json={"source": "leadders", "website": ""})
    if r.status_code == 429:
        pytest.skip("IP cap 429")
    assert r.status_code == 200
    assert "ho già registrato" not in r.json()["message"]


def test_chat_prefill_invalid_importo_422():
    r = requests.post(f"{API}/chat/start", headers=HDR, json={"source": "leadders", "website": "", "prefill": {"importo": 5}})
    assert r.status_code == 422


# ---- Public settings / recensioni ----
def test_public_recensioni():
    r = requests.get(f"{API}/settings/public")
    assert r.status_code == 200
    rec = r.json()["recensioni"]
    assert isinstance(rec, list) and len(rec) == 5
    for x in rec:
        assert set(["nome", "ruolo", "stelle", "testo"]) <= set(x)


# ---- PDF ----
def test_pdf_auth_and_404(admin):
    leads = admin.get(f"{API}/leads").json()
    items = leads if isinstance(leads, list) else leads.get("items") or leads.get("leads") or []
    assert items, "no leads"
    lid = items[0]["id"]
    r = admin.get(f"{API}/leads/{lid}/scheda.pdf")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.content[:4] == b"%PDF"
    # all leads must render without 500
    for it in items:
        rr = admin.get(f"{API}/leads/{it['id']}/scheda.pdf")
        assert rr.status_code == 200, f"{it['id']} -> {rr.status_code}"
    assert requests.get(f"{API}/leads/{lid}/scheda.pdf").status_code == 401
    assert admin.get(f"{API}/leads/nonexistent-xyz/scheda.pdf").status_code == 404


# ---- Recensioni save validation ----
def test_recensioni_save_and_restore(admin):
    cur = admin.get(f"{API}/settings").json()["recensioni"]
    orig = copy.deepcopy(cur)
    try:
        too_many = {"attive": True, "lista": [{"nome": "x", "ruolo": "", "stelle": 5, "testo": "t"}] * 31}
        assert admin.put(f"{API}/settings", json={"recensioni": too_many}).status_code == 400
        lst = copy.deepcopy(orig["lista"])
        lst[0]["nome"] = "TEST_Nome"
        lst[0], lst[1] = lst[1], lst[0]
        r = admin.put(f"{API}/settings", json={"recensioni": {"attive": True, "lista": lst}})
        assert r.status_code == 200
        pub = requests.get(f"{API}/settings/public").json()["recensioni"]
        assert pub[1]["nome"] == "TEST_Nome" and pub[0]["nome"] == orig["lista"][1]["nome"]
        # stelle clamp
        lst2 = copy.deepcopy(orig["lista"]); lst2[0]["stelle"] = 99
        admin.put(f"{API}/settings", json={"recensioni": {"attive": True, "lista": lst2}})
        assert requests.get(f"{API}/settings/public").json()["recensioni"][0]["stelle"] == 5
    finally:
        admin.put(f"{API}/settings", json={"recensioni": orig})
    assert requests.get(f"{API}/settings/public").json()["recensioni"] == [r for r in orig["lista"] if r.get("testo")]


def test_consulente_cannot_put_recensioni():
    r = requests.put(f"{API}/settings", headers=HDR, json={"recensioni": {"lista": []}})
    assert r.status_code in (401, 403)


def test_favicon():
    r = requests.get(f"{BASE_URL}/favicon.ico")
    assert r.status_code == 200 and len(r.content) > 0
