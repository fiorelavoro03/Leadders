from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import time
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Any, Dict
import uuid
from datetime import datetime, timezone
import jwt as pyjwt

import scoring
import agent
import auth

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI(title="Leadders API")
api_router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Non autenticato")
    try:
        payload = auth.decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Token non valido")
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Sessione scaduta")
    except pyjwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token non valido")
    user = await db.users.find_one({"email": payload.get("email")})
    if not user:
        raise HTTPException(status_code=401, detail="Utente non trovato")
    return {"email": user["email"], "name": user.get("name"), "role": user.get("role")}


# ---- Rate limiter in-memory (per IP) per endpoint pubblici ----
_rate_buckets: Dict[str, list] = {}


def rate_limit(request: Request, key: str, limit: int, window: int):
    xff = request.headers.get("x-forwarded-for", "")
    ip = xff.split(",")[0].strip() if xff else (request.client.host if request.client else "anon")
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
    return "\n".join(kept).strip(), options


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
    xff = request.headers.get("x-forwarded-for", "")
    ip = xff.split(",")[0].strip() if xff else (request.client.host if request.client else "")
    return {"ip": ip, "user_agent": request.headers.get("user-agent", "")}


# ---------- Models ----------
class StageUpdate(BaseModel):
    pipeline_stage: str


class NoteUpdate(BaseModel):
    note_consulente: str


class ChatMessage(BaseModel):
    session_id: str
    text: str = Field(..., min_length=1, max_length=2000)


class LoginRequest(BaseModel):
    email: str
    password: str


# ---------- Auth ----------
@api_router.post("/auth/login")
async def login(payload: LoginRequest, request: Request):
    email = payload.email.strip().lower()
    xff = request.headers.get("x-forwarded-for", "")
    ip = xff.split(",")[0].strip() if xff else (request.client.host if request.client else "anon")
    identifier = f"{ip}:{email}"
    if await auth.check_lockout(db, identifier):
        raise HTTPException(status_code=429, detail="Troppi tentativi falliti. Riprova tra 15 minuti.")
    user = await db.users.find_one({"email": email})
    if not user or not auth.verify_password(payload.password, user["password_hash"]):
        await auth.record_failed(db, identifier)
        raise HTTPException(status_code=401, detail="Email o password non corretti")
    await auth.clear_attempts(db, identifier)
    token = auth.create_access_token(str(user.get("_id")), user["email"])
    return {"token": token, "user": {"email": user["email"], "name": user.get("name"), "role": user.get("role")}}


@api_router.get("/auth/me")
async def me(current=Depends(get_current_user)):
    return current


# ---------- Health ----------
@api_router.get("/")
async def root():
    return {"message": "Leadders API attiva"}


# ---------- Chat agente AI ----------
@api_router.post("/chat/start")
async def chat_start(request: Request):
    rate_limit(request, "chat_start", limit=10, window=60)
    session_id = str(uuid.uuid4())
    history = [{"role": "assistant", "content": agent.GREETING}]
    await db.chat_sessions.insert_one({
        "id": session_id, "history": history, "completed": False,
        "lead_id": None, "created_at": now_iso(),
    })
    return {"session_id": session_id, "message": agent.GREETING, "completed": False, "options": []}


async def _finalize(session, history, meta=None):
    meta = meta or {}
    structured = await agent.extract_data(history)
    result = scoring.evaluate_full(structured)

    az_nome = (structured.get("azienda") or {}).get("nome") or \
        (structured.get("azienda") or {}).get("ragione_sociale")
    azienda_analysis = None
    if structured.get("categoria", "").lower() in ("privato", "pubblico", "ministeriale", "militare", "para-pubblico") and az_nome:
        try:
            azienda_analysis = await agent.analyze_company(az_nome)
        except Exception as e:
            logger.error(f"company analysis failed: {e}")

    ana = structured.get("anagrafica") or {}
    contatto = {
        "nome": (f"{ana.get('nome','')}").strip() or "Senza nome",
        "telefono": ana.get("telefono", ""),
        "email": ana.get("email", ""),
        "anno_nascita": ana.get("data_nascita", ""),
    }

    lead_id = str(uuid.uuid4())

    # GDPR: registro consenso tracciato e immutabile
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
        "source": "ai-agent",
        "contatto": contatto,
        "structured": structured,
        "azienda_analysis": azienda_analysis,
        **result,
        "gdpr_consent": gdpr_consent,
        "note_consulente": "",
        "history": [{"ts": now_iso(), "action": f"Lead da agente AI → {result['pipeline_stage']}"}],
        "transcript": history,
    }
    await db.leads.insert_one(dict(lead))
    return lead


@api_router.post("/chat/message")
async def chat_message(payload: ChatMessage, request: Request):
    rate_limit(request, "chat_message", limit=40, window=300)
    session = await db.chat_sessions.find_one({"id": payload.session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Sessione non trovata")
    if session.get("completed"):
        return {"message": "L'intervista è già stata completata.", "completed": True}

    history = session.get("history", [])
    history.append({"role": "user", "content": payload.text})

    reply = await agent.next_message(history[:-1], payload.text)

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
        await db.chat_sessions.update_one({"id": payload.session_id}, {"$set": {"history": history}})

    return {"message": reply_clean, "completed": completed, "result": result_payload, "options": options}


# ---------- Lead CRUD ----------
@api_router.get("/leads")
async def list_leads(esito: Optional[str] = None, stage: Optional[str] = None, current=Depends(get_current_user)):
    query: Dict[str, Any] = {}
    if esito:
        query["esito_algoritmo"] = esito
    if stage:
        query["pipeline_stage"] = stage
    docs = await db.leads.find(query).sort("created_at", -1).to_list(2000)
    return [serialize(d) for d in docs]


@api_router.get("/leads/{lead_id}")
async def get_lead(lead_id: str, current=Depends(get_current_user)):
    doc = await db.leads.find_one({"id": lead_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Lead non trovato")
    return serialize(doc)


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
    await db.leads.update_one({"id": lead_id}, {"$set": {
        "pipeline_stage": payload.pipeline_stage, "updated_at": now_iso(), "history": history}})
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
async def delete_lead(lead_id: str, current=Depends(get_current_user)):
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
    }


@api_router.get("/pipeline")
async def pipeline(current=Depends(get_current_user)):
    docs = await db.leads.find({}).sort("created_at", -1).to_list(2000)
    board = {s: [] for s in scoring.PIPELINE_STAGES}
    for d in docs:
        s = d.get("pipeline_stage")
        if s in board:
            board[s].append(serialize(d))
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

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


@app.on_event("startup")
async def startup():
    await auth.ensure_indexes(db)
    await auth.seed_admin(db)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
