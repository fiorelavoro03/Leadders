# Manual (not pytest-collected): one full /prestito interview → lead with source=acchiappo. Costs LLM calls; run sparingly.
import os, re, requests
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"

RULES = [
    (r"consenso|acconsent|privacy|gdpr", "Sì, acconsento"),
    (r"nome e cognome|come ti chiami|tuo nome", "Mario TEST_Acchiappo"),
    (r"telefono|cellulare|numero", "3331234567"),
    (r"e-?mail", "test_acchiappo@example.com"),
    (r"anni hai|età|quanti anni", "45"),
    (r"stipendio|netto|pensione mensile", "1800 euro full time"),
    (r"ente|amministrazione|azienda|datore", "Ministero dell'Istruzione"),
    (r"anzianit|da quanto|assunto", "Dal 2010"),
    (r"provincia|città|dove vivi|residen", "Milano"),
    (r"importo|quanto ti serv", "15-20 mila"),
    (r"finanziament|prestit|cessione.*corso|delega", "No"),
    (r"segnalaz|crif|protest|pignor", "No"),
    (r"indeterminato|contratto", "Sì, indeterminato"),
    (r"categoria|situazione lavorativa", "Statale / Pubblico"),
]


def answer(msg, opts):
    last = msg.strip().split("\n")[-1].lower() if msg else ""
    for pat, a in RULES:
        if re.search(pat, last):
            if opts and not re.search(r"telefono|nome|e-?mail|anni|ente|amministrazione", last):
                for o in opts:
                    if o.lower()[:4] in a.lower():
                        return o
            return a
    return opts[0] if opts else "Sì"


st = requests.post(f"{API}/chat/start", json={"source": "acchiappo"}).json()
sid, msg, opts = st["session_id"], st["message"], st["options"]
for i in range(30):
    a = answer(msg, opts)
    r = requests.post(f"{API}/chat/message", json={"session_id": sid, "text": a}, timeout=120).json()
    print(f"[{i}] U: {a}\n    A: {r.get('message','')[:200]!r} OPTS={r.get('options')}")
    if "Leadders" in (r.get("message") or ""):
        print("!!! LEADDERS MENTIONED")
    msg, opts = r.get("message", ""), r.get("options") or []
    if r.get("completed"):
        res = r.get("result") or {}
        print("COMPLETED lead id:", res.get("id"), "source:", res.get("source"), "esito:", res.get("esito_algoritmo"))
        break
