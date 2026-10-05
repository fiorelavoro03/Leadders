"""Dati aziendali: fonte pluggable (InfoCamere via Openapi.it) con fallback stima AI."""
import logging
import httpx
from urllib.parse import urlparse

import agent

logger = logging.getLogger(__name__)
OPENAPI_DEFAULT_BASE = "https://imprese.openapi.it"
ALLOWED_HOST_SUFFIXES = ("openapi.it", "openapi.com", "altravia.com")


def _safe_base(cfg):
    base = (cfg.get("openapi_base_url") or OPENAPI_DEFAULT_BASE).strip().rstrip("/")
    p = urlparse(base)
    host = (p.hostname or "").lower()
    if p.scheme != "https" or not any(host == s or host.endswith("." + s) for s in ALLOWED_HOST_SUFFIXES):
        raise ValueError("Endpoint InfoCamere non consentito: usa un indirizzo https di openapi.it")
    return base


def _fmt_eur(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "n.d."
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f} mln €"
    return f"{v:,.0f} €".replace(",", ".")


def _normalize_openapi(company):
    bilanci = company.get("bilanci") or []
    last = bilanci[0] if isinstance(bilanci, list) and bilanci else (bilanci if isinstance(bilanci, dict) else {})
    fatturato = last.get("fatturato")
    utile = last.get("utile")
    dipendenti = last.get("dipendenti") or company.get("dipendenti")
    giudizio = "non determinabile"
    if utile is not None:
        try:
            giudizio = "sano" if float(utile) >= 0 else "in perdita"
        except (TypeError, ValueError):
            pass
    stato = (company.get("stato_attivita") or company.get("stato") or "").lower()
    cessata = stato and stato not in ("attiva", "active")
    rischio = "alto" if (cessata or giudizio == "in perdita") else ("basso" if giudizio == "sano" else "medio")
    return {
        "ragione_sociale": company.get("denominazione"),
        "piva": company.get("piva") or company.get("cf"),
        "stato_attivita": company.get("stato_attivita") or company.get("stato") or "n.d.",
        "fatturato_stimato": _fmt_eur(fatturato),
        "dipendenti_stimati": str(dipendenti) if dipendenti is not None else "n.d.",
        "giudizio_bilancio": giudizio,
        "provvedimenti_noti": "procedure/cessazione" if cessata else "nessuno noto",
        "rischio": rischio,
        "anno_bilancio": last.get("anno"),
        "note": f"Dati ufficiali Registro Imprese ({company.get('provincia') or ''} {company.get('ateco') or ''}).".strip(),
        "fonte": "InfoCamere / Registro Imprese (Openapi.it)",
    }


async def _openapi_lookup(nome, cfg):
    token = cfg.get("openapi_token")
    if not token:
        return None
    base = _safe_base(cfg)
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=20, headers=headers) as client:
        r = await client.get(f"{base}/advance", params={"denominazione": nome})
        r.raise_for_status()
        data = r.json().get("data") or []
        if not data:
            return None
        first = data[0]
        key = first.get("piva") or first.get("cf") or first.get("id")
        if key:
            det = await client.get(f"{base}/advance/{key}")
            if det.status_code == 200:
                first = det.json().get("data") or first
    return _normalize_openapi(first)


async def analyze(nome, cfg):
    if not nome:
        return None
    base = None
    try:
        base = await _openapi_lookup(nome, cfg or {})
    except Exception as e:
        logger.warning(f"InfoCamere lookup failed, fallback AI: {e}")
    if not base:
        base = await agent.analyze_company(nome)
    if (cfg or {}).get("tavily_api_key"):
        try:
            import company_news
            base = company_news.merge_into(base, await company_news.research(nome, cfg["tavily_api_key"]))
        except Exception as e:
            logger.warning(f"web news research failed: {e}")
    return base


async def test_connection(cfg):
    base = _safe_base(cfg)
    async with httpx.AsyncClient(timeout=15, headers={"Authorization": f"Bearer {cfg.get('openapi_token', '')}"}) as client:
        r = await client.get(f"{base}/advance", params={"denominazione": "altravia", "dry_run": 1})
    return {"ok": r.status_code == 200, "status": r.status_code, "detail": r.text[:200]}
