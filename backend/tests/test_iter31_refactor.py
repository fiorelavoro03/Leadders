# Iter 31: code-quality regression (scheda_pdf refactor, removed imports, chat/settings/pipeline/cron)
import base64
import os
import re
import sys
import zlib
import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))
from backend_test import API, ADMIN_NAME, ADMIN_PASSWORD, full_login  # noqa: E402

UA = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0 (pytest iter31) Chrome/120"}


def _pdf_text(raw: bytes) -> str:
    out = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.S):
        data = m.group(1).strip()
        for attempt in (lambda d: zlib.decompress(base64.a85decode(d, adobe=d.startswith(b"<~"))),
                        lambda d: zlib.decompress(base64.a85decode(d[:-2] if d.endswith(b"~>") else d)),
                        zlib.decompress):
            try:
                out.append(attempt(data).decode("latin-1"))
                break
            except Exception:
                continue
    return "\n".join(out)


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    d = full_login(s, ADMIN_NAME, ADMIN_PASSWORD)
    s.headers.update({"Authorization": f"Bearer {d['token']}", "Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def leads(admin):
    r = admin.get(f"{API}/leads")
    assert r.status_code == 200
    return r.json()


@pytest.fixture(scope="module")
def created_ids(admin):
    ids = []
    yield ids
    for i in ids:
        admin.delete(f"{API}/leads/{i}")


# Backend import health
def test_root_alive():
    r = requests.get(f"{API}/")
    assert r.status_code == 200 and "Leadders" in r.json()["message"]


# Scheda PDF — complete lead
def test_pdf_complete_lead(admin, leads):
    full = [l for l in leads if not l.get("parziale") and (l.get("structured") or {})]
    if not full:
        pytest.skip("nessun lead completo")
    lead = full[0]
    r = admin.get(f"{API}/leads/{lead['id']}/scheda.pdf")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.content[:4] == b"%PDF" and len(r.content) > 2000
    txt = _pdf_text(r.content)
    for s in ["Anagrafica e contatti", "Finanziamenti in corso", "Esito qualificazione", "Consenso GDPR", "LEADDERS"]:
        assert s in txt, s
    nome = (lead.get("contatto") or {}).get("nome") or "Senza nome"
    ascii_part = re.sub(r"[^A-Za-z ]", "", nome).split()
    assert ascii_part and ascii_part[0] in txt


# Scheda PDF — partial lead created via chat/contatto
def test_chat_start_contatto_partial_pdf(admin, created_ids):
    r = requests.post(f"{API}/chat/start", json={"source": "leadders"}, headers=UA)
    if r.status_code == 429:
        pytest.skip("IP cap — svuotare db.usage_daily")
    assert r.status_code == 200, r.text
    sid = r.json()["session_id"]
    assert isinstance(r.json().get("message"), str)
    r = requests.post(f"{API}/chat/contatto", json={"session_id": sid, "telefono": "3331234567", "nome": "TEST_Parziale Iter31"}, headers=UA)
    assert r.status_code == 200, r.text
    lid = r.json()["lead_id"]
    created_ids.append(lid)
    g = admin.get(f"{API}/leads/{lid}").json()
    assert g["parziale"] is True and g["contatto"]["nome"] == "TEST_Parziale Iter31"
    p = admin.get(f"{API}/leads/{lid}/scheda.pdf")
    assert p.status_code == 200 and p.content[:4] == b"%PDF"
    txt = _pdf_text(p.content)
    assert "TEST_Parziale Iter31" in txt
    assert "Consenso GDPR: non registrato" in txt
    assert "Nessuno dichiarato" in txt


def test_pdf_requires_auth(leads):
    r = requests.get(f"{API}/leads/{leads[0]['id']}/scheda.pdf")
    assert r.status_code == 401


def test_pdf_404(admin):
    assert admin.get(f"{API}/leads/nonexistent-xyz/scheda.pdf").status_code == 404


# Chat message (LLM)
def test_chat_message():
    r = requests.post(f"{API}/chat/start", json={"source": "leadders"}, headers=UA)
    if r.status_code == 429:
        pytest.skip("IP cap")
    sid = r.json()["session_id"]
    m = requests.post(f"{API}/chat/message", json={"session_id": sid, "text": "Sono dipendente pubblico"}, headers=UA, timeout=90)
    assert m.status_code == 200, m.text
    d = m.json()
    assert isinstance(d["message"], str) and len(d["message"]) > 0 and d["completed"] is False


# Settings
def test_settings_public_and_admin(admin):
    p = requests.get(f"{API}/settings/public")
    assert p.status_code == 200 and "recensioni" in p.json()
    a = admin.get(f"{API}/settings")
    assert a.status_code == 200 and "chatbot" in a.json()
    assert requests.get(f"{API}/settings").status_code == 401


# Pipeline stage
def test_pipeline_stage(admin, created_ids):
    if not created_ids:
        pytest.skip("no lead")
    lid = created_ids[0]
    r = admin.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": "Contattato"})
    assert r.status_code == 200 and r.json()["pipeline_stage"] == "Contattato"
    assert admin.get(f"{API}/leads/{lid}").json()["pipeline_stage"] == "Contattato"
    assert admin.patch(f"{API}/leads/{lid}/stage", json={"pipeline_stage": "BOGUS"}).status_code == 400


# Cron recupero
def test_cron_recupero_401():
    assert requests.post(f"{API}/cron/recupero").status_code == 401
    assert requests.post(f"{API}/cron/recupero", headers={"Authorization": "Bearer wrong"}).status_code == 401
