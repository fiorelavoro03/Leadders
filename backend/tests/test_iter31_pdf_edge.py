# Iter 31: scheda_pdf refactor edge cases — HTML chars in name, pensionato, invalidità, finanziamenti, missing fields
import os
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))
from backend_test import ADMIN_NAME, ADMIN_PASSWORD, API, full_login  # noqa: E402

UA = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0 (pytest iter31-edge) Chrome/120"}


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    s.headers.update({"Authorization": f"Bearer {d['token']}", "Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def created_ids(admin):
    ids = []
    yield ids
    for i in ids:
        try:
            admin.delete(f"{API}/leads/{i}")
        except Exception:
            pass


def _make_partial(nome):
    r = requests.post(f"{API}/chat/start", json={"source": "leadders"}, headers=UA)
    if r.status_code == 429:
        pytest.skip("IP cap")
    sid = r.json()["session_id"]
    r = requests.post(f"{API}/chat/contatto", json={"session_id": sid, "telefono": "3331112233", "nome": nome}, headers=UA)
    assert r.status_code == 200, r.text
    return r.json()["lead_id"]


def _patch_lead(admin, lid, patch):
    # Use the generic lead patch endpoint; adapt if the app uses a dedicated endpoint
    r = admin.patch(f"{API}/leads/{lid}", json=patch)
    return r


def test_pdf_with_html_chars_in_name(admin, created_ids):
    nome = "TEST_<script>alert(1)</script> & <b>Bold</b>"
    lid = _make_partial(nome)
    created_ids.append(lid)
    r = admin.get(f"{API}/leads/{lid}/scheda.pdf")
    assert r.status_code == 200
    assert r.content[:4] == b"%PDF"
    assert len(r.content) > 1000


def test_pdf_missing_structured(admin, created_ids):
    nome = "TEST_Missing Fields Iter31"
    lid = _make_partial(nome)
    created_ids.append(lid)
    r = admin.get(f"{API}/leads/{lid}/scheda.pdf")
    assert r.status_code == 200
    assert r.content[:4] == b"%PDF"


def test_pdf_pensionato_if_exists(admin):
    leads = admin.get(f"{API}/leads").json()
    pens = [x for x in leads if ((x.get("structured") or {}).get("categoria_lavorativa") or "").lower().startswith("pens")]
    if not pens:
        pytest.skip("no pensionato lead in db")
    r = admin.get(f"{API}/leads/{pens[0]['id']}/scheda.pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


def test_pdf_dipendente_if_exists(admin):
    leads = admin.get(f"{API}/leads").json()
    dip = [x for x in leads if ((x.get("structured") or {}).get("categoria_lavorativa") or "").lower().startswith("dip")]
    if not dip:
        pytest.skip("no dipendente lead in db")
    r = admin.get(f"{API}/leads/{dip[0]['id']}/scheda.pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


def test_recensioni_with_internal_k_field_strips_and_persists(admin):
    """UI-internal _k field must not break save and must not be persisted/exposed."""
    orig = admin.get(f"{API}/settings").json()["recensioni"]
    try:
        payload = {"recensioni": {"attive": True, "lista": [
            {"_k": "ui-only-key-1", "nome": "TEST_Rec1 Iter31", "ruolo": "Dipendente", "testo": "Ottimo", "stelle": 5},
            {"_k": "ui-only-key-2", "nome": "TEST_Rec2 Iter31", "ruolo": "Pensionato", "testo": "Molto bene", "stelle": 4},
        ]}}
        r = admin.put(f"{API}/settings", json=payload)
        assert r.status_code == 200, r.text  # no 422 from _k
        # Public endpoint must not expose _k
        pub = requests.get(f"{API}/settings/public").json()["recensioni"]
        test_items = [x for x in pub if str(x.get("nome", "")).startswith("TEST_Rec")]
        assert len(test_items) == 2
        for rec in test_items:
            assert "_k" not in rec, f"_k leaked to public settings: {rec}"
        # Admin GET also should not expose _k
        adm = admin.get(f"{API}/settings").json()["recensioni"]["lista"]
        adm_test = [x for x in adm if str(x.get("nome", "")).startswith("TEST_Rec")]
        for rec in adm_test:
            assert "_k" not in rec, f"_k leaked to admin settings: {rec}"
        # Order preserved
        assert test_items[0]["nome"] == "TEST_Rec1 Iter31"
        assert test_items[1]["nome"] == "TEST_Rec2 Iter31"
    finally:
        admin.put(f"{API}/settings", json={"recensioni": orig})
