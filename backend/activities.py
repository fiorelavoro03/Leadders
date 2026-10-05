"""Attività consulente (chiamate, appuntamenti, follow-up) e vista "Oggi"."""
import uuid
from datetime import datetime, timezone, timedelta

TIPI = ("chiamata", "appuntamento", "follow-up", "email", "nota")
ESITI = ("", "risposto", "non risposto", "richiamare", "appuntamento fissato", "interessato", "non interessato", "documenti richiesti", "pratica avviata")
STAGE_CALDI = ("Da Contattare Alto", "Da Contattare Std", "Nuovo Lead", "Valutazione Manuale")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def build(lead_id, payload, user):
    return {
        "id": str(uuid.uuid4()), "lead_id": lead_id,
        "tipo": payload.tipo, "titolo": (payload.titolo or "").strip() or payload.tipo.capitalize(),
        "data": payload.data, "esito": payload.esito or "", "note": (payload.note or "").strip(),
        "done": bool(payload.done), "created_by": user["email"], "created_at": now_iso(),
        "done_at": now_iso() if payload.done else None,
    }


def _lead_card(lead):
    c = lead.get("contatto") or {}
    return {"id": lead["id"], "nome": c.get("nome"), "telefono": c.get("telefono"), "stage": lead.get("pipeline_stage"),
            "esito": lead.get("esito_algoritmo"), "score": lead.get("score_categoriale"),
            "importo": lead.get("importo_desiderato"), "created_at": lead.get("created_at"),
            "criticita_azienda": lead.get("criticita_azienda") or [], "azienda": (lead.get("derived") or {}).get("azienda", {}).get("nome")}


async def today_view(db):
    now = datetime.now(timezone.utc)
    start_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_day = start_day + timedelta(days=1)
    since = (now - timedelta(hours=48)).isoformat()
    month = now.strftime("%Y-%m")

    hot_docs = await db.leads.find({"created_at": {"$gte": since}, "pipeline_stage": {"$in": STAGE_CALDI}}, {"_id": 0}).sort("created_at", -1).to_list(50)
    contacted = {a["lead_id"] for a in await db.activities.find({"lead_id": {"$in": [l["id"] for l in hot_docs]}}, {"lead_id": 1}).to_list(1000)}
    hot = [{**_lead_card(l), "contattato": l["id"] in contacted} for l in hot_docs]

    overdue = await db.activities.find({"done": False, "data": {"$lt": start_day.isoformat()}}, {"_id": 0}).sort("data", 1).to_list(100)
    today = await db.activities.find({"done": False, "data": {"$gte": start_day.isoformat(), "$lt": end_day.isoformat()}}, {"_id": 0}).sort("data", 1).to_list(100)
    lead_ids = {a["lead_id"] for a in overdue + today}
    leads = {l["id"]: _lead_card(l) for l in await db.leads.find({"id": {"$in": list(lead_ids)}}, {"_id": 0}).to_list(500)} if lead_ids else {}
    for a in overdue + today:
        a["lead"] = leads.get(a["lead_id"])

    renewals = await db.reminders.find({"data_richiamo": month}, {"_id": 0}).sort("due_at", 1).to_list(100)
    return {"data": now.isoformat(), "hot_leads": hot, "overdue": overdue, "today": today, "renewals": renewals,
            "counts": {"hot": len([h for h in hot if not h["contattato"]]), "overdue": len(overdue), "today": len(today), "renewals": len(renewals)}}
