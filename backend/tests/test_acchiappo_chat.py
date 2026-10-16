# Acchiappo site (/prestito) + interactive chatbot start (quick replies) + settings
import os, sys, time
import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))
from backend_test import full_login, ADMIN_NAME, ADMIN_PASSWORD  # noqa

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
HDR = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "pytest-browser-like/1.0"}



@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    s.headers.update({"Authorization": f"Bearer {d['token']}"})
    return s


# chat/start acchiappo brand + options
def test_chat_start_acchiappo():
    r = requests.post(f"{API}/chat/start", headers=HDR, json={"source": "acchiappo"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert "Leadders" not in d["message"]
    assert "QuintoSubito" in d["message"]
    assert isinstance(d["options"], list) and len(d["options"]) == 5
    assert "[OPZIONI]" not in d["message"]


# chat/start default (no body)
def test_chat_start_default():
    r = requests.post(f"{API}/chat/start", headers=HDR)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "Leadders" in d["message"]
    assert len(d["options"]) >= 2


def test_chat_start_invalid_source():
    r = requests.post(f"{API}/chat/start", headers=HDR, json={"source": "BAD SOURCE!"})
    assert r.status_code == 422


# public settings expose acchiappo
def test_settings_public_acchiappo():
    r = requests.get(f"{API}/settings/public")
    assert r.status_code == 200
    d = r.json()
    assert d["acchiappo"]["nome_brand"] == "QuintoSubito"
    assert "integrazioni" not in d


# PUT settings brand → reflected → restore
def test_settings_brand_roundtrip(admin):
    try:
        r = admin.put(f"{API}/settings", json={"acchiappo": {"nome_brand": "TestBrand"}})
        assert r.status_code == 200, r.text
        pub = requests.get(f"{API}/settings/public").json()
        assert pub["acchiappo"]["nome_brand"] == "TestBrand"
        # other acchiappo fields preserved
        assert pub["acchiappo"].get("cta")
        st = requests.post(f"{API}/chat/start", headers=HDR, json={"source": "acchiappo"}).json()
        assert "TestBrand" in st["message"]
        assert "Leadders" not in st["message"]
    finally:
        r = admin.put(f"{API}/settings", json={"acchiappo": {"nome_brand": "QuintoSubito"}})
        assert r.status_code == 200
        assert requests.get(f"{API}/settings/public").json()["acchiappo"]["nome_brand"] == "QuintoSubito"


def test_settings_put_unauth():
    r = requests.put(f"{API}/settings", json={"acchiappo": {"nome_brand": "X"}})
    assert r.status_code in (401, 403)


# one chat message on acchiappo session: no Leadders mention
def test_chat_message_acchiappo_no_leadders():
    st = requests.post(f"{API}/chat/start", headers=HDR, json={"source": "acchiappo"}).json()
    r = requests.post(f"{API}/chat/message", headers=HDR, json={"session_id": st["session_id"], "text": st["options"][0]}, timeout=90)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "Leadders" not in d["message"]
    assert "options" in d
    print("REPLY:", d["message"], d["options"])
