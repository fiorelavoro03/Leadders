"""Simulazioni: utente consulente → POST/DELETE 403, GET 200 (crea e rimuove utente TEST_)."""
import secrets
import pytest
import requests
from backend_test import API, ADMIN_NAME, ADMIN_PASSWORD, full_login


@pytest.fixture(scope="module")
def consulente():
    d = full_login(requests.Session(), ADMIN_NAME, ADMIN_PASSWORD)
    adm = requests.Session()
    adm.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {d['token']}"})
    tag = secrets.token_hex(3)
    email, name, pw = f"test_sim_{tag}@example.com", f"TEST Sim{tag}", "TestPass!123"
    r = adm.post(f"{API}/users", json={"email": email, "name": name, "role": "consulente", "password": pw})
    assert r.status_code == 200, r.text
    try:
        t = full_login(requests.Session(), name, pw)["token"]
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {t}"})
        yield s
    finally:
        adm.delete(f"{API}/users/{email}")


def test_consulente_get_200(consulente):
    r = consulente.get(f"{API}/admin/simulazioni")
    assert r.status_code == 200 and "presenti" in r.json()


def test_consulente_post_403(consulente):
    assert consulente.post(f"{API}/admin/simulazioni", json={"n": 1}).status_code == 403


def test_consulente_delete_403(consulente):
    assert consulente.delete(f"{API}/admin/simulazioni").status_code == 403
