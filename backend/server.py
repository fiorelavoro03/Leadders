from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv, dotenv_values
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import time
import asyncio
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
import uuid
from datetime import datetime, timezone, timedelta
import jwt as pyjwt

import scoring
import scoring_rules
import agent
import auth
import google_auth
import site_settings
import totp
import re
from bson import ObjectId
import reminders
import abuse
import activities
import criticita
import simulatore
import company_data
import notifications
import outbound
import hmac

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI(title="Leadders API")
api_router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


async def get_current_user(request: Request, credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    token = credentials.credentials if credentials and credentials.credentials else request.cookies.get("session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Non autenticato")
    try:
        payload = auth.decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Token non valido")
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Sessione scaduta")
    except pyjwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token non valido")
    user = await db.users.find_one({"email": payload.get("email")})
    if not user:
        raise HTTPException(status_code=401, detail="Utente non trovato")
    return public_user(user)


def public_user(user):
    return {"email": user["email"], "name": user.get("name"), "role": user.get("role"),
            "picture": user.get("picture"), "google_only": not user.get("password_hash"),
            "totp_enabled": bool(user.get("totp_enabled"))}


async def require_admin(current=Depends(get_current_user)):
    if current.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Riservato all'amministratore")
    return current


# ---- Rate limiter in-memory (per IP) per endpoint pubblici ----
_rate_buckets: Dict[str, list] = {}


def rate_limit(request: Request, key: str, limit: int, window: int):
    ip = abuse.client_ip(request)
    now = time.time()
    bucket_key = f"{key}:{ip}"
    hits = [t for t in _rate_buckets.get(bucket_key, []) if now - t < window]
    if len(hits) >= limit:
        raise HTTPException(status_code=429, detail="Troppe richieste, riprova tra poco.")
    hits.append(now)
    _rate_buckets[bucket_key] = hits


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def serialize(doc):
    doc = dict(doc)
    doc.pop("_id", None)
    return doc


def parse_options(text):
    options = []
    kept = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.upper().startswith("[OPZIONI]"):
            payload = s[len("[OPZIONI]"):].strip()
            options = [o.strip() for o in payload.split("|") if o.strip()][:6]
        else:
            kept.append(ln)
    text = "\n".join(kept).strip()
    if not options and text.rstrip().endswith("?") and re.search(r"\b(hai|sei|è|ha|risulti|percepisci|lavori con|ti risulta)\b", text.split("\n")[-1], re.I) \
            and not re.search(r"quant|quale|che |dove|come|anno|nome|telefono|email|età|mail", text.split("\n")[-1], re.I):
        options = ["Sì", "No", "Non so"]
    return text, options


class ChatPrefill(BaseModel):
    importo: Optional[int] = Field(None, ge=1000, le=100000)
    durata_mesi: Optional[int] = Field(None, ge=12, le=120)
    profilo: str = Field("", max_length=40)


class ChatStart(BaseModel):
    source: str = Field("leadders", max_length=40, pattern=r"^[a-z0-9_-]+$")
    website: str = Field("", max_length=200)  # honeypot: i browser lo lasciano vuoto
    prefill: Optional[ChatPrefill] = None


# ---------- GDPR ----------
CONSENT_VERSION = "1.0"
INFORMATIVA_GDPR = (
    "Ai sensi del Regolamento UE 2016/679 (GDPR), acconsento al trattamento dei miei dati "
    "personali da parte di Leadders per la valutazione di fattibilità creditizia (cessione del "
    "quinto) e alla trasmissione dei soli dati qualificati a un consulente finanziario iscritto "
    "all'OAM. Il servizio si limita alla trasmissione dei dati a partner finanziari autorizzati e "
    "non costituisce erogazione diretta di credito. Ho preso visione dell'informativa privacy e dei "
    "miei diritti (accesso, rettifica, cancellazione, opposizione, portabilità)."
)


def client_meta(request: Request):
    return {"ip": abuse.client_ip(request), "user_agent": request.headers.get("user-agent", ""), "ua": request.headers.get("user-agent", ""), "url": request.headers.get("referer", "")}


# ---------- Models ----------
class StageUpdate(BaseModel):
    pipeline_stage: str
    esito_finale: Optional[Dict[str, Any]] = None  # {importo, banca, note} per Erogato / {motivo, note} per Perso


class NoteUpdate(BaseModel):
    note_consulente: str


class ChatMessage(BaseModel):
    session_id: str
    text: str = Field(..., min_length=1, max_length=2000)


class LoginRequest(BaseModel):
    email: Optional[str] = None
    identifier: Optional[str] = None
    password: str


class MfaVerify(BaseModel):
    mfa_token: str
    code: str = Field(..., min_length=6, max_length=7)


class MfaToken(BaseModel):
    mfa_token: str


class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


@api_router.post("/auth/change-password")
async def change_password(payload: ChangePassword, current=Depends(get_current_user)):
    user = await db.users.find_one({"email": current["email"]})
    if not user or not auth.verify_password(payload.current_password, user.get("password_hash") or ""):
        raise HTTPException(status_code=401, detail="Password attuale non corretta")
    await db.users.update_one({"email": current["email"]}, {"$set": {
        "password_hash": auth.hash_password(payload.new_password), "has_password": True,
        "password_changed_at": now_iso()}})
    return {"ok": True}


class GoogleSession(BaseModel):
    session_id: str = Field(..., min_length=8, max_length=512)


class UserCreate(BaseModel):
    email: str
    name: str = ""
    role: str = "consulente"
    password: Optional[str] = Field(None, min_length=8, max_length=128)


class SettingsUpdate(BaseModel):
    landing: Optional[Dict[str, Any]] = None
    chatbot: Optional[Dict[str, Any]] = None
    soglie: Optional[Dict[str, Any]] = None
    notifiche: Optional[Dict[str, Any]] = None
    integrazioni: Optional[Dict[str, Any]] = None
    acchiappo: Optional[Dict[str, Any]] = None
    limiti: Optional[Dict[str, Any]] = None
    recensioni: Optional[Dict[str, Any]] = None
    webhook: Optional[Dict[str, Any]] = None
    recupero: Optional[Dict[str, Any]] = None
    tracking: Optional[Dict[str, Any]] = None


class ContattoParziale(BaseModel):
    session_id: str = Field(..., max_length=64)
    telefono: str = Field(..., min_length=6, max_length=20)
    nome: str = Field("", max_length=80)
    page_url: str = Field("", max_length=300, pattern=r"^(https://[^\s]*)?$")
    event_id: str = Field("", max_length=64, pattern=r"^[A-Za-z0-9_-]*$")
    website: str = Field("", max_length=200)  # honeypot


def _set_session_cookie(response: Response, token: str):
    response.set_cookie("session_token", token, httponly=True, secure=True, samesite="lax",
                        path="/", max_age=auth.ACCESS_TTL_HOURS * 3600)


async def _mfa_step(user):
    """Secondo fattore obbligatorio per ogni accesso (password o Google)."""
    uid = str(user.get("_id"))
    if user.get("totp_enabled"):
        return {"mfa_required": True, "mfa_token": totp.create_mfa_token(uid, "verify"), "user": {"name": user.get("name")}}
    secret = user.get("totp_pending_secret") or totp.new_secret()
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"totp_pending_secret": secret}})
    uri, qr = totp.provisioning(secret, user.get("name") or user["email"])
    return {"setup_required": True, "mfa_token": totp.create_mfa_token(uid, "setup"),
            "otpauth_uri": uri, "qr": qr, "secret": secret, "user": {"name": user.get("name")}}


# ---------- Auth ----------
@api_router.post("/auth/google/session")
async def google_session(payload: GoogleSession, request: Request):
    rate_limit(request, "google_session", limit=10, window=60)
    data = await google_auth.fetch_session_data(payload.session_id)
    user = await google_auth.resolve_user(db, data)
    return await _mfa_step(user)


@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("session_token", path="/", samesite="lax", secure=True)
    return {"ok": True}


# ---------- Gestione utenti (solo admin) ----------
@api_router.get("/users")
async def list_users(current=Depends(require_admin)):
    docs = await db.users.find({}, {"_id": 0}).sort("email", 1).to_list(200)
    hidden = {"password_hash", "totp_secret", "totp_pending_secret"}
    return [{**{k: v for k, v in d.items() if k not in hidden}, "google_only": not d.get("password_hash"),
             "totp_enabled": bool(d.get("totp_enabled"))} for d in docs]


@api_router.post("/users")
async def create_user(payload: UserCreate, current=Depends(require_admin)):
    email = payload.email.strip().lower()
    if "@" not in email:
        raise HTTPException(status_code=400, detail="Email non valida")
    if payload.role not in ("admin", "consulente"):
        raise HTTPException(status_code=400, detail="Ruolo non valido")
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="Utente già presente")
    doc = {
        "email": email, "name": payload.name.strip() or email.split("@")[0], "role": payload.role,
        "name_key": re.sub(r"\s+", " ", (payload.name.strip() or email.split("@")[0]).lower()),
        "password_hash": auth.hash_password(payload.password) if payload.password else None,
        "has_password": bool(payload.password), "totp_enabled": False,
        "created_at": now_iso(), "created_by": current["email"],
    }
    await db.users.insert_one(dict(doc))
    doc.pop("password_hash", None)
    return doc


@api_router.post("/users/{email}/reset-totp")
async def reset_user_totp(email: str, current=Depends(require_admin)):
    res = await db.users.update_one({"email": email.strip().lower()}, {
        "$set": {"totp_enabled": False}, "$unset": {"totp_secret": "", "totp_pending_secret": ""}})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Utente non trovato")
    return {"reset": True}


@api_router.delete("/users/{email}")
async def delete_user(email: str, current=Depends(require_admin)):
    email = email.strip().lower()
    if email == current["email"]:
        raise HTTPException(status_code=400, detail="Non puoi eliminare il tuo account")
    res = await db.users.delete_one({"email": email})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Utente non trovato")
    return {"deleted": True}


# ---------- Impostazioni sito & chatbot ----------
@api_router.get("/settings/public")
async def settings_public():
    return site_settings.public_view(await site_settings.get(db))


@api_router.get("/settings")
async def settings_get(current=Depends(get_current_user)):
    data = site_settings.mask(await site_settings.get(db))
    if current.get("role") != "admin":
        for section, keys in site_settings.SECRET_FIELDS.items():
            for k in keys:
                data[section][k] = ""
    return data


@api_router.put("/settings")
async def settings_put(payload: SettingsUpdate, current=Depends(require_admin)):
    try:
        saved = await site_settings.save(db, payload.model_dump(exclude_none=True), current["email"])
        return site_settings.mask(saved)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@api_router.post("/settings/test-email")
async def settings_test_email(current=Depends(require_admin)):
    cfg = (await site_settings.get(db))["notifiche"]
    to = cfg.get("email_consulente") or current["email"]
    try:
        mid = await notifications.send_email(
            to=to, subject="Leadders: test notifiche attivo",
            html=notifications.email_template("Notifiche attive", [
                "Questa è un'email di prova inviata dal CRM Leadders.",
                "I richiami di rinnovo verranno inviati a questo indirizzo."]))
        return {"ok": True, "to": to, "id": mid}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Invio email non riuscito: {str(e)[:200]}")


@api_router.post("/settings/test-sms")
async def settings_test_sms(current=Depends(require_admin)):
    cfg = (await site_settings.get(db))["notifiche"]
    if not cfg.get("telefono_consulente"):
        raise HTTPException(status_code=400, detail="Inserisci il telefono del consulente")
    try:
        sid = await notifications.send_sms(cfg, cfg["telefono_consulente"], "Leadders: test SMS richiami attivo.")
        return {"ok": True, "sid": sid}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e)[:300])


@api_router.post("/settings/test-infocamere")
async def settings_test_infocamere(current=Depends(require_admin)):
    cfg = (await site_settings.get(db))["integrazioni"]
    if not cfg.get("openapi_token"):
        raise HTTPException(status_code=400, detail="Inserisci il token Openapi.it (InfoCamere)")
    try:
        return await company_data.test_connection(cfg)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e)[:300])


# ---------- Attività & Vista Oggi ----------
class ActivityIn(BaseModel):
    tipo: str = Field(..., pattern="^(chiamata|appuntamento|follow-up|email|nota)$")
    titolo: Optional[str] = Field(None, max_length=120)
    data: str = Field(..., min_length=10, max_length=40)
    esito: Optional[str] = Field("", max_length=60)
    note: Optional[str] = Field("", max_length=2000)
    done: bool = False


class ActivityPatch(BaseModel):
    done: Optional[bool] = None
    esito: Optional[str] = Field(None, max_length=60)
    note: Optional[str] = Field(None, max_length=2000)
    data: Optional[str] = Field(None, min_length=10, max_length=40)


@api_router.get("/today")
async def today(current=Depends(get_current_user)):
    return await activities.today_view(db)


class VerificaAziendaUpdate(BaseModel):
    stato: Optional[str] = Field(None, pattern=r"^(aperta|in_verifica|fattibile|non_fattibile)$")
    assegnato_a: Optional[str] = Field(None, max_length=200)
    note: Optional[str] = Field(None, max_length=2000)


@api_router.get("/criticita")
async def criticita_list(stato: Optional[str] = None, current=Depends(get_current_user)):
    data = await criticita.elenco(db, stato)
    users = await db.users.find({}, {"_id": 0, "email": 1, "name": 1, "role": 1}).to_list(200)
    data["consulenti"] = users
    return data


@api_router.patch("/leads/{lead_id}/verifica-azienda")
async def criticita_update(lead_id: str, payload: VerificaAziendaUpdate, current=Depends(get_current_user)):
    lead = await db.leads.find_one({"id": lead_id})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    if not lead.get("criticita_azienda"):
        raise HTTPException(status_code=400, detail="Il lead non ha criticità aziendali")
    consulente = None
    if payload.assegnato_a:
        if current.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Solo l'amministratore assegna le verifiche")
        consulente = await db.users.find_one({"email": payload.assegnato_a.lower()}, {"_id": 0, "email": 1, "name": 1})
        if not consulente:
            raise HTTPException(status_code=404, detail="Consulente non trovato")
    elif payload.assegnato_a == "" and current.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Solo l'amministratore assegna le verifiche")
    assegnato = (lead.get("verifica_azienda") or {}).get("assegnato_a")
    if payload.stato in ("fattibile", "non_fattibile") and current.get("role") != "admin" and assegnato != current.get("email"):
        raise HTTPException(status_code=403, detail="Solo il consulente assegnato o l'amministratore può decidere")
    v, stage, actions = criticita.applica(lead, payload, current, consulente)
    history = lead.get("history", []) + [{"ts": now_iso(), "action": a} for a in actions]
    update = {"verifica_azienda": v, "history": history, "updated_at": now_iso()}
    if stage and lead.get("pipeline_stage") not in scoring_rules.STAGE_FINALI:
        update["pipeline_stage"] = stage
        history.append({"ts": now_iso(), "action": f"Stage: {lead.get('pipeline_stage')} → {stage}"})
    await db.leads.update_one({"id": lead_id}, {"$set": update})
    return serialize(await db.leads.find_one({"id": lead_id}))


@api_router.get("/leads/{lead_id}/activities")
async def list_activities(lead_id: str, current=Depends(get_current_user)):
    return await db.activities.find({"lead_id": lead_id}, {"_id": 0}).sort("data", -1).to_list(500)


@api_router.post("/leads/{lead_id}/activities")
async def create_activity(lead_id: str, payload: ActivityIn, current=Depends(get_current_user)):
    lead = await db.leads.find_one({"id": lead_id})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    doc = activities.build(lead_id, payload, current)
    await db.activities.insert_one(dict(doc))
    await db.leads.update_one({"id": lead_id}, {"$push": {"history": {
        "ts": now_iso(), "action": f"{doc['tipo'].capitalize()}: {doc['titolo']}" + (f" → {doc['esito']}" if doc['esito'] else ""), "by": current["email"]}}})
    return doc


@api_router.patch("/activities/{activity_id}")
async def update_activity(activity_id: str, payload: ActivityPatch, current=Depends(get_current_user)):
    update = payload.model_dump(exclude_none=True)
    if not update:
        raise HTTPException(status_code=400, detail="Nessuna modifica")
    if update.get("done") is True:
        update["done_at"] = now_iso()
    res = await db.activities.find_one_and_update({"id": activity_id}, {"$set": update}, projection={"_id": 0}, return_document=True)
    if not res:
        raise HTTPException(status_code=404, detail="Attività non trovata")
    return res


@api_router.delete("/activities/{activity_id}")
async def delete_activity(activity_id: str, current=Depends(get_current_user)):
    res = await db.activities.delete_one({"id": activity_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Attività non trovata")
    return {"deleted": True}


@api_router.post("/settings/test-web-search")
async def settings_test_web(current=Depends(require_admin)):
    cfg = (await site_settings.get(db))["integrazioni"]
    if not cfg.get("tavily_api_key"):
        raise HTTPException(status_code=400, detail="Inserisci la API key Tavily")
    try:
        import company_news
        res = await company_news.search_news("Stellantis", cfg["tavily_api_key"], max_results=2)
        return {"ok": True, "fonti": len(res)}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Ricerca web non riuscita: {str(e)[:200]}")


# ---------- Richiami ----------
def _dash_url(request: Request):
    origin = request.headers.get("origin") or ""
    return f"{origin}/dashboard" if origin.startswith("https://") else ""


@api_router.get("/reminders")
async def list_reminders(status: Optional[str] = None, current=Depends(get_current_user)):
    q = {"status": status} if status else {}
    docs = await db.reminders.find(q, {"_id": 0}).sort("due_at", 1).to_list(2000)
    return docs


@api_router.post("/reminders/sync")
async def sync_reminders(current=Depends(get_current_user)):
    return {"created": await reminders.sync_all(db)}


@api_router.post("/reminders/{reminder_id}/send")
async def send_reminder_now(reminder_id: str, request: Request, current=Depends(get_current_user)):
    r = await db.reminders.find_one({"id": reminder_id}, {"_id": 0})
    if not r:
        raise HTTPException(status_code=404, detail="Richiamo non trovato")
    cfg = (await site_settings.get(db))["notifiche"]
    status, log = await reminders.dispatch(db, r, cfg, _dash_url(request))
    return {"status": status, "log": log}


@api_router.post("/reminders/run-due")
async def run_due_reminders(request: Request, current=Depends(require_admin)):
    cfg = (await site_settings.get(db))["notifiche"]
    return await reminders.dispatch_due(db, cfg, _dash_url(request))


@api_router.post("/cron/reminders")
async def cron_reminders(request: Request):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    header = request.headers.get("authorization", "")
    token = header[7:] if header.startswith("Bearer ") else ""
    secret = os.environ.get("WEBHOOK_CRON_SECRET", "")
    if not secret or not hmac.compare_digest(token, secret):
        raise HTTPException(status_code=401, detail="Non autorizzato")
    run_id = request.headers.get("x-webhook-id") or str(uuid.uuid4())
    if await db.cron_runs.find_one({"run_id": run_id}):
        return {"accepted": True, "duplicate": True}
    await db.cron_runs.insert_one({"run_id": run_id, "job": "reminders", "ts": now_iso()})

    async def _work():
        try:
            cfg = (await site_settings.get(db))["notifiche"]
            res = await reminders.dispatch_due(db, cfg)
            await db.cron_runs.update_one({"run_id": run_id}, {"$set": {"result": res, "done_at": now_iso()}})
        except Exception as e:
            logger.error(f"cron reminders failed: {e}")

    asyncio.create_task(_work())
    return {"accepted": True, "run_id": run_id}


@api_router.post("/auth/login")
async def login(payload: LoginRequest, request: Request, response: Response):
    ident = (payload.identifier or payload.email or "").strip()
    if not ident:
        raise HTTPException(status_code=422, detail="Inserisci nome e cognome o email")
    identifier = f"{abuse.client_ip(request)}:{ident.lower()}"
    account_key = f"acct:{ident.lower()}"
    if await auth.check_lockout(db, identifier) or await auth.check_lockout(db, account_key):
        raise HTTPException(status_code=429, detail="Troppi tentativi falliti. Riprova tra 15 minuti.")
    user = await db.users.find_one({"name_key": re.sub(r"\s+", " ", ident.lower())})
    if not user or not user.get("password_hash") or not auth.verify_password(payload.password, user["password_hash"]):
        await auth.record_failed(db, identifier)
        await auth.record_failed(db, account_key)
        raise HTTPException(status_code=401, detail="Nome e cognome o password non corretti")
    await auth.clear_attempts(db, identifier)
    await auth.clear_attempts(db, account_key)
    return await _mfa_step(user)


@api_router.post("/auth/totp/verify")
async def totp_verify(payload: MfaVerify, request: Request, response: Response):
    rate_limit(request, "totp_verify", limit=15, window=300)
    try:
        data = totp.decode_mfa_token(payload.mfa_token)
        user = await db.users.find_one({"_id": ObjectId(data["sub"])})
    except Exception:
        raise HTTPException(status_code=401, detail="Sessione scaduta: ripeti l'accesso")
    if not user:
        raise HTTPException(status_code=401, detail="Utente non trovato")
    if data["purpose"] == "setup":
        secret = user.get("totp_pending_secret")
        if not totp.verify_code(secret, payload.code):
            raise HTTPException(status_code=401, detail="Codice non valido: controlla l'app Authenticator")
        await db.users.update_one({"_id": user["_id"]}, {
            "$set": {"totp_secret": secret, "totp_enabled": True, "totp_enabled_at": now_iso()},
            "$unset": {"totp_pending_secret": ""}})
    elif not totp.verify_code(user.get("totp_secret"), payload.code):
        raise HTTPException(status_code=401, detail="Codice non valido")
    user = await db.users.find_one({"_id": user["_id"]})
    token = auth.create_access_token(str(user["_id"]), user["email"])
    _set_session_cookie(response, token)
    return {"token": token, "user": public_user(user)}


@api_router.get("/auth/me")
async def me(current=Depends(get_current_user)):
    return current


# ---------- Health ----------
@api_router.get("/")
async def root():
    return {"message": "Leadders API attiva"}


@api_router.get("/settings/usage")
async def chat_usage(current=Depends(get_current_user)):
    return await abuse.stats(db)


class SimulazioniStart(BaseModel):
    n: int = Field(20, ge=1, le=150)


@api_router.post("/admin/simulazioni")
async def simulazioni_start(payload: SimulazioniStart, current=Depends(require_admin)):
    if simulatore.STATE["running"]:
        raise HTTPException(status_code=409, detail="Una generazione è già in corso")
    simulatore.avvia(app, payload.n)
    return {"ok": True, **simulatore.STATE}


@api_router.get("/admin/simulazioni")
async def simulazioni_status(current=Depends(get_current_user)):
    presenti = await db.leads.count_documents({"source": simulatore.SOURCE})
    return {**simulatore.STATE, "presenti": presenti}


@api_router.delete("/admin/simulazioni")
async def simulazioni_delete(current=Depends(require_admin)):
    ids = [d["id"] for d in await db.leads.find({"source": simulatore.SOURCE}, {"_id": 0, "id": 1}).to_list(5000)]
    sessions = [d["id"] for d in await db.chat_sessions.find({"source": simulatore.SOURCE}, {"_id": 0, "id": 1}).to_list(5000)]
    r = await db.leads.delete_many({"source": simulatore.SOURCE})
    await db.chat_sessions.delete_many({"source": simulatore.SOURCE})
    if ids or sessions:
        await db.activities.delete_many({"lead_id": {"$in": ids}})
        await db.reminders.delete_many({"lead_id": {"$in": ids}})
        await db.consent_log.delete_many({"$or": [{"lead_id": {"$in": ids}}, {"session_id": {"$in": sessions}}]})
    return {"ok": True, "eliminati": r.deleted_count}


@api_router.post("/settings/test-whatsapp")
async def test_whatsapp(current=Depends(require_admin)):
    cfg = (await site_settings.get(db))["notifiche"]
    if not cfg.get("telefono_consulente"):
        raise HTTPException(status_code=400, detail="Inserisci il telefono del consulente")
    try:
        sid = await notifications.send_whatsapp(cfg, cfg["telefono_consulente"],
                                                notifications.whatsapp_client_text("Test", "Leadders", cfg.get("nome_consulente"), cfg.get("fascia_richiamo"), "messaggio di prova"))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True, "sid": sid}


# ---------- Chat agente AI ----------
@api_router.post("/chat/start")
async def chat_start(request: Request, payload: Optional[ChatStart] = None):
    rate_limit(request, "chat_start", limit=10, window=60)
    settings = await site_settings.get(db)
    await abuse.check_start(db, request, payload.website if payload else "", settings["limiti"])
    session_id = str(uuid.uuid4())
    source = (payload.source if payload else "leadders")
    saluto = settings["chatbot"]["saluto"]
    if source == "acchiappo":
        saluto = saluto.replace("Leadders", settings["acchiappo"]["nome_brand"])
    greeting, options = parse_options(saluto)
    history = [{"role": "assistant", "content": greeting}]
    pf = payload.prefill if payload else None
    if pf and (pf.importo or pf.durata_mesi):
        parts = []
        if pf.importo: parts.append(f"importo richiesto {pf.importo:,} €".replace(",", "."))
        if pf.durata_mesi: parts.append(f"durata {pf.durata_mesi} mesi")
        if pf.profilo: parts.append(f"profilo {pf.profilo}")
        riepilogo = ", ".join(parts)
        tail = greeting.split("Partiamo:", 1)[1].strip() if "Partiamo:" in greeting else greeting
        greeting = f"Perfetto, ho già registrato: **{riepilogo}**. Non te li richiederò. Partiamo: {tail}"
        history = [
            {"role": "user", "content": f"Dal simulatore ho già indicato: {riepilogo}. Non richiedermeli."},
            {"role": "assistant", "content": greeting},
        ]
    await db.chat_sessions.insert_one({
        "id": session_id, "history": history, "completed": False, "source": source,
        "lead_id": None, "created_at": now_iso(),
    })
    return {"session_id": session_id, "message": greeting, "completed": False, "options": options}


async def _finalize(session, history, meta=None):
    meta = meta or {}
    structured = await agent.extract_data(history)
    az_nome = (structured.get("azienda") or {}).get("nome") or \
        (structured.get("azienda") or {}).get("ragione_sociale")
    azienda_analysis = session.get("azienda_analysis")
    if not azienda_analysis and structured.get("categoria", "").lower() in ("privato", "pubblico", "ministeriale", "militare", "para-pubblico") and az_nome:
        try:
            azienda_analysis = await company_data.analyze(az_nome, (await site_settings.get(db))["integrazioni"])
        except Exception as e:
            logger.error(f"company analysis failed: {e}")
    if azienda_analysis:
        structured["azienda_analysis"] = azienda_analysis
    result = scoring.evaluate_full(structured)

    ana = structured.get("anagrafica") or {}
    contatto = {
        "nome": (f"{ana.get('nome','')}").strip() or "Senza nome",
        "telefono": ana.get("telefono", ""),
        "email": ana.get("email", ""),
        "anno_nascita": ana.get("data_nascita", ""),
    }

    lead_id = session.get("lead_id") or str(uuid.uuid4())
    consenso = bool(structured.get("consenso_gdpr"))
    gdpr_consent = None
    if consenso:
        gdpr_consent = {
            "id": str(uuid.uuid4()),
            "lead_id": lead_id,
            "session_id": session.get("id"),
            "nome": contatto["nome"],
            "email": contatto["email"],
            "telefono": contatto["telefono"],
            "consenso": True,
            "versione": CONSENT_VERSION,
            "testo": INFORMATIVA_GDPR,
            "timestamp": now_iso(),
            "ip": meta.get("ip", ""),
            "user_agent": meta.get("user_agent", ""),
        }
        await db.consent_log.insert_one(dict(gdpr_consent))

    lead = {
        "id": lead_id,
        "created_at": now_iso(), "updated_at": now_iso(),
        "source": session.get("source") or "leadders",
        "contatto": contatto,
        "structured": structured,
        "azienda_analysis": azienda_analysis,
        **result,
        "gdpr_consent": gdpr_consent,
        "note_consulente": "",
        "verifica_azienda": criticita.iniziale({"criticita_azienda": result.get("criticita_azienda")}),
        "history": [{"ts": now_iso(), "action": f"Lead da agente AI → {result['pipeline_stage']}"}],
        "transcript": history,
    }
    partial_id = session.get("lead_id")
    if partial_id and await db.leads.find_one({"id": partial_id, "parziale": True}, {"_id": 1}):
        lead["id"] = partial_id
        lead["history"].insert(0, {"ts": now_iso(), "action": "Lead parziale completato dal cliente"})
        await db.leads.replace_one({"id": partial_id}, dict(lead))
    else:
        await db.leads.insert_one(dict(lead))
    try:
        await reminders.create_for_lead(db, lead)
    except Exception as e:
        logger.error(f"reminder creation failed: {e}")
    if session.get("source") == simulatore.SOURCE:
        return lead  # nessuna notifica reale per i clienti virtuali
    settings_all = await site_settings.get(db)
    asyncio.create_task(outbound.dispatch(db, settings_all, lead, "lead.completed", "Lead", meta))
    try:
        await _notify_new_lead(lead)
    except Exception as e:
        logger.error(f"new lead email failed: {e}")
    try:
        await _whatsapp_client(lead, session.get("source"))
    except Exception as e:
        logger.error(f"whatsapp client failed: {e}")
    return lead


async def _whatsapp_client(lead, source):
    s = await site_settings.get(db)
    cfg = s["notifiche"]
    tel = lead["contatto"].get("telefono")
    if not (cfg.get("whatsapp_cliente") and tel and lead.get("gdpr_consent")):
        return
    brand = s["acchiappo"]["nome_brand"] if source == "acchiappo" else "Leadders"
    body = notifications.whatsapp_client_text(lead["contatto"].get("nome"), brand, cfg.get("nome_consulente"),
                                              cfg.get("fascia_richiamo"), lead.get("esito_titolo"))
    sid = await notifications.send_whatsapp(cfg, tel, body)
    await db.leads.update_one({"id": lead["id"]}, {"$push": {"history": {"ts": now_iso(), "action": f"WhatsApp inviato al cliente ({sid})"}}})


async def _notify_new_lead(lead):
    cfg = (await site_settings.get(db))["notifiche"]
    to = cfg.get("email_consulente")
    if not to or not cfg.get("email_nuovo_lead", True):
        return
    c = lead["contatto"]
    lines = [
        f"Esito: {lead.get('esito_titolo')} — stage: {lead.get('pipeline_stage')} — score categoria {lead.get('score_categoriale')} / assicurativo {lead.get('score_assicurativo')}%",
        f"Cliente: {c.get('nome')} — tel. {c.get('telefono') or 'n.d.'} — {c.get('email') or 'n.d.'} — età {lead.get('eta') or 'n.d.'}",
        f"Categoria: {(lead.get('derived') or {}).get('categoria')} — importo desiderato {lead.get('importo_desiderato') or 'n.d.'} €",
    ]
    if lead.get("ko_reasons"):
        lines.append("Motivi KO: " + "; ".join(lead["ko_reasons"]))
    if lead.get("criticita_azienda"):
        lines.append("ALLERTA AZIENDA da verificare: " + "; ".join(lead["criticita_azienda"]))
    az = lead.get("azienda_analysis") or {}
    if az.get("sintesi_web"):
        lines.append("Notizie recenti: " + az["sintesi_web"])
    if lead.get("rinnovi"):
        lines.append("Finanziamenti: " + "; ".join(f"{r.get('tipo')} {r.get('con_chi') or ''} rinnovabile da {r.get('data_rinnovabilita') or 'n.d.'}" for r in lead["rinnovi"]))
    lines.append("— Trascrizione intervista —")
    for m in lead.get("transcript") or []:
        who = "Cliente" if m["role"] == "user" else "Assistente"
        testo = m["content"].replace("**", "")
        lines.append(f"{who}: {testo}")
    await notifications.send_email(
        to=to, subject=f"Nuovo lead {lead.get('esito_algoritmo', '').upper()}: {c.get('nome')} — {lead.get('pipeline_stage')}",
        html=notifications.email_template(f"Nuovo lead: {c.get('nome')}", lines))


@api_router.post("/chat/contatto")
async def chat_contatto(payload: ContattoParziale, request: Request):
    """Cattura contatto parziale (exit intent / inattività): crea subito un lead 'Incompleto' e lo smista."""
    abuse.require_browser(request)
    if (payload.website or "").strip():
        raise HTTPException(status_code=400, detail="Richiesta non valida")
    rate_limit(request, "chat_contatto", limit=10, window=300)
    await abuse._bump(db, f"contatto:{abuse.client_ip(request)}", 10, "Troppe richieste di richiamo per oggi.")
    await abuse._bump(db, "global:contatto", 300, "Servizio momentaneamente non disponibile.")
    session = await db.chat_sessions.find_one({"id": payload.session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Sessione non trovata")
    if session.get("completed"):
        return {"ok": True, "lead_id": session.get("lead_id")}
    tel = notifications.normalize_phone(payload.telefono)
    if not tel or not re.fullmatch(r"\+39\s?3\d{8,9}", tel) and not re.fullmatch(r"\+\d{8,15}", tel):
        raise HTTPException(status_code=400, detail="Numero non valido")
    if await db.leads.count_documents({"contatto.telefono": tel, "parziale": True, "created_at": {"$gte": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}}) >= 2:
        raise HTTPException(status_code=429, detail="Abbiamo già registrato questo numero: un consulente ti richiamerà.")
    nome = payload.nome.strip() or "Contatto da recuperare"
    now = now_iso()
    if session.get("lead_id"):
        await db.leads.update_one({"id": session["lead_id"]}, {"$set": {"contatto.telefono": tel, "contatto.nome": nome}})
        return {"ok": True, "lead_id": session["lead_id"]}
    lead_id = str(uuid.uuid4())
    user_msgs = [m["content"] for m in session.get("history", []) if m["role"] == "user"]
    importo = next((int(re.sub(r"\D", "", m)) for m in user_msgs if re.fullmatch(r"\s*\d[\d.]{3,}\s*€?\s*", m)), None)
    lead = {
        "id": lead_id, "event_id": payload.event_id or lead_id, "created_at": now, "source": session.get("source", "leadders"), "parziale": True,
        "contatto": {"nome": nome, "telefono": tel, "email": "", "anno_nascita": ""},
        "esito_algoritmo": "incompleto", "esito_titolo": "Chat interrotta: da richiamare", "esito_messaggio": "Il cliente ha lasciato il numero senza completare la verifica.",
        "pipeline_stage": scoring.PIPELINE_STAGES[0], "tier": "bronze", "score_categoriale": 0, "score_assicurativo": 0, "esito_assicurativo": "n.d.",
        "importo_desiderato": importo, "derived": {}, "rata": {}, "ko_reasons": [], "criticita_azienda": [], "rinnovi": [],
        "consenso_gdpr": False, "gdpr_consent": None, "note_consulente": "",
        "verifica_azienda": criticita.iniziale({}), "transcript": session.get("history", []),
        "history": [{"ts": now, "action": "Lead parziale da recupero chat (exit intent)"}],
    }
    await db.leads.insert_one(dict(lead))
    await db.chat_sessions.update_one({"id": session["id"]}, {"$set": {"lead_id": lead_id, "contatto_parziale": {"telefono": tel, "nome": nome, "consenso": True, "consenso_ts": now}, "updated_at": now}})
    if session.get("source") != simulatore.SOURCE:
        settings_all = await site_settings.get(db)
        meta = {"ip": abuse.client_ip(request), "ua": request.headers.get("user-agent", ""), "url": payload.page_url}
        asyncio.create_task(outbound.dispatch(db, settings_all, lead, "lead.partial", "Contact", meta))
    return {"ok": True, "lead_id": lead_id}


@api_router.post("/cron/recupero")
async def cron_recupero(request: Request):
    header = request.headers.get("authorization", "")
    token = header[7:] if header.startswith("Bearer ") else ""
    secret = os.environ.get("WEBHOOK_CRON_SECRET", "")
    if not secret or not hmac.compare_digest(token, secret):
        raise HTTPException(status_code=401, detail="Non autorizzato")
    run_id = request.headers.get("x-webhook-id") or str(uuid.uuid4())
    if await db.cron_runs.find_one({"run_id": run_id}):
        return {"accepted": True, "duplicate": True}
    await db.cron_runs.insert_one({"run_id": run_id, "job": "recupero", "ts": now_iso()})

    async def _work():
        try:
            res = await outbound.recupero_abbandonati(db, await site_settings.get(db))
            await db.cron_runs.update_one({"run_id": run_id}, {"$set": {"result": res, "done_at": now_iso()}})
        except Exception as e:
            logger.error(f"cron recupero failed: {e}")

    asyncio.create_task(_work())
    return {"accepted": True, "run_id": run_id}


@api_router.post("/settings/test-webhook")
async def settings_test_webhook(current=Depends(require_admin)):
    s = await site_settings.get(db)
    if not s["webhook"].get("url"):
        raise HTTPException(status_code=400, detail="Inserisci l'URL del webhook")
    fake = {"id": "test-" + str(uuid.uuid4())[:8], "source": "test", "contatto": {"nome": "Mario Rossi (test)", "telefono": "+39 333 0000000", "email": "test@example.com"},
            "esito_algoritmo": "qualificato", "esito_titolo": "Test webhook", "tier": "gold", "pipeline_stage": "Nuovo", "score_categoriale": 9, "importo_desiderato": 20000, "derived": {"categoria": "pubblico"}}
    try:
        status = await outbound.send_webhook({**s["webhook"], "attivo": True}, fake, "lead.test")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook non raggiungibile: {e}")
    return {"ok": status is not None and status < 400, "status": status}


@api_router.post("/chat/message")
async def chat_message(payload: ChatMessage, request: Request):
    rate_limit(request, "chat_message", limit=40, window=300)
    session = await db.chat_sessions.find_one({"id": payload.session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Sessione non trovata")
    if session.get("completed"):
        return {"message": "L'intervista è già stata completata.", "completed": True}
    await abuse.check_message(db, request, session, (await site_settings.get(db))["limiti"])

    history = session.get("history", [])
    history.append({"role": "user", "content": payload.text})

    cfg = dict((await site_settings.get(db))["chatbot"])
    if session.get("source") == "acchiappo":
        brand = (await site_settings.get(db))["acchiappo"]["nome_brand"]
        cfg["nome_assistente"] = f"Assistente {brand}"
        cfg["istruzioni_extra"] = (cfg.get("istruzioni_extra") or "") + f"\nIl servizio si chiama \"{brand}\": non nominare mai \"Leadders\"."
    azienda_analysis = session.get("azienda_analysis")
    # Agente esterno: appena il cliente nomina l'azienda, verifica crisi/CIG/procedure prima di proseguire
    if not azienda_analysis and len(history) >= 2:
        last_assistant = history[-2].get("content", "")
        if re.search(r"azienda|ente|amministrazione|datore|lavori|società|dove lavori", last_assistant, re.I):
            try:
                nome = await agent.detect_company(last_assistant, payload.text)
                if nome:
                    azienda_analysis = await company_data.analyze(nome, (await site_settings.get(db))["integrazioni"])
                    if azienda_analysis:
                        azienda_analysis["nome_rilevato"] = nome
                        await db.chat_sessions.update_one({"id": payload.session_id}, {"$set": {"azienda_analysis": azienda_analysis}})
            except Exception as e:
                logger.error(f"live company analysis failed: {e}")
    if azienda_analysis:
        cfg["azienda_analysis"] = azienda_analysis

    try:
        reply = await agent.next_message(history[:-1], payload.text, cfg)
    except Exception as e:
        logger.error(f"LLM error: {e}")
        raise HTTPException(status_code=503, detail="L'assistente è momentaneamente non disponibile. Riprova tra qualche istante: la tua risposta non è andata persa.")

    completed = "[FINE_INTERVISTA]" in reply
    reply_clean = reply.replace("[FINE_INTERVISTA]", "").strip()
    reply_clean, options = parse_options(reply_clean)
    history.append({"role": "assistant", "content": reply_clean})

    result_payload = None
    if completed:
        options = []
        lead = await _finalize(session, history, client_meta(request))
        await db.chat_sessions.update_one({"id": payload.session_id}, {"$set": {
            "history": history, "completed": True, "lead_id": lead["id"]}})
        result_payload = serialize(lead)
    else:
        upd = {"history": history, "updated_at": now_iso()}
        if not session.get("contatto_parziale"):
            m = re.search(r"(?:\+39\s?)?3\d{2}[\s.-]?\d{6,7}\b", payload.text)
            if m:
                upd["contatto_parziale"] = {"telefono": notifications.normalize_phone(m.group(0)), "nome": ""}
        await db.chat_sessions.update_one({"id": payload.session_id}, {"$set": upd})

    return {"message": reply_clean, "completed": completed, "result": result_payload, "options": options}


# ---------- Lead CRUD ----------
@api_router.get("/leads")
async def list_leads(esito: Optional[str] = None, stage: Optional[str] = None, limit: int = 2000, current=Depends(get_current_user)):
    query: Dict[str, Any] = {}
    if esito:
        query["esito_algoritmo"] = esito
    if stage:
        query["pipeline_stage"] = stage
    docs = await db.leads.find(query).sort("created_at", -1).to_list(max(1, min(limit, 2000)))
    return [serialize(d) for d in docs]


@api_router.get("/leads/{lead_id}")
async def get_lead(lead_id: str, current=Depends(get_current_user)):
    doc = await db.leads.find_one({"id": lead_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    return serialize(doc)


@api_router.get("/leads/{lead_id}/scheda.pdf")
async def lead_scheda_pdf(lead_id: str, current=Depends(get_current_user)):
    doc = await db.leads.find_one({"id": lead_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    import scheda_pdf
    pdf = scheda_pdf.build(serialize(doc))
    nome = re.sub(r"[^A-Za-z0-9]+", "_", (doc.get("contatto") or {}).get("nome") or "cliente").strip("_")
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="scheda_{nome}.pdf"'})


@api_router.patch("/leads/{lead_id}/stage")
async def update_stage(lead_id: str, payload: StageUpdate, current=Depends(get_current_user)):
    if payload.pipeline_stage not in scoring.PIPELINE_STAGES:
        raise HTTPException(status_code=400, detail="Stage non valido")
    doc = await db.leads.find_one({"id": lead_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    history = doc.get("history", [])
    history.append({"ts": now_iso(),
                    "action": f"Stage: {doc.get('pipeline_stage')} → {payload.pipeline_stage}"})
    update = {"pipeline_stage": payload.pipeline_stage, "updated_at": now_iso(), "history": history}
    if payload.pipeline_stage in scoring_rules.STAGE_FINALI:
        ef = payload.esito_finale or {}
        importo = ef.get("importo")
        try:
            importo = float(str(importo).replace(".", "").replace(",", ".")) if str(importo or "").strip() else None
        except ValueError:
            importo = None
        update["esito_finale"] = {
            "stato": payload.pipeline_stage, "ts": now_iso(), "operatore": current.get("name"),
            "importo": importo,
            "banca": str(ef.get("banca") or "")[:120], "motivo": str(ef.get("motivo") or "")[:120],
            "note": str(ef.get("note") or "")[:1000],
        }
        history.append({"ts": now_iso(), "action": f"Esito finale: {payload.pipeline_stage}" + (f" — {update['esito_finale']['banca'] or update['esito_finale']['motivo']}" if (ef.get('banca') or ef.get('motivo')) else "")})
    await db.leads.update_one({"id": lead_id}, {"$set": update})
    return serialize(await db.leads.find_one({"id": lead_id}))


@api_router.patch("/leads/{lead_id}/note")
async def update_note(lead_id: str, payload: NoteUpdate, current=Depends(get_current_user)):
    doc = await db.leads.find_one({"id": lead_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    await db.leads.update_one({"id": lead_id}, {"$set": {
        "note_consulente": payload.note_consulente, "updated_at": now_iso()}})
    return serialize(await db.leads.find_one({"id": lead_id}))


@api_router.delete("/leads/{lead_id}")
async def delete_lead(lead_id: str, current=Depends(require_admin)):
    res = await db.leads.delete_one({"id": lead_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    return {"deleted": True}


@api_router.get("/stats")
async def stats(current=Depends(get_current_user)):
    docs = await db.leads.find({}).to_list(5000)
    total = len(docs)
    qualificati = sum(1 for d in docs if d.get("esito_algoritmo") == "qualificato")
    by_esito: Dict[str, int] = {}
    by_stage: Dict[str, int] = {}
    valore = 0
    for d in docs:
        e = d.get("esito_algoritmo", "nd")
        by_esito[e] = by_esito.get(e, 0) + 1
        s = d.get("pipeline_stage", "nd")
        by_stage[s] = by_stage.get(s, 0) + 1
        if d.get("esito_algoritmo") in ("qualificato", "consolidamento"):
            valore += d.get("importo_desiderato", 0) or 0
    return {
        "total": total, "qualificati": qualificati,
        "tasso_qualifica": round((qualificati / total * 100), 1) if total else 0,
        "valore_potenziale": valore, "by_esito": by_esito, "by_stage": by_stage,
        "stages": scoring.PIPELINE_STAGES,
        "criticita_aperte": sum(1 for d in docs if d.get("criticita_azienda") and (d.get("verifica_azienda") or {}).get("stato", "aperta") in ("aperta", "in_verifica")),
    }


@api_router.get("/pipeline")
async def pipeline(current=Depends(get_current_user)):
    docs = await db.leads.find({}).sort("created_at", -1).to_list(2000)
    board = {s: [] for s in scoring.PIPELINE_STAGES}
    for d in docs:
        s = d.get("pipeline_stage")
        if s in board:
            board[s].append(serialize(d))
    for s in board:
        board[s].sort(key=lambda l: scoring_rules.TIER_ORDER.get(l.get("tier"), 3))
    return {"stages": scoring.PIPELINE_STAGES, "board": board}


# ---------- Registro consensi GDPR ----------
@api_router.get("/consents")
async def list_consents(current=Depends(get_current_user)):
    docs = await db.consent_log.find({}).sort("timestamp", -1).to_list(5000)
    return [serialize(d) for d in docs]


@api_router.get("/consents/export")
async def export_consents(current=Depends(get_current_user)):
    docs = await db.consent_log.find({}).sort("timestamp", -1).to_list(5000)
    import csv
    import io

    def csv_safe(v):
        s = "" if v is None else str(v)
        if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
            return "'" + s
        return s

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["timestamp", "nome", "email", "telefono", "consenso", "versione", "ip", "user_agent", "lead_id", "testo"])
    for d in docs:
        writer.writerow([csv_safe(x) for x in [
            d.get("timestamp", ""), d.get("nome", ""), d.get("email", ""), d.get("telefono", ""),
            "SI" if d.get("consenso") else "NO", d.get("versione", ""), d.get("ip", ""),
            d.get("user_agent", ""), d.get("lead_id", ""), d.get("testo", ""),
        ]])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=registro_consensi_gdpr.csv"},
    )


app.include_router(api_router)


# ---------- Health check Render (solo test) ----------
# Render controlla GET / alla radice: prima non esisteva nessuna rotta
# sull'app (la rotta "/" era solo su /api), quindi rispondeva 404 e il
# deploy veniva ucciso. Questa rotta non tocca il database e non richiede auth.
@app.get("/")
async def health_root():
    return {"ok": True, "service": "leadders-api"}

_cors_env = (dotenv_values(ROOT_DIR / '.env').get('CORS_ORIGINS') or os.environ.get('CORS_ORIGINS', '')).strip()
ALLOWED_ORIGINS = [o.strip().rstrip('/') for o in _cors_env.split(',') if o.strip() and o.strip() != '*']
# Fallback sicuro: solo il dominio del prodotto (mai riflettere origini arbitrarie con credenziali)
ALLOWED_ORIGIN_REGEX = None if ALLOWED_ORIGINS else r"^https://(www\.)?leadders\.it$"


@app.middleware("http")
async def csrf_guard(request: Request, call_next):
    """Anti-CSRF: le mutazioni autenticate via cookie richiedono l'header custom X-Requested-With.
    Un sito terzo non può aggiungerlo senza preflight CORS, che l'allowlist rifiuta. (L'Origin è riscritto dall'ingress, quindi non è affidabile.)"""
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.cookies.get("session_token") \
            and not request.headers.get("authorization") \
            and request.headers.get("x-requested-with", "").lower() != "xmlhttprequest":
        return JSONResponse(status_code=403, content={"detail": "Richiesta non consentita (CSRF)"})
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Content-Security-Policy-Report-Only", "default-src 'none'; frame-ancestors 'self'")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


@app.on_event("startup")
async def startup():
    await auth.ensure_indexes(db)
    await auth.seed_admin(db)
    await site_settings.load(db)
    for old, new in scoring_rules.STAGE_MIGRATION.items():
        await db.leads.update_many({"pipeline_stage": old}, {"$set": {"pipeline_stage": new}})


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
