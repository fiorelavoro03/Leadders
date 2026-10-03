"""Richiami automatici: creati alla chiusura dell'intervista, inviati dal cron quando scadono."""
import uuid
import logging
from datetime import datetime, timezone

import notifications

logger = logging.getLogger(__name__)


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def _due_at(ym):
    y, m = ym.split("-")
    return datetime(int(y), int(m), 1, tzinfo=timezone.utc).isoformat()


def build_reminders(lead):
    out = []
    for f in lead.get("rinnovi") or []:
        if not f.get("data_richiamo"):
            continue
        out.append({
            "id": str(uuid.uuid4()), "lead_id": lead["id"], "tipo": "rinnovo",
            "nome": lead["contatto"].get("nome"), "telefono": lead["contatto"].get("telefono"),
            "email": lead["contatto"].get("email"),
            "finanziamento": f"{f.get('tipo') or 'CQS'} · {f.get('con_chi') or 'n.d.'}",
            "data_rinnovabilita": f.get("data_rinnovabilita"), "data_richiamo": f["data_richiamo"],
            "due_at": _due_at(f["data_richiamo"]), "status": "pending",
            "created_at": now_iso(), "sent_at": None, "log": [],
        })
    return out


async def create_for_lead(db, lead):
    items = build_reminders(lead)
    if items:
        await db.reminders.insert_many([dict(i) for i in items])
    return len(items)


async def sync_all(db):
    """Crea i richiami mancanti per i lead già esistenti."""
    created = 0
    async for lead in db.leads.find({}, {"_id": 0}):
        existing = await db.reminders.count_documents({"lead_id": lead["id"]})
        if existing == 0 and lead.get("rinnovi"):
            created += await create_for_lead(db, lead)
    return created


def _consultant_text(r, dash_url):
    return [
        f"Cliente: {r.get('nome') or 'n.d.'} — tel. {r.get('telefono') or 'n.d.'} — {r.get('email') or 'n.d.'}",
        f"Finanziamento: {r.get('finanziamento')}",
        f"Rinnovabile da: {r.get('data_rinnovabilita')} (richiamo programmato {r.get('data_richiamo')}).",
        "È il momento di contattare il cliente per proporre il rinnovo della cessione del quinto.",
    ] + ([f"Apri il CRM: {dash_url}"] if dash_url else [])


def _client_text(r, brand):
    return [
        f"Gentile {r.get('nome') or 'cliente'},",
        f"il tuo finanziamento ({r.get('finanziamento')}) sarà rinnovabile da {r.get('data_rinnovabilita')}.",
        f"Un consulente {brand} ti contatterà a breve per valutare insieme, senza impegno, le opzioni di rinnovo.",
    ]


async def dispatch(db, reminder, cfg, dash_url=""):
    """Invia un richiamo su tutti i canali attivi e aggiorna lo stato."""
    log = []
    ok = False
    brand = notifications._from_name()
    cons_email = cfg.get("email_consulente")
    if cons_email:
        try:
            await notifications.send_email(
                to=cons_email, subject=f"Richiamo rinnovo: {reminder.get('nome') or 'cliente'} — {reminder.get('finanziamento')}",
                html=notifications.email_template("Richiamo rinnovo cessione del quinto", _consultant_text(reminder, dash_url)))
            log.append({"canale": "email_consulente", "ok": True}); ok = True
        except Exception as e:
            log.append({"canale": "email_consulente", "ok": False, "errore": str(e)[:300]})
    if cfg.get("sms_consulente") and cfg.get("telefono_consulente"):
        try:
            await notifications.send_sms(cfg, cfg["telefono_consulente"],
                                         f"{brand}: richiamo rinnovo per {reminder.get('nome') or 'cliente'} ({reminder.get('finanziamento')}), "
                                         f"rinnovabile da {reminder.get('data_rinnovabilita')}. Tel. {reminder.get('telefono') or 'n.d.'}")
            log.append({"canale": "sms_consulente", "ok": True}); ok = True
        except Exception as e:
            log.append({"canale": "sms_consulente", "ok": False, "errore": str(e)[:300]})
    if cfg.get("notifica_cliente"):
        if reminder.get("email"):
            try:
                await notifications.send_email(
                    to=reminder["email"], subject=f"{brand}: il tuo finanziamento sta per diventare rinnovabile",
                    html=notifications.email_template("Il tuo rinnovo si avvicina", _client_text(reminder, brand)))
                log.append({"canale": "email_cliente", "ok": True}); ok = True
            except Exception as e:
                log.append({"canale": "email_cliente", "ok": False, "errore": str(e)[:300]})
        if cfg.get("sms_cliente") and reminder.get("telefono"):
            try:
                await notifications.send_sms(cfg, reminder["telefono"], " ".join(_client_text(reminder, brand)))
                log.append({"canale": "sms_cliente", "ok": True}); ok = True
            except Exception as e:
                log.append({"canale": "sms_cliente", "ok": False, "errore": str(e)[:300]})
    if not log:
        log.append({"canale": "nessuno", "ok": False, "errore": "Nessun canale configurato (email consulente mancante)"})
    status = "sent" if ok else "failed"
    await db.reminders.update_one({"id": reminder["id"]}, {"$set": {
        "status": status, "sent_at": now_iso() if ok else None, "log": log, "last_attempt": now_iso()}})
    return status, log


async def dispatch_due(db, cfg, dash_url=""):
    now = now_iso()
    due = await db.reminders.find({"status": {"$in": ["pending", "failed"]}, "due_at": {"$lte": now}}, {"_id": 0}).to_list(200)
    results = {"sent": 0, "failed": 0}
    for r in due:
        status, _ = await dispatch(db, r, cfg, dash_url)
        results[status] += 1
    return {"processed": len(due), **results}
