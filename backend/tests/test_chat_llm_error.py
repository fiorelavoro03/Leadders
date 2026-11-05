# Chat: errore provider LLM -> 503 con detail italiano, history non aggiornata; poi recupero con risposta valida
import asyncio
import os
import sys

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import abuse  # noqa: E402

HEADERS = {"X-Requested-With": "XMLHttpRequest",
           "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) TEST_pytest-llm-error-client"}
DETAIL = ("L'assistente è momentaneamente non disponibile. Riprova tra qualche istante: "
          "la tua risposta non è andata persa.")


def test_llm_error_returns_503_and_recovers(monkeypatch):
    async def boom(*a, **k):
        raise Exception("Daily spend limit reached")

    async def ok(*a, **k):
        return "Perfetto. Sei a tempo indeterminato?\n[OPZIONI] Sì | No"

    async def detect_none(*a, **k):
        return None

    monkeypatch.setattr(server.agent, "detect_company", detect_none)

    async def run():
        sid = None
        transport = httpx.ASGITransport(app=server.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test", headers=HEADERS) as c:
            try:
                r = await c.post("/api/chat/start", json={})
                assert r.status_code == 200, r.text
                sid = r.json()["session_id"]
                before = await server.db.chat_sessions.find_one({"id": sid})
                n_before = len(before["history"])

                monkeypatch.setattr(server.agent, "next_message", boom)
                r = await c.post("/api/chat/message", json={"session_id": sid, "text": "TEST_risposta_fallita"})
                assert r.status_code == 503, r.text
                assert r.json()["detail"] == DETAIL

                doc = await server.db.chat_sessions.find_one({"id": sid})
                assert len(doc["history"]) == n_before
                assert not any(m.get("content") == "TEST_risposta_fallita" for m in doc["history"])

                abuse._last_msg.pop(sid, None)  # evita il 429 di MIN_INTERVAL_SEC
                monkeypatch.setattr(server.agent, "next_message", ok)
                r = await c.post("/api/chat/message", json={"session_id": sid, "text": "TEST_risposta_ok"})
                assert r.status_code == 200, r.text
                body = r.json()
                assert body["options"] == ["Sì", "No"]
                assert body["completed"] is False
                assert "tempo indeterminato" in body["message"]
                doc = await server.db.chat_sessions.find_one({"id": sid})
                assert len(doc["history"]) == n_before + 2
                assert doc["history"][-2]["content"] == "TEST_risposta_ok"
                assert sum(1 for m in doc["history"] if m["role"] == "user") == 1
            finally:
                if sid:
                    await server.db.chat_sessions.delete_one({"id": sid})

    asyncio.run(run())
