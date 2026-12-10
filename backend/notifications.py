"""Invio notifiche: email (provider da configurare — invio Emergent disattivato) e SMS (Twilio REST)."""
import os
import re
import ipaddress
import logging
import httpx
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# Proxy email Emergent: NON più usato (invio disattivato, vedi send_email).
EMAIL_BASE_URL = "https://integrations.emergentagent.com"
TWILIO_BASE_URL = "https://api.twilio.com/2010-04-01"


def _email_key():
    return os.environ.get("EMERGENT_EMAIL_KEY")


def _from_name():
    return os.environ.get("EMAIL_FROM_NAME", "Leadders")


# ---- Guardrail gate (G2/G3) ----
_SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "goo.gl", "rebrand.ly")
_CRED_ASK = ("reply with your password", "reply with the code", "send your password", "cvv",
             "send us your password", "enter your password below", "confirm your card number",
             "your full card number", "seed phrase", "recovery phrase", "verify your card",
             "social security number", "confirm your bank details")
_HOSTISH = re.compile(r"\b(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})", re.I)


def _host_ok(host):
    if not host or "xn--" in host:
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    return not any(host == s or host.endswith("." + s) for s in _SHORTENERS)


def _same_site(shown, real):
    return shown == real or real.endswith("." + shown) or shown.endswith("." + real)


class _EmailScan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.urls, self.anchors = set(), [], []
        self._href, self._text = None, []

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag.lower())
        self.urls += [v for k, v in attrs if k.lower() in ("href", "src") and v]
        if tag.lower() == "a":
            self._href = dict((k.lower(), v) for k, v in attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href is not None:
            self.anchors.append((self._href, "".join(self._text)))
            self._href, self._text = None, []


def _assert_safe_email(subject, html):
    scan = _EmailScan()
    scan.feed(html)
    if scan.tags & {"form", "input", "textarea", "select"}:
        raise ValueError("No forms or input fields in email (G2)")
    body = f"{subject}\n{html}".lower()
    for p in _CRED_ASK:
        if p in body:
            raise ValueError(f"Email asks the recipient for credentials: {p!r} (G2)")
    for url in scan.urls:
        low = url.strip().lower()
        if low.startswith(("mailto:", "tel:", "cid:", "#")):
            continue
        if not low.startswith("https://"):
            raise ValueError(f"Email links/assets must be absolute https: {url!r} (G3)")
        host = urlparse(low).hostname or ""
        if not _host_ok(host) or urlparse(low).username is not None:
            raise ValueError(f"Shortened, numeric-host or credential-bearing URL: {url!r} (G3)")
    for href, text in scan.anchors:
        real = urlparse(href.strip().lower()).hostname or ""
        if not real:
            continue
        for m in _HOSTISH.finditer(text):
            if not _same_site(m.group(1).lower(), real):
                raise ValueError(f"Anchor text {m.group(1)!r} ≠ real link host {real!r} (G3)")


async def send_email(*, to, subject, html, reply_to=None):
    if not _email_key():
        raise ValueError(
            "Invio email non configurato: il provider email Emergent è stato "
            "disattivato nel deploy fuori da Emergent. Serve un provider email "
            "proprio (TODO deploy: EMAIL_PROVIDER / EMAIL_API_KEY) — "
            "vedi deploy-prep-2026-12-10.md."
        )
    _assert_safe_email(subject, html)
    payload = {"to": [to], "subject": subject, "html": html, "from_name": _from_name()}
    reply = reply_to or os.environ.get("EMAIL_REPLY_TO")
    if reply:
        payload["contact_email"] = reply
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(f"{EMAIL_BASE_URL}/api/v1/email/send",
                                 headers={"X-Email-Key": _email_key()}, json=payload)
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail") or resp.json().get("message") or resp.text
        except Exception:
            detail = resp.text
        raise ValueError(f"Email rifiutata ({resp.status_code}): {str(detail)[:200]}")
    return resp.json().get("id")


def email_template(title, lines):
    body = "".join(f"<p style='margin:0 0 10px'>{escape(ln)}</p>" for ln in lines)
    return (
        "<table role='presentation' width='100%' style='background:#0b1220;padding:24px 0'><tr><td align='center'>"
        "<table role='presentation' width='560' style='background:#ffffff;border-radius:12px;font-family:Arial,sans-serif;color:#0f172a'>"
        f"<tr><td style='padding:28px 32px'><h2 style='margin:0 0 16px;color:#0b1220'>{escape(title)}</h2>{body}"
        f"<p style='font-size:12px;color:#64748b;margin-top:24px'>Inviato da {escape(_from_name())}. "
        "Non chiediamo mai password o dati di pagamento via email. Dati trattati ai sensi del GDPR UE 2016/679.</p>"
        "</td></tr></table></td></tr></table>"
    )


# ---- SMS Twilio ----
def normalize_phone(raw):
    digits = re.sub(r"[^\d+]", "", raw or "")
    if not digits:
        return None
    if digits.startswith("+"):
        return digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if digits.startswith("3") and len(digits) in (9, 10):
        return "+39" + digits
    return "+" + digits


def _twilio(cfg, sender_key):
    """Credenziali: pannello Impostazioni, altrimenti variabili d'ambiente (secret store)."""
    sid = cfg.get("twilio_sid") or os.environ.get("TWILIO_ACCOUNT_SID", "")
    token = cfg.get("twilio_token") or os.environ.get("TWILIO_AUTH_TOKEN", "")
    env_key = "TWILIO_WHATSAPP_FROM" if sender_key == "twilio_whatsapp_from" else "TWILIO_FROM_NUMBER"
    sender = cfg.get(sender_key) or os.environ.get(env_key, "")
    return sid, token, sender


async def send_sms(cfg, to, body):
    sid, token, sender = _twilio(cfg, "twilio_from")
    if not (sid and token and sender):
        raise ValueError("Twilio non configurato: inserisci SID, Auth Token e numero mittente in Impostazioni")
    phone = normalize_phone(to)
    if not phone:
        raise ValueError("Numero di telefono non valido")
    async with httpx.AsyncClient(timeout=30, auth=(sid, token)) as client:
        resp = await client.post(f"{TWILIO_BASE_URL}/Accounts/{sid}/Messages.json",
                                 data={"To": phone, "From": sender, "Body": body[:1500]})
    if resp.status_code >= 400:
        try:
            msg = resp.json().get("message", resp.text)
        except Exception:
            msg = resp.text
        raise ValueError(f"Twilio: {msg}")
    return resp.json().get("sid")



async def send_whatsapp(cfg, to, body):
    sid, token, sender = _twilio(cfg, "twilio_whatsapp_from")
    if not (sid and token and sender):
        raise ValueError("WhatsApp non configurato: inserisci SID, Auth Token e numero WhatsApp Twilio in Impostazioni")
    phone = normalize_phone(to)
    if not phone:
        raise ValueError("Numero di telefono non valido")
    sender = sender if sender.startswith("whatsapp:") else f"whatsapp:{sender}"
    async with httpx.AsyncClient(timeout=30, auth=(sid, token)) as client:
        resp = await client.post(f"{TWILIO_BASE_URL}/Accounts/{sid}/Messages.json",
                                 data={"To": f"whatsapp:{phone}", "From": sender, "Body": body[:1500]})
    if resp.status_code >= 400:
        try:
            msg = resp.json().get("message", resp.text)
        except Exception:
            msg = resp.text
        raise ValueError(f"Twilio WhatsApp: {msg}")
    return resp.json().get("sid")


def whatsapp_client_text(nome_cliente, brand, nome_consulente, fascia, esito_titolo):
    chi = f"{nome_consulente}, consulente {brand}" if nome_consulente else f"un consulente {brand}"
    return (f"Ciao {nome_cliente or ''}! Grazie per aver completato la verifica con {brand}. "
            f"Esito: {esito_titolo}. Ti richiamerà {chi} {fascia or 'a breve'}. "
            f"Se preferisci un orario, rispondi pure a questo messaggio.")
