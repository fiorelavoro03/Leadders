"""Simulatore in-process: clienti virtuali realistici parlano con il chatbot reale (stessi endpoint) e popolano il CRM."""
import asyncio
import random
import re
import time
import httpx

SOURCE = "simulazione"
STATE = {"running": False, "totale": 0, "completate": 0, "errori": 0, "avviato": None, "fine": None, "ultimo": None}

NOMI = ["Marco", "Luca", "Giuseppe", "Antonio", "Francesco", "Salvatore", "Andrea", "Giovanni", "Roberto", "Paolo", "Maria", "Anna", "Giulia", "Francesca", "Laura", "Rosa", "Angela", "Teresa", "Carmela", "Elena"]
COGNOMI = ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco", "Bruno", "Gallo", "Conti", "De Luca", "Costa", "Giordano", "Mancini", "Rizzo", "Lombardi", "Moretti"]
PROV = ["Roma", "Milano", "Napoli", "Torino", "Palermo", "Bari", "Catania", "Bologna", "Firenze", "Salerno", "Caserta", "Lecce"]
AZIENDE = ["Poste Italiane", "Leonardo SpA", "Fincantieri", "Stellantis Pomigliano", "Esselunga", "Conad Centro Nord", "Pizzeria Da Mimmo", "Autofficina Russo", "Studio Bianchi Srl", "Edil Costruzioni Srl", "Barilla", "Ferrero", "Enel", "Trenitalia", "Amazon Logistica", "Bar Centrale", "Panificio Esposito", "Metalmeccanica Conti Srl", "Hotel Miramare", "Supermercato Rizzo"]
ENTI = ["Ministero dell'Interno", "Comune di Roma", "ASL Napoli 1", "Polizia di Stato", "Esercito Italiano", "Guardia di Finanza", "Regione Lombardia", "Agenzia delle Entrate", "Istituto Comprensivo Manzoni", "INPS"]
FONDI = ["Cometa", "Fonchim", "Previndai", "Fon.Te", "Alifond"]


def persona():
    cat = random.choices(["privato", "pensionato", "pubblico", "militare"], [50, 25, 15, 10])[0]
    nome = f"{random.choice(NOMI)} {random.choice(COGNOMI)}"
    eta = {"privato": random.randint(24, 62), "pensionato": random.choices([random.randint(60, 74), random.randint(76, 82)], [88, 12])[0], "pubblico": random.randint(28, 64), "militare": random.randint(25, 55)}[cat]
    datore = random.choice(AZIENDE) if cat == "privato" else random.choice(ENTI) if cat != "pensionato" else "ex " + random.choice(AZIENDE + ENTI)
    return {
        "cat": cat, "nome": nome, "eta": eta, "tel": "3" + "".join(random.choice("0123456789") for _ in range(9)),
        "email": re.sub(r"[^a-z.]", "", nome.lower().replace(" ", ".")) + str(random.randint(1, 99)) + "@example.com",
        "nascita": f"{random.randint(1, 28):02d}/{random.randint(1, 12):02d}/{2026 - eta} a {random.choice(PROV)}",
        "motivo": random.choice(["Liquidità extra", "Estinguere debiti", "Casa / ristrutturazione", "Spesa urgente"]),
        "importo": random.choice(["5-10 mila", "10-15 mila", "15-20 mila", "20-30 mila", "30-50 mila"]),
        "indeterminato": random.random() < 0.85, "azienda": datore,
        "dipendenti": random.choice(["Meno di 16", "16-50", "50-200", "Oltre 200"]),
        "orario": random.choice(["Full Time", "Full Time", "Part Time"]),
        "stipendio": random.choice(["700-1.000", "1.000-1.500", "1.000-1.500", "1.500-2.000", "Oltre 2.000"]),
        "mansione": random.choice(["Operaio", "Impiegato", "Commesso / Addetto vendita", "Quadro / Dirigente", "Insegnante", "Sanitario", "Militare / Agente"]),
        "assunzione": random.choice(["1-3 anni fa", "3-10 anni fa", "Oltre 10 anni fa", "Meno di 1 anno fa"]),
        "tfr": random.choice(["In azienda", "In azienda", "In un fondo", "Non so"]), "fondo": random.choice(FONDI),
        "n_fin": random.choice(["Nessuno", "Nessuno", "Uno", "Uno", "Due"]),
        "tipo_fin": random.choice(["Cessione del quinto", "Prestito personale", "Delega", "Non so"]),
        "durata": random.choice(["60 mesi", "84 mesi", "120 mesi", "48 mesi"]), "rata": random.choice(["Meno di 150", "150-250", "250-350"]),
        "delega": random.choice(["Sì", "No", "Non so"]), "nucleo": random.choice(["Solo il mio", "Fino a 2.000", "2.000-3.000", "3.000-4.500"]),
        "invalidita": random.choice(["No", "No", "No", "Sì, sotto il 46%", "Sì, 46-66%"]),
        "crif": random.choice(["Nessuna", "Nessuna", "Ritardi", "Disguidi", "Bocciature recenti", "Non so"]),
        "ente": random.choice(["INPS", "Ex-INPDAP", "Altra cassa"]), "pensione_anni": random.choice(["Meno di 5", "5-10", "10-20", "Oltre 20"]),
        "consenso": random.random() < 0.93,
    }


def pick(options, *prefs):
    for pr in prefs:
        for o in options:
            if o.lower().startswith(pr.lower()[:6]):
                return o
    return random.choice(options)


def answer(p, msg, options):
    m = msg.lower()
    if "[fine_intervista]" in m:
        return None
    if options:
        if any("acconsento" in o.lower() for o in options):
            return pick(options, "Sì, acconsento") if p["consenso"] else "No"
        if any(o.lower().startswith("dipendente privato") for o in options):
            return {"privato": "Dipendente privato", "pensionato": "Pensionato", "pubblico": "Statale / Pubblico", "militare": "Militare / Forze dell'ordine"}[p["cat"]]
        if "liquidità" in m and any("extra" in o.lower() for o in options):
            return pick(options, p["motivo"])
        if any("mila" in o.lower() for o in options):
            return pick(options, p["importo"])
        if any(o.lower().startswith(("700", "1.000", "meno di 700")) for o in options):
            return pick(options, p["stipendio"])
        if any("full time" in o.lower() for o in options):
            return pick(options, p["orario"])
        if any(o.lower().startswith(("meno di 16", "16-50")) for o in options):
            return pick(options, p["dipendenti"])
        if any("anni fa" in o.lower() for o in options):
            return pick(options, p["assunzione"])
        if any("in azienda" in o.lower() for o in options):
            return pick(options, p["tfr"])
        if any(o.lower() in ("nessuno", "uno", "due", "tre o più") for o in options):
            return pick(options, p["n_fin"])
        if any("cessione del quinto" in o.lower() for o in options) and any("prestito" in o.lower() or "non so" in o.lower() for o in options):
            return pick(options, p["tipo_fin"])
        if any("mesi" in o.lower() for o in options):
            return pick(options, p["durata"])
        if any(o.lower().startswith(("meno di 150", "150-250")) for o in options):
            return pick(options, p["rata"])
        if any(o.lower() in ("banca", "finanziaria") for o in options):
            return random.choice(["Banca", "Finanziaria"])
        if any(o.lower().startswith(("inps", "ex-inpdap")) for o in options):
            return pick(options, p["ente"])
        if any("solo il mio" in o.lower() for o in options):
            return pick(options, p["nucleo"])
        if any("46" in o for o in options):
            return pick(options, p["invalidita"])
        if any(o.lower().startswith(("nessuna", "ritardi", "pignoramenti")) for o in options):
            return pick(options, p["crif"])
        if any(o.lower().startswith(("operaio", "impiegato", "insegnante")) for o in options):
            return pick(options, p["mansione"], "Impiegato")
        if any(o.lower().startswith(("meno di 5", "5-10", "10-20")) for o in options) and "pension" in m:
            return pick(options, p["pensione_anni"])
        if "delega" in m and any(o == "Sì" for o in options):
            return pick(options, p["delega"])
        if "indeterminato" in m and any(o == "Sì" for o in options):
            return "Sì" if p["indeterminato"] else "No"
        if "istanza" in m or "prelevato" in m or "rinnovabile" in m:
            return random.choice([o for o in options if o != "Non so"] or options)
        return random.choice(options)
    if "nome e cognome" in m or "come ti chiami" in m or ("nome" in m and "cognome" in m):
        return p["nome"]
    if re.search(r"\betà\b", m) or "anni compiuti" in m or "quanti anni" in m:
        return str(p["eta"])
    if "fondo" in m and "nome" in m:
        return p["fondo"]
    if re.search(r"\b(azienda|ente|amministrazione|ragione sociale|società|datore)\b", m) and re.search(r"\b(nome|quale|dove|chiama)\b", m):
        return p["azienda"]
    if "inizi" in m or "mese" in m or ("quando" in m and "finanziamento" in m):
        return f"{random.randint(1, 12):02d}/{random.randint(2018, 2025)}"
    if "nascita" in m or "nato" in m or "nata" in m:
        return p["nascita"]
    if "telefono" in m or "email" in m or "contatt" in m:
        return f"{p['nome']}, {p['tel']}, {p['email']}"
    if "importo" in m:
        return p["importo"]
    return "Non so"


async def _one(client, sem):
    async with sem:
        p = persona()
        ip = f"{random.randint(2, 220)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        h = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Simulatore/1.0",
             "X-Forwarded-For": f"{ip}, 10.0.0.1, 10.0.0.2", "CF-Connecting-IP": ip, "Content-Type": "application/json"}
        try:
            r = await client.post("/api/chat/start", json={"source": SOURCE, "website": ""}, headers=h)
            r.raise_for_status()
            d = r.json()
            sid, msg, opts = d["session_id"], d["message"], d.get("options", [])
            for _ in range(45):
                a = answer(p, msg, opts)
                if a is None:
                    break
                await asyncio.sleep(1.6)
                r = await client.post("/api/chat/message", json={"session_id": sid, "text": a}, headers=h)
                for _retry in range(4):
                    if r.status_code not in (429, 503):
                        break
                    await asyncio.sleep(5)
                    r = await client.post("/api/chat/message", json={"session_id": sid, "text": a}, headers=h)
                r.raise_for_status()
                d = r.json()
                msg, opts = d.get("message", ""), d.get("options", [])
                if d.get("completed"):
                    STATE["completate"] += 1
                    STATE["ultimo"] = f"{p['nome']} ({p['cat']}) → {(d.get('result') or {}).get('esito_titolo', '')}"
                    return
            STATE["errori"] += 1
            STATE["ultimo"] = f"{p['nome']}: intervista non conclusa entro 45 turni"
        except Exception as e:
            STATE["errori"] += 1
            STATE["ultimo"] = f"errore: {type(e).__name__}"


_TASKS = set()


def avvia(app, n):
    t = asyncio.create_task(run(app, n))
    _TASKS.add(t)
    t.add_done_callback(_TASKS.discard)
    return t


async def run(app, n, conc=4):
    STATE.update({"running": True, "totale": n, "completate": 0, "errori": 0, "avviato": time.time(), "fine": None, "ultimo": None})
    sem = asyncio.Semaphore(conc)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://sim.local", timeout=120) as client:
            await asyncio.gather(*(_one(client, sem) for _ in range(n)))
    finally:
        STATE.update({"running": False, "fine": time.time()})
