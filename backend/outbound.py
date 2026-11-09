"""Flussi in uscita: webhook firmato, SMS consulente, Conversion API (Meta/GA4/TikTok) e recupero chat abbandonate."""
import asyncio
import hashlib
import hmac
import json
import logging
import time
import uuid
from datetime import datetime, timezone, timedelta

import httpx

import notifications
import company_data  # noqa: F401  (compat)
import ipaddress
import socket
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def safe_public_url(url: str) -> str:
    """Guard anti-SSRF per webhook: solo https, host pubblico. Ritorna l'URL (usa pinned_url per inviare)."""
    return pinned_url(url)[0]


def pinned_url(url: str):
    """Risolve una volta sola e restituisce (url, ip_validato, host) per connettersi all'IP verificato (anti DNS-rebinding)."""
    url = (url or "").strip()
    p = urlparse(url)
    host = (p.hostname or "").lower()
    if p.scheme != "https" or not host:
        raise ValueError("Webhook: usa un URL https valido")
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise ValueError("Webhook: host non risolvibile")
    ips = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise ValueError("Webhook: indirizzo non consentito (rete privata)")
        ips.append(ip)
    return url, str(ips[0]), host


class _PinnedTransport(httpx.AsyncHTTPTransport):
    """Connette all'IP validato mantenendo host header/SNI del dominio originale."""

    def __init__(self, ip: str, host: str):
        super().__init__(retries=0)
        self._ip, self._host = ip, host

    async def handle_async_request(self, request):
        if request.url.host == self._host:
            request.url = request.url.copy_with(host=self._ip)
            request.headers["Host"] = self._host
            request.extensions["sni_hostname"] = self._host
        return await super().handle_async_request(request)


def _h(v):
    v = (v or "").strip().lower()
    return hashlib.sha256(v.encode()).hexdigest() if v else None


def lead_payload(lead, event):
    c = lead.get("contatto") or {}
    return {
        "event": event, "event_id": lead.get("event_id") or lead.get("id"), "ts": datetime.now(timezone.utc).isoformat(),
        "lead": {
            "id": lead.get("id"), "source": lead.get("source"), "parziale": bool(lead.get("parziale")),
            "nome": c.get("nome"), "telefono": c.get("telefono"), "email": c.get("email"),
            "esito": lead.get("esito_algoritmo"), "esito_titolo": lead.get("esito_titolo"), "tier": lead.get("tier"),
            "pipeline_stage": lead.get("pipeline_stage"), "score_categoriale": lead.get("score_categoriale"),
            "importo_desiderato": lead.get("importo_desiderato"), "categoria": (lead.get("derived") or {}).get("categoria"),
            "criticita_azienda": lead.get("criticita_azienda") or [],
        },
    }


async def send_webhook(cfg, lead, event="lead.completed"):
    url = (cfg.get("url") or "").strip()
    if not cfg.get("attivo") or not url:
        return None
    url, ip, host = pinned_url(url)
    body = json.dumps(lead_payload(lead, event), ensure_ascii=False).encode()
    ts = str(int(time.time()))
    sig = hmac.new((cfg.get("secret") or "").encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
    headers = {"Content-Type": "application/json", "X-Leadders-Event": event, "X-Leadders-Timestamp": ts, "X-Leadders-Signature": f"sha256={sig}"}
    async with httpx.AsyncClient(timeout=8, follow_redirects=False, transport=_PinnedTransport(ip, host)) as client:
        r = await client.post(url, content=body, headers=headers)
    return r.status_code


async def sms_consulente(cfg, lead, event):
    if not cfg.get("sms_consulente") or not cfg.get("telefono_consulente"):
        return None
    c = lead.get("contatto") or {}
    tag = "LEAD PARZIALE" if lead.get("parziale") else f"NUOVO LEAD {str(lead.get('tier') or '').upper()}".strip()
    body = f"{tag}: {c.get('nome') or 'Cliente'} · tel {c.get('telefono') or 'n.d.'} · {lead.get('esito_titolo') or 'chat interrotta'} · {lead.get('importo_desiderato') or '?'} €. Chiama subito."
    return await notifications.send_sms(cfg, cfg["telefono_consulente"], body)


async def capi(cfg, lead, event, client_ip=None, user_agent=None, page_url=None):
    """Conversion API server-side: Meta, GA4, TikTok. Dati personali solo in hash SHA-256."""
    page_url = page_url if (page_url or "").startswith("https://") and len(page_url) <= 300 else None
    user_agent = (user_agent or "")[:300] or None
    c = lead.get("contatto") or {}
    eid = lead.get("event_id") or lead.get("id")
    value = float(lead.get("importo_desiderato") or 0)
    tasks = []
    if cfg.get("meta_pixel_id") and cfg.get("meta_capi_token"):
        ud = {k: [v] for k, v in {"ph": _h(notifications.normalize_phone(c.get("telefono")) or ""), "em": _h(c.get("email"))}.items() if v}
        if client_ip: ud["client_ip_address"] = client_ip
        if user_agent: ud["client_user_agent"] = user_agent
        data = {"data": [{"event_name": event, "event_time": int(time.time()), "event_id": eid, "action_source": "website",
                          "event_source_url": page_url, "user_data": ud,
                          "custom_data": {"currency": "EUR", "value": value, "status": lead.get("esito_algoritmo")}}]}
        tasks.append(("meta", f"https://graph.facebook.com/v19.0/{cfg['meta_pixel_id']}/events?access_token={cfg['meta_capi_token']}", data, {}))
    if cfg.get("ga4_measurement_id") and cfg.get("ga4_api_secret"):
        data = {"client_id": lead.get("ga_client_id") or str(uuid.uuid4()),
                "events": [{"name": "generate_lead" if event == "Lead" else event.lower(), "params": {"currency": "EUR", "value": value, "transaction_id": eid, "esito": lead.get("esito_algoritmo")}}]}
        tasks.append(("ga4", f"https://www.google-analytics.com/mp/collect?measurement_id={cfg['ga4_measurement_id']}&api_secret={cfg['ga4_api_secret']}", data, {}))
    if cfg.get("tiktok_pixel_id") and cfg.get("tiktok_access_token"):
        user = {k: v for k, v in {"phone": _h(notifications.normalize_phone(c.get("telefono")) or ""), "email": _h(c.get("email")), "ip": client_ip, "user_agent": user_agent}.items() if v}
        data = {"event_source": "web", "event_source_id": cfg["tiktok_pixel_id"],
                "data": [{"event": "SubmitForm" if event == "Lead" else event, "event_time": int(time.time()), "event_id": eid,
                          "user": user, "page": {"url": page_url}, "properties": {"currency": "EUR", "value": value}}]}
        tasks.append(("tiktok", "https://business-api.tiktok.com/open_api/v1.3/event/track/", data, {"Access-Token": cfg["tiktok_access_token"]}))
    results = {}
    async with httpx.AsyncClient(timeout=8) as client:
        for name, url, data, headers in tasks:
            try:
                r = await client.post(url, json=data, headers=headers)
                results[name] = r.status_code
            except Exception as e:
                results[name] = f"err {e}"
    return results


async def dispatch(db, settings, lead, event="lead.completed", capi_event="Lead", meta=None):
    """Smistamento immediato in parallelo: webhook, SMS consulente, CAPI. Non blocca mai la risposta all'utente."""
    meta = meta or {}
    out = {}
    jobs = {
        "webhook": send_webhook(settings["webhook"], lead, event),
        "sms": sms_consulente(settings["notifiche"], lead, event),
        "capi": capi(settings["tracking"], lead, capi_event, meta.get("ip"), meta.get("ua"), meta.get("url")),
    }
    res = await asyncio.gather(*jobs.values(), return_exceptions=True)
    for k, r in zip(jobs, res):
        out[k] = f"err {r}" if isinstance(r, Exception) else r
        if isinstance(r, Exception):
            logger.error(f"dispatch {k} failed: {r}")
    await db.leads.update_one({"id": lead["id"]}, {"$push": {"history": {"ts": datetime.now(timezone.utc).isoformat(), "action": f"Smistamento {event}: {json.dumps(out, default=str)[:300]}"}}})
    return out


async def recupero_abbandonati(db, settings):
    """Sessioni interrotte con telefono catturato: invia WhatsApp/SMS di recupero dopo N minuti (una sola volta)."""
    cfg = settings["recupero"]
    if not cfg.get("attivo"):
        return {"skipped": "disattivato"}
    limite = (datetime.now(timezone.utc) - timedelta(minutes=int(cfg.get("minuti_attesa") or 15))).isoformat()
    cur = db.chat_sessions.find({"completed": False, "contatto_parziale.telefono": {"$exists": True}, "contatto_parziale.consenso": True,
                                 "recupero_inviato": {"$exists": False},
                                 "updated_at": {"$lt": limite}, "source": {"$ne": "simulazione"}}).limit(int(cfg.get("max_per_run") or 25))
    sent, errors = 0, 0
    async for s in cur:
        tel = s["contatto_parziale"]["telefono"]
        if await db.chat_sessions.count_documents({"recupero_inviato.ts": {"$exists": True}, "contatto_parziale.telefono": tel}) >= 2:
            await db.chat_sessions.update_one({"id": s["id"]}, {"$set": {"recupero_inviato": {"ts": datetime.now(timezone.utc).isoformat(), "skip": "limite per numero"}}})
            continue
        nome = s["contatto_parziale"].get("nome") or ""
        body = (cfg.get("messaggio") or "").replace("{nome}", nome).replace("{link}", cfg.get("link") or "")
        try:
            fn = notifications.send_whatsapp if cfg.get("canale") == "whatsapp" else notifications.send_sms
            sid = await fn(settings["notifiche"], tel, body)
            sent += 1
            await db.chat_sessions.update_one({"id": s["id"]}, {"$set": {"recupero_inviato": {"ts": datetime.now(timezone.utc).isoformat(), "sid": sid, "canale": cfg.get("canale")}}})
            if s.get("lead_id"):
                await db.leads.update_one({"id": s["lead_id"]}, {"$push": {"history": {"ts": datetime.now(timezone.utc).isoformat(), "action": f"Messaggio di recupero inviato via {cfg.get('canale')}"}}})
        except Exception as e:
            errors += 1
            logger.error(f"recupero failed {s['id']}: {e}")
            await db.chat_sessions.update_one({"id": s["id"]}, {"$set": {"recupero_inviato": {"ts": datetime.now(timezone.utc).isoformat(), "errore": str(e)[:200]}}})
    return {"inviati": sent, "errori": errors}
