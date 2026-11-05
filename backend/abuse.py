"""Protezione anti-abuso della chat pubblica: honeypot, tetti per IP/sessione e tetto globale giornaliero."""
import os
import time
from datetime import datetime, timezone
from fastapi import HTTPException, Request

MIN_INTERVAL_SEC = 1.5
TRUSTED_PROXY_HOPS = int(os.environ.get("TRUSTED_PROXY_HOPS", "2"))  # es. Cloudflare + load balancer
_last_msg: dict = {}


def client_ip(request: Request) -> str:
    cf = request.headers.get("cf-connecting-ip", "").strip()
    if cf:
        return cf  # impostato da Cloudflare, non sovrascrivibile dal client
    xff = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
    if xff:
        # gli ultimi N hop sono i nostri proxy fidati: il client reale è quello subito prima
        return xff[max(0, len(xff) - 1 - TRUSTED_PROXY_HOPS)]
    return request.client.host if request.client else "anon"


def _today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


async def _bump(db, key: str, limit: int, detail: str):
    doc = await db.usage_daily.find_one_and_update(
        {"key": key, "day": _today()}, {"$inc": {"count": 1}}, upsert=True, return_document=True)
    if doc and doc.get("count", 0) > limit:
        raise HTTPException(status_code=429, detail=detail)


def require_browser(request: Request):
    if request.headers.get("x-requested-with", "").lower() != "xmlhttprequest":
        raise HTTPException(status_code=403, detail="Richiesta non consentita")
    if len(request.headers.get("user-agent", "")) < 10:
        raise HTTPException(status_code=403, detail="Richiesta non consentita")


async def check_start(db, request: Request, honeypot: str, limiti: dict):
    require_browser(request)
    if (honeypot or "").strip():
        raise HTTPException(status_code=400, detail="Richiesta non valida")
    await _bump(db, f"start:{client_ip(request)}", int(limiti.get("max_sessioni_ip_giorno", 40)),
                "Hai raggiunto il numero massimo di verifiche per oggi. Riprova domani.")
    await _bump(db, "global:start", int(limiti.get("max_sessioni_giorno", 500)),
                "Servizio momentaneamente non disponibile. Riprova più tardi.")


async def check_message(db, request: Request, session: dict, limiti: dict):
    require_browser(request)
    sid = session["id"]
    now = time.time()
    if now - _last_msg.get(sid, 0) < MIN_INTERVAL_SEC:
        raise HTTPException(status_code=429, detail="Un attimo, sto ancora rispondendo.")
    _last_msg[sid] = now
    user_msgs = sum(1 for m in session.get("history", []) if m.get("role") == "user")
    if user_msgs >= int(limiti.get("max_messaggi_sessione", 45)):
        raise HTTPException(status_code=429, detail="L'intervista ha superato la lunghezza massima. Ricomincia da capo.")
    await _bump(db, "global:msg", int(limiti.get("max_messaggi_giorno", 3000)),
                "Servizio momentaneamente non disponibile. Riprova più tardi.")
    if len(_last_msg) > 5000:
        for k in [k for k, t in _last_msg.items() if now - t > 3600]:
            _last_msg.pop(k, None)


async def stats(db):
    day = _today()
    docs = await db.usage_daily.find({"day": day}, {"_id": 0}).to_list(5000)
    return {
        "giorno": day,
        "sessioni": next((d["count"] for d in docs if d["key"] == "global:start"), 0),
        "messaggi": next((d["count"] for d in docs if d["key"] == "global:msg"), 0),
        "ip_attivi": sum(1 for d in docs if d["key"].startswith("start:")),
    }
