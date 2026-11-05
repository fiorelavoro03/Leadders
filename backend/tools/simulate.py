"""Simulatore: 100 clienti virtuali realistici parlano con il chatbot reale e popolano il CRM (source=simulazione).
Uso: python tools/simulate.py [N] [concorrenza]
"""
import asyncio, random, re, sys, json, time, os
import httpx

API = os.environ.get("SIM_API", "http://localhost:8001/api")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
CONC = int(sys.argv[2]) if len(sys.argv) > 2 else 5
random.seed(int(time.time()))

NOMI = ["Marco", "Luca", "Giuseppe", "Antonio", "Francesco", "Salvatore", "Andrea", "Giovanni", "Roberto", "Paolo", "Maria", "Anna", "Giulia", "Francesca", "Laura", "Rosa", "Angela", "Teresa", "Carmela", "Elena"]
COGNOMI = ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco", "Bruno", "Gallo", "Conti", "De Luca", "Costa", "Giordano", "Mancini", "Rizzo", "Lombardi", "Moretti"]
PROV = ["Roma", "Milano", "Napoli", "Torino", "Palermo", "Bari", "Catania", "Bologna", "Firenze", "Salerno", "Caserta", "Lecce"]
AZIENDE = ["Poste Italiane", "Leonardo SpA", "Fincantieri", "Stellantis Pomigliano", "Esselunga", "Conad Centro Nord", "Pizzeria Da Mimmo", "Autofficina Russo", "Studio Bianchi Srl", "Edil Costruzioni Srl", "Barilla", "Ferrero", "Enel", "Trenitalia", "Amazon Logistica", "Bar Centrale", "Panificio Esposito", "Metalmeccanica Conti Srl", "Hotel Miramare", "Supermercato Rizzo"]
ENTI = ["Ministero dell'Interno", "Comune di Roma", "ASL Napoli 1", "Polizia di Stato", "Esercito Italiano", "Guardia di Finanza", "Regione Lombardia", "Agenzia delle Entrate", "Istituto Comprensivo Manzoni", "INPS"]
FONDI = ["Cometa", "Fonchim", "Previndai", "Fon.Te", "Alifond"]


def persona():
    cat = random.choices(["privato", "pensionato", "pubblico", "militare"], [50, 25, 15, 10])[0]
    nome = f"{random.choice(NOMI)} {random.choice(COGNOMI)}"
    eta = {"privato": random.randint(24, 62), "pensionato": random.randint(60, 82), "pubblico": random.randint(28, 64), "militare": random.randint(25, 55)}[cat]
    p = {
        "cat": cat, "nome": nome, "eta": eta, "tel": "3" + "".join(random.choice("0123456789") for _ in range(9)),
        "email": re.sub(r"[^a-z.]", "", nome.lower().replace(" ", ".")) + str(random.randint(1, 99)) + "@example.com",
        "nascita": f"{random.randint(1, 28):02d}/{random.randint(1, 12):02d}/{2026 - eta} a {random.choice(PROV)}",
        "motivo": random.choice(["Liquidità extra", "Estinguere debiti", "Casa / ristrutturazione", "Spesa urgente"]),
        "importo": random.choice(["5-10 mila", "10-15 mila", "15-20 mila", "20-30 mila", "30-50 mila"]),
        "indeterminato": random.random() < 0.85, "azienda": random.choice(AZIENDE if cat == "privato" else ENTI),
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
    return p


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
    # domande aperte
    if "età" in m or "anni compiuti" in m or "quanti anni" in m:
        return str(p["eta"])
    if "fondo" in m and "nome" in m:
        return p["fondo"]
    if ("azienda" in m or "ente" in m or "amministrazione" in m or "ragione sociale" in m) and ("nome" in m or "quale" in m or "dove" in m):
        return p["azienda"]
    if "inizi" in m or "mese" in m or "quando" in m and "finanziamento" in m:
        return f"{random.randint(1, 12):02d}/{random.randint(2018, 2025)}"
    if "nascita" in m or "nato" in m or "nata" in m:
        return p["nascita"]
    if "telefono" in m or "email" in m or "contatt" in m:
        if p["cat"] == "pensionato":
            return f"{p['tel']}, {p['email']}"
        return f"{p['nome']}, {p['tel']}, {p['email']}"
    if "nome e cognome" in m or "come ti chiami" in m:
        return p["nome"]
    if "importo" in m:
        return p["importo"]
    return "Non so"


async def run_one(client, idx, sem, out):
    async with sem:
        p = persona()
        ip = f"{random.randint(2, 220)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        h = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Simulatore/1.0",
             "X-Forwarded-For": f"{ip}, 10.0.0.1, 10.0.0.2", "Content-Type": "application/json"}
        log = {"idx": idx, "persona": p, "turni": [], "esito": None, "errore": None}
        try:
            r = await client.post(f"{API}/chat/start", json={"source": "simulazione", "website": ""}, headers=h)
            r.raise_for_status()
            d = r.json()
            sid, msg, opts = d["session_id"], d["message"], d.get("options", [])
            for _ in range(40):
                a = answer(p, msg, opts)
                if a is None:
                    break
                log["turni"].append({"bot": msg[:300], "opzioni": opts, "cliente": a})
                await asyncio.sleep(1.6)
                r = await client.post(f"{API}/chat/message", json={"session_id": sid, "text": a}, headers=h)
                for _retry in range(4):
                    if r.status_code != 429:
                        break
                    await asyncio.sleep(4)
                    r = await client.post(f"{API}/chat/message", json={"session_id": sid, "text": a}, headers=h)
                r.raise_for_status()
                d = r.json()
                msg, opts = d.get("message", ""), d.get("options", [])
                if d.get("completed"):
                    res = d.get("result") or {}
                    log["esito"] = {"esito": res.get("esito_algoritmo"), "titolo": res.get("esito_titolo"), "stage": res.get("pipeline_stage"),
                                    "tier": res.get("tier"), "turni": len(log["turni"]), "lead_id": d.get("lead_id")}
                    break
            if not log["esito"]:
                log["errore"] = "non completata"
        except Exception as e:
            log["errore"] = f"{type(e).__name__}: {str(e)[:200]}"
        out.append(log)
        e = log["esito"] or {}
        print(f"[{idx:3d}] {p['cat']:10s} {p['nome']:22s} eta {p['eta']:2d} → {e.get('esito') or log['errore']} | {e.get('stage','')} | {e.get('tier','')} | {e.get('turni','')} turni", flush=True)


async def main():
    sem = asyncio.Semaphore(CONC)
    out = []
    async with httpx.AsyncClient(timeout=90) as client:
        await asyncio.gather(*(run_one(client, i + 1, sem, out) for i in range(N)))
    os.makedirs("/app/memory/simulazioni", exist_ok=True)
    path = f"/app/memory/simulazioni/run_{time.strftime('%Y%m%d_%H%M')}.json"
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    ok = [o for o in out if o["esito"]]
    print(f"\nCompletate {len(ok)}/{N}. Report: {path}")
    from collections import Counter
    print("Esiti:", Counter(o["esito"]["esito"] for o in ok))
    print("Stage:", Counter(o["esito"]["stage"] for o in ok))
    print("Tier:", Counter(o["esito"]["tier"] for o in ok))
    if ok:
        print("Turni medi:", round(sum(o["esito"]["turni"] for o in ok) / len(ok), 1))
    print("Errori:", Counter(o["errore"] for o in out if o["errore"]))


asyncio.run(main())
