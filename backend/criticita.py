"""Sezione Criticità aziendali: lead con problemi dell'azienda da verificare con un consulente scelto dall'admin."""
from datetime import datetime, timezone
import scoring_rules as R

STATI = ("aperta", "in_verifica", "fattibile", "non_fattibile")
STATO_LABELS = {"aperta": "Aperta", "in_verifica": "In verifica", "fattibile": "Fattibile", "non_fattibile": "Non fattibile"}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def iniziale(lead):
    """Record di verifica creato automaticamente alla nascita del lead se l'azienda ha criticità."""
    if not lead.get("criticita_azienda"):
        return None
    return {"stato": "aperta", "assegnato_a": None, "assegnato_nome": None, "note": "",
            "aperta_il": now_iso(), "updated_at": now_iso(), "decisa_da": None, "decisa_il": None}


def _card(lead):
    c = lead.get("contatto") or {}
    az = lead.get("azienda_analysis") or {}
    der = (lead.get("derived") or {}).get("azienda") or {}
    return {
        "id": lead["id"], "nome": c.get("nome"), "telefono": c.get("telefono"), "created_at": lead.get("created_at"),
        "stage": lead.get("pipeline_stage"), "tier": lead.get("tier"), "importo": lead.get("importo_desiderato"),
        "categoria": (lead.get("derived") or {}).get("categoria"),
        "azienda": az.get("ragione_sociale") or der.get("nome"), "rischio": az.get("rischio"),
        "stato_attivita": az.get("stato_attivita"), "cassa_integrazione": az.get("cassa_integrazione"),
        "procedure": az.get("procedure_concorsuali") or az.get("provvedimenti_noto") or az.get("provvedimenti_noti"),
        "sintesi_web": az.get("sintesi_web"), "fonte": az.get("fonte"),
        "criticita": lead.get("criticita_azienda") or [],
        "verifica": lead.get("verifica_azienda") or iniziale(lead),
    }


async def elenco(db, stato=None):
    q = {"criticita_azienda.0": {"$exists": True}}
    docs = await db.leads.find(q, {"_id": 0}).sort("created_at", -1).to_list(500)
    cards = [_card(d) for d in docs]
    if stato:
        cards = [c for c in cards if (c["verifica"] or {}).get("stato") == stato]
    conteggi = {s: 0 for s in STATI}
    for d in docs:
        conteggi[((d.get("verifica_azienda") or iniziale(d) or {}).get("stato") or "aperta")] += 1
    return {"items": cards, "conteggi": conteggi}


def applica(lead, payload, user, consulente):
    v = dict(lead.get("verifica_azienda") or iniziale(lead) or {})
    actions = []
    if payload.assegnato_a is not None:
        if payload.assegnato_a == "":
            v.update({"assegnato_a": None, "assegnato_nome": None})
            actions.append("Verifica azienda: assegnazione rimossa")
        else:
            v.update({"assegnato_a": consulente["email"], "assegnato_nome": consulente.get("name") or consulente["email"]})
            if v.get("stato") == "aperta":
                v["stato"] = "in_verifica"
            actions.append(f"Verifica azienda assegnata a {v['assegnato_nome']}")
    if payload.note is not None:
        v["note"] = payload.note.strip()[:2000]
    stage = None
    if payload.stato:
        v["stato"] = payload.stato
        if payload.stato in ("fattibile", "non_fattibile"):
            v.update({"decisa_da": user.get("name") or user["email"], "decisa_il": now_iso()})
            stage = R.STAGE_NUOVO if payload.stato == "fattibile" else R.STAGE_KO
            actions.append(f"Verifica azienda: {STATO_LABELS[payload.stato]} (decisa da {v['decisa_da']})")
        else:
            actions.append(f"Verifica azienda: {STATO_LABELS[payload.stato]}")
    v["updated_at"] = now_iso()
    return v, stage, actions
