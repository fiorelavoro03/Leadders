"""Impostazioni modificabili di sito e chatbot (collezione `settings`)."""
import scoring

DEFAULTS = {
    "landing": {
        "badge": "La legalità come infrastruttura",
        "titolo": "Scopri in",
        "titolo_evidenziato": "60 secondi",
        "titolo_coda": "se puoi accedere alla cessione del quinto",
        "sottotitolo": "Valutazione algoritmica trasparente, consenso esplicito e tutela garantita. "
                       "Nessuna intermediazione opaca: solo un percorso chiaro verso un consulente iscritto OAM.",
        "cta": "Inizia la verifica gratuita",
        "cta_nota": "Gratis · Senza impegno · GDPR compliant",
        "chat_titolo": "Parla con il nostro assistente",
        "chat_sottotitolo": "Niente moduli freddi: un assistente intelligente ti guida con poche domande e calcola in "
                            "tempo reale la tua fattibilità, inclusi rinnovi ed estensioni dei finanziamenti in corso.",
        "visione_titolo": "Non vendiamo lead. Costruiamo il primo sistema creditizio regolamentato d'Europa.",
        "footer_testo": "Il servizio si limita alla trasmissione dei dati a partner finanziari autorizzati e non "
                        "costituisce erogazione diretta di credito. Dati trattati ai sensi del GDPR UE 2016/679.",
        "contatto_email": "",
        "contatto_telefono": "",
    },
    "chatbot": {
        "nome_assistente": "Assistente Leadders",
        "saluto": "Ciao, benvenuto in Leadders. Sono il tuo assistente per la cessione del quinto: "
                  "in 2 minuti verifico se puoi accedere alla liquidità, senza impegno. "
                  "Partiamo: **a cosa ti servirebbe la liquidità?**\n"
                  "[OPZIONI] Liquidità extra | Estinguere debiti | Casa / ristrutturazione | Spesa urgente | Altro",
        "istruzioni_extra": "",
        "tono": "professionale, empatico e rassicurante",
        "max_frasi": 4,
    },
    "soglie": {
        "netto_minimo": scoring.NETTO_MINIMO,
        "minimo_vitale": scoring.MINIMO_VITALE,
        "quinto_ratio": scoring.QUINTO_RATIO,
        "rata_minima": scoring.RATA_MINIMA,
    },
    "notifiche": {
        "email_consulente": "",
        "telefono_consulente": "",
        "sms_consulente": False,
        "notifica_cliente": True,
        "sms_cliente": False,
        "email_nuovo_lead": True,
        "whatsapp_cliente": False,
        "twilio_whatsapp_from": "",
        "nome_consulente": "",
        "fascia_richiamo": "entro 24 ore lavorative",
        "twilio_sid": "",
        "twilio_token": "",
        "twilio_from": "",
    },
    "acchiappo": {
        "nome_brand": "QuintoSubito",
        "badge": "Verifica gratuita in 2 minuti",
        "titolo": "Fino a 75.000 € con la cessione del quinto.",
        "titolo_evidenziato": "Scopri subito se puoi averli.",
        "sottotitolo": "Dipendente, pensionato o statale? Rispondi a poche domande e ricevi subito una risposta chiara, "
                       "senza impegno e senza moduli infiniti.",
        "cta": "Verifica ora, è gratis",
        "cta_nota": "Nessun impegno · Risposta immediata · Dati protetti",
        "punti": "Anche con altri finanziamenti in corso|Anche con segnalazioni CRIF|Rata trattenuta in busta paga o pensione|Consulente dedicato ti richiama",
        "chat_titolo": "Rispondi e scopri la tua fattibilità",
        "chat_sottotitolo": "Bastano pochi tocchi: scegli le risposte rapide, pensiamo noi al resto.",
        "footer_testo": "Servizio di raccolta richieste per conto di intermediari autorizzati e iscritti OAM. Non costituisce "
                        "erogazione diretta di credito. Dati trattati ai sensi del GDPR UE 2016/679.",
        "contatto_telefono": "",
        "dominio": "",
    },
    "limiti": {
        "max_sessioni_ip_giorno": 40,
        "max_sessioni_giorno": 500,
        "max_messaggi_sessione": 45,
        "max_messaggi_giorno": 3000,
    },
    "recensioni": {
        "attive": True,
        "lista": [
            {"nome": "Marco R.", "ruolo": "Dipendente pubblico · Roma", "stelle": 5, "testo": "In due minuti sapevo già se potevo fare la cessione. Il consulente mi ha richiamato il giorno dopo con la pratica praticamente pronta."},
            {"nome": "Giulia T.", "ruolo": "Infermiera · Torino", "stelle": 5, "testo": "Nessun modulo infinito, solo domande rapide dal telefono. Trasparente su rata e durata, finalmente qualcuno che spiega."},
            {"nome": "Antonio P.", "ruolo": "Pensionato INPS · Bari", "stelle": 5, "testo": "Avevo paura delle solite telefonate. Qui ho scelto io quando farmi chiamare e il consulente era iscritto OAM, verificabile."},
            {"nome": "Sara L.", "ruolo": "Dipendente privato · Milano", "stelle": 4, "testo": "Il simulatore mi ha dato subito un'idea della rata. L'esito reale è arrivato in chat e poi via WhatsApp con i dettagli."},
            {"nome": "Davide M.", "ruolo": "Militare · Napoli", "stelle": 5, "testo": "Rinnovo della cessione gestito senza stress. Mi hanno detto subito se era fattibile e con che tempi."},
        ],
    },
    "webhook": {"attivo": False, "url": "", "secret": ""},
    "recupero": {
        "attivo": False, "minuti_attesa": 15, "canale": "whatsapp", "link": "https://leadders.it",
        "messaggio": "Ciao {nome}, sono il team Leadders: la tua verifica per la cessione del quinto è rimasta a metà. "
                     "Riprendila in 60 secondi da qui: {link} oppure rispondi a questo messaggio e ti richiamiamo noi.",
    },
    "tracking": {
        "meta_pixel_id": "", "meta_capi_token": "",
        "ga4_measurement_id": "", "ga4_api_secret": "",
        "tiktok_pixel_id": "", "tiktok_access_token": "",
    },
    "integrazioni": {
        "openapi_token": "",
        "openapi_base_url": "https://imprese.openapi.it",
        "tavily_api_key": "",
    },
}

SECRET_FIELDS = {"notifiche": ("twilio_token", "twilio_sid"), "integrazioni": ("openapi_token", "tavily_api_key"),
                 "webhook": ("secret",), "tracking": ("meta_capi_token", "ga4_api_secret", "tiktok_access_token")}
MASK = "••••••••"


def mask(settings):
    out = {s: dict(v) for s, v in settings.items()}
    for section, keys in SECRET_FIELDS.items():
        for k in keys:
            v = out[section].get(k) or ""
            out[section][k] = (MASK + v[-4:]) if v else ""
    return out


def _unmask(payload, current):
    for section, keys in SECRET_FIELDS.items():
        sec = payload.get(section) or {}
        for k in keys:
            if k in sec and str(sec[k]).startswith(MASK):
                sec[k] = current[section].get(k, "")
    return payload

_cache = None


def merge(doc):
    out = {}
    for section, defaults in DEFAULTS.items():
        out[section] = {**defaults, **((doc or {}).get(section) or {})}
    return out


def apply_soglie(soglie):
    scoring.NETTO_MINIMO = float(soglie.get("netto_minimo", scoring.NETTO_MINIMO))
    scoring.MINIMO_VITALE = float(soglie.get("minimo_vitale", scoring.MINIMO_VITALE))
    scoring.QUINTO_RATIO = float(soglie.get("quinto_ratio", scoring.QUINTO_RATIO))
    scoring.RATA_MINIMA = float(soglie.get("rata_minima", scoring.RATA_MINIMA))


async def load(db):
    global _cache
    doc = await db.settings.find_one({"key": "site"}, {"_id": 0})
    _cache = merge(doc)
    apply_soglie(_cache["soglie"])
    return _cache


async def get(db):
    return _cache if _cache is not None else await load(db)


async def save(db, payload, updated_by):
    current = await get(db)
    payload = _unmask(payload, current)
    if "lista" in (payload.get("recensioni") or {}):
        lista = payload["recensioni"]["lista"]
        if not isinstance(lista, list) or len(lista) > 30:
            raise ValueError("Massimo 30 recensioni")
        payload["recensioni"]["lista"] = [{
            "nome": str(r.get("nome", ""))[:60], "ruolo": str(r.get("ruolo", ""))[:80],
            "stelle": min(5, max(1, int(r.get("stelle") or 5))), "testo": str(r.get("testo", ""))[:400],
        } for r in lista if isinstance(r, dict)]
    base = ((payload.get("integrazioni") or {}).get("openapi_base_url") or "").strip()
    if base:
        import company_data
        company_data._safe_base({"openapi_base_url": base})
    wh = ((payload.get("webhook") or {}).get("url") or "").strip()
    if wh:
        import company_data
        company_data._safe_base({"openapi_base_url": wh})
    new = merge({s: {**current[s], **(payload.get(s) or {})} for s in DEFAULTS})
    from datetime import datetime, timezone
    await db.settings.update_one(
        {"key": "site"},
        {"$set": {**new, "key": "site", "updated_at": datetime.now(timezone.utc).isoformat(), "updated_by": updated_by}},
        upsert=True,
    )
    return await load(db)


def public_view(settings):
    cb = settings["chatbot"]
    n = settings["notifiche"]
    rec = settings["recensioni"]
    tr = settings["tracking"]
    return {"landing": settings["landing"], "acchiappo": settings["acchiappo"],
            "tracking": {"meta_pixel_id": tr.get("meta_pixel_id", ""), "ga4_measurement_id": tr.get("ga4_measurement_id", ""), "tiktok_pixel_id": tr.get("tiktok_pixel_id", "")},
            "recensioni": [r for r in rec.get("lista", []) if r.get("testo")] if rec.get("attive", True) else [],
            "chatbot": {"nome_assistente": cb["nome_assistente"]},
            "whatsapp": {"telefono": n.get("telefono_consulente", ""), "nome_consulente": n.get("nome_consulente", ""),
                         "fascia_richiamo": n.get("fascia_richiamo", "")}}
