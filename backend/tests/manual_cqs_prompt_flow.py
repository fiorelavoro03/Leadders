# Manual LLM driver: verifies SYSTEM_PROMPT question flow (privato / pensionato / off-topic). Costly: run on demand.
import os, sys, json, time, re, requests
sys.path.insert(0, os.path.dirname(__file__))
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE}/api"
H = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) TestAgent", "Content-Type": "application/json"}

PRIV = {"Liquidità extra": 1, "15-20 mila": 1, "Dipendente privato": 1, "Oltre 200": 1, "Full Time": 1, "1.500-2.000": 1,
        "Impiegato": 1, "Oltre 10 anni fa": 1, "In azienda": 1, "Uno": 1, "Cessione del quinto": 1, "120 mesi": 1,
        "250-350": 1, "Finanziaria": 1, "2.000-3.000": 1, "Nessuna": 1, "Sì, acconsento": 1}
PENS = {"Liquidità extra": 1, "10-15 mila": 1, "Pensionato": 1, "1.000-1.500": 1, "INPS": 1, "Nessuno": 1,
        "Solo il mio": 1, "Nessuna": 1, "Sì, acconsento": 1}


def answer(msg, opts, path):
    q = msg.lower()
    pref = PRIV if path == "privato" else PENS
    for o in opts:
        if o in pref:
            return o
    if opts:
        if "invalid" in q and "No" in opts:
            return "No"
        if "rinnov" in q:
            return "No"
        if "delega" in q or "indeterminato" in q:
            return "Sì"
        return "No" if "No" in opts else opts[0]
    if "consens" in q:
        return "Sì, acconsento"
    if "telefono" in q or "email" in q or "cellulare" in q:
        return "Mario Rossi, 3331234567, mario.rossi@example.com" if path == "privato" else "3331234568, test.pensionato@example.com"
    if "nascita" in q or "nato" in q:
        return "12/05/1955, Roma"
    if "nome e cognome" in q or "come ti chiami" in q:
        return "Test Pensionato"
    if "età" in q or "anni hai" in q or "quanti anni" in q:
        return "45" if path == "privato" else "70"
    if "azienda" in q or "ragione sociale" in q or "datore" in q:
        return "Poste Italiane"
    if "inizi" in q or "mese" in q or "quando" in q:
        return "03/2021"
    return "Non so"


def run(path, max_turns=40, offtopic_at=None, stop_after=None, resume=None):
    s = requests.Session(); s.headers.update(H)
    if resume:  # resume=(sid, last_message, options)
        sid = resume[0]; d = {"message": resume[1], "options": resume[2]}
    else:
        r = s.post(f"{API}/chat/start", json={})
        assert r.status_code == 200, r.text
        d = r.json(); sid = d["session_id"]
    log = [{"role": "assistant", "message": d["message"], "options": d.get("options")}]
    msg, opts = d["message"], d.get("options") or []
    for turn in range(1, max_turns + 1):
        a = "Mi fate anche un prestito personale o una carta?" if offtopic_at == turn else answer(msg, opts, path)
        time.sleep(2.2)
        r = s.post(f"{API}/chat/message", json={"session_id": sid, "text": a}, timeout=180)
        if r.status_code != 200:
            log.append({"role": "error", "status": r.status_code, "text": r.text}); break
        d = r.json()
        msg, opts = d["message"], d.get("options") or []
        log.append({"role": "user", "message": a})
        log.append({"role": "assistant", "message": msg, "options": opts, "completed": d.get("completed"),
                    "lead_id": (d.get("result") or {}).get("id")})
        print(f"U: {a}\nA: {msg}  OPTS={opts}  qmarks={msg.count('?')}\n", flush=True)
        if d.get("completed") or (stop_after and turn >= stop_after):
            break
    return {"session_id": sid, "log": log}


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "privato":
        out = run("privato")
    elif which == "pensionato":
        out = run("pensionato")
    elif which == "resume":
        out = run("privato", resume=(sys.argv[2], sys.argv[3], sys.argv[4].split("|")))
    else:
        out = run("privato", offtopic_at=3, stop_after=4)
    json.dump(out, open(f"/tmp/conv_{which}.json", "w"), ensure_ascii=False, indent=1)
