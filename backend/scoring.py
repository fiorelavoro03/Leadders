"""Motore di qualificazione algoritmica Leadders (Cessione del Quinto).
Regole deterministiche basate sul documento operativo del consulente.
"""
from __future__ import annotations

# ---- Parametri e soglie ----
NETTO_MINIMO = 700.00
MINIMO_VITALE = 611.87
QUINTO_RATIO = 0.20
RATA_MINIMA = 50.00

NETTO_MID = {
    "<700": 500,
    "700-1000": 850,
    "1001-1500": 1250,
    "1501-2000": 1750,
    ">2000": 2200,
}
IMPORTO_MID = {
    "5-15k": 10000,
    "15-30k": 22500,
    "30-50k": 40000,
    ">50k": 60000,
}

# ---- Score categoriale 0-10 ----
def _categorical_score(data: dict):
    cat = data.get("categoria")
    sub = data.get("sotto_categoria")
    az = data.get("azienda") or {}

    if cat == "militare":
        return 10, "Militare / Forze dell'Ordine", "Fast track - contatto entro 2h"
    if cat == "pubblico":
        if sub == "ministero":
            return 10, "Ministeriale / Amm. Centrale", "Fast track - contatto entro 2h"
        if sub in ("universita", "scuola"):
            return 8, "Pubblico - Università/Scuola", "Contatto entro 24h"
        return 9, "Pubblico - Sanità/Ente locale", "Contatto entro 4h"
    if cat == "para-pubblico":
        return 7, "Para-pubblico (Poste/Ferrovie)", "Contatto entro 24h"
    if cat == "pensionato":
        return 9, "Pensionato INPS / ex-INPDAP", "Contatto entro 4h"
    if cat == "privato":
        area = az.get("area", "nord")
        dip = az.get("dipendenti", ">=15")
        forma = az.get("forma", "srl")
        if az.get("settore_edile") or forma == "cassa-edile":
            return "KO", "Cassa Edile (settore edilizio)", "KO immediato - non fattibile"
        if dip == "<5":
            return "KO", "Micro-impresa < 5 dipendenti", "KO immediato - non fattibile"
        if forma == "snc":
            return 4, "SNC (qualsiasi dimensione)", "CQS only - no Delega"
        if dip == "5-14":
            score = {"nord": 6, "centro": 5, "sud": 3}.get(area, 5)
            return score, f"Small Business 5-14 dip. ({area.title()})", "CQS only"
        # >=15
        score = {"nord": 9, "centro": 7, "sud": 5}.get(area, 7)
        azione = "Fast track - contatto 2h" if area == "nord" else (
            "Contatto entro 24h" if area == "centro" else "Valutazione manuale prioritaria")
        return score, f"Privato ≥15 dip. ({area.title()})", azione
    return 5, "Categoria non classificata", "Valutazione manuale"


# ---- Score assicurativo 0-100 ----
def _insurance_score(crit: dict):
    detrazioni = []  # (label, pct)
    hard_ko = None

    inval = crit.get("invalidita", "nessuna")
    inps = crit.get("inps", "nessuna")
    disc = crit.get("disciplinare", "nessuno")
    multe = crit.get("multe", "nessuna")
    oblio = crit.get("oblio_oncologico", False)

    if inval == "invalidita-civile-pensione":
        hard_ko = "Invalidità civile su pensione: non cedibile per legge"
    if disc == "licenziamento":
        hard_ko = "Licenziamento in corso: nessuna banca finanzia"
    if disc == "2plus" and multe == "sistematiche":
        hard_ko = "Disciplinare + multe sistematiche: copertura rifiutata"

    if oblio:
        # sblocco assicurativo: azzera detrazioni invalidità/malattia
        return 100, [("Oblio oncologico >10 anni - piena equiparazione", 0)], None

    if inval == "grave":
        detrazioni.append(("Invalidità > 67%", 60))
    elif inval == "media":
        detrazioni.append(("Invalidità 46-66% (L.68/99)", 30))
    elif inval == "lieve":
        detrazioni.append(("Invalidità < 45%", 10))

    if inps == "art151":
        detrazioni.append(("Provvedimento INPS art.151 attivo", 30))
    elif inps == "contributi":
        detrazioni.append(("Recupero contributi INPS", 40))

    if disc == "2plus":
        detrazioni.append(("2+ provvedimenti disciplinari (12m)", 50))
    elif disc == "1":
        detrazioni.append(("1 provvedimento disciplinare (12m)", 20))
    elif disc == "in-corso":
        detrazioni.append(("Procedimento disciplinare in corso", 0))

    if multe == "sistematiche":
        detrazioni.append(("Multe/trattenute sistematiche", 40))
    elif multe == "sporadiche":
        detrazioni.append(("1-2 trattenute sporadiche", 20))

    score = 100
    for _, pct in detrazioni:
        score -= pct
    score = max(0, min(100, score))
    return score, detrazioni, hard_ko


def _esito_assicurativo(score):
    if score >= 70:
        return "qualificato"
    if score >= 40:
        return "condizionato"
    if score >= 20:
        return "quasi-ko"
    return "ko"


# ---- Calcolo rata / residuo ----
def _rata(netto_fascia):
    netto = NETTO_MID.get(netto_fascia, 0)
    rata_max = round(netto * QUINTO_RATIO, 2)
    residuo = round(netto - rata_max, 2)
    residuo_ok = residuo >= MINIMO_VITALE
    return {
        "netto_stimato": netto,
        "rata_massima": rata_max,
        "residuo_netto": residuo,
        "residuo_minimo": MINIMO_VITALE,
        "residuo_ok": residuo_ok,
    }


# ---- Tag GHL-style ----
def _tags(data, cat_score, ins_score, ko):
    tags = []
    cat = data.get("categoria")
    az = data.get("azienda") or {}
    contr = data.get("contrattuale")
    fin = data.get("finanziamenti")
    crit = data.get("criticita") or {}

    if cat == "militare":
        tags.append("cat-militare")
    elif cat == "pubblico":
        tags.append("cat-pubblico")
    elif cat == "para-pubblico":
        tags.append("cat-para-pubblico")
    elif cat == "pensionato":
        tags.append("cat-pensionato")
    elif cat == "privato":
        tags.append(f"cat-priv-{az.get('area','nd')}")

    if isinstance(cat_score, int):
        if cat_score >= 8:
            tags.append("score-alto")
        elif cat_score >= 5:
            tags.append("score-medio")
        else:
            tags.append("score-basso")

    if fin == "due-piu":
        tags.append("cqs-consolidamento")
    if contr == "maternita":
        tags.append("cqs-adagio-maternita")
    elif contr == "determinato":
        tags.append("cqs-adagio-determinato")
    elif contr == "cig":
        tags.append("cqs-adagio-cig")

    inval = crit.get("invalidita")
    if inval == "lieve":
        tags.append("flag-invalidita-lieve")
    elif inval == "media":
        tags.append("flag-invalidita-media")
    elif inval == "grave":
        tags.append("flag-invalidita-grave")
    if crit.get("oblio_oncologico"):
        tags.append("flag-oblio-oncologico")
    if crit.get("disciplinare") == "1":
        tags.append("flag-disciplinare-1")
    elif crit.get("disciplinare") == "2plus":
        tags.append("flag-disciplinare-2plus")

    if ko:
        tags.append("cqs-ko")
    elif ins_score < 20:
        tags.append("flag-ko-assicurativo")
    else:
        tags.append("cqs-qualificato")

    if data.get("netto_fascia") == "<700":
        tags.append("cqs-sottosoglia")
    return tags


STAGE_NUOVO = "Nuovo Lead"
STAGE_ALTO = "Da Contattare Alto"
STAGE_STD = "Da Contattare Std"
STAGE_MANUALE = "Valutazione Manuale"
STAGE_CONSOLIDAMENTO = "Consolidamento"
STAGE_INCUBATORE = "Incubatore Ad Agio"
STAGE_KO = "Non Fattibile KO"

PIPELINE_STAGES = [
    STAGE_NUOVO, STAGE_ALTO, STAGE_STD, STAGE_MANUALE,
    "In Lavorazione", STAGE_CONSOLIDAMENTO, STAGE_INCUBATORE,
    STAGE_KO, "Referral Attivo", "B2B Pipeline",
]


def evaluate(data: dict) -> dict:
    """Esegue l'intera valutazione algoritmica e restituisce l'esito."""
    ko_reasons = []
    crit = data.get("criticita") or {}

    # 1) KO automatici parametrici
    if data.get("netto_fascia") == "<700":
        ko_reasons.append("Netto mensile < 700 € (sotto soglia minima valutabile)")
    if data.get("finanziamenti") == "tre-piu":
        ko_reasons.append("Terza battuta: massimo 2 finanziamenti attivi")

    # 2) Score categoriale
    cat_score, cat_label, cat_azione = _categorical_score(data)
    if cat_score == "KO":
        ko_reasons.append(f"Categoria non finanziabile: {cat_label}")
        cat_score_num = 0
    else:
        cat_score_num = cat_score

    # 3) Score assicurativo
    ins_score, detrazioni, hard_ko = _insurance_score(crit)
    if hard_ko:
        ko_reasons.append(hard_ko)
    esito_ass = _esito_assicurativo(ins_score)
    if ins_score < 20:
        ko_reasons.append("Score assicurativo < 20% (KO assicurativo)")

    rata = _rata(data.get("netto_fascia"))

    # 4) Esito finale algoritmo
    contr = data.get("contrattuale")
    fin = data.get("finanziamenti")
    incubatore = contr in ("determinato", "maternita", "cig")

    esito = "qualificato"
    stage = STAGE_MANUALE
    titolo = ""
    messaggio = ""

    if ko_reasons:
        esito = "ko"
        stage = STAGE_KO
    elif incubatore:
        esito = "ad-agio"
        stage = STAGE_INCUBATORE
    elif fin == "due-piu":
        esito = "consolidamento"
        stage = STAGE_CONSOLIDAMENTO
    else:
        esito = "qualificato"
        if cat_score_num >= 8 and esito_ass == "qualificato":
            stage = STAGE_ALTO
        elif cat_score_num >= 5:
            stage = STAGE_STD
        else:
            stage = STAGE_MANUALE

    tags = _tags(data, cat_score, ins_score, bool(ko_reasons))

    # messaggio esito pubblico
    if esito == "ko":
        titolo = "Al momento non possiamo procedere"
        messaggio = ("Sulla base dei dati forniti, al momento non sussistono i requisiti per la "
                     "cessione del quinto. Non ti abbandoniamo: un consulente ti ricontatterà con "
                     "alternative e ti avviseremo appena la tua situazione cambierà.")
    elif esito == "ad-agio":
        titolo = "Ci siamo quasi — sei in incubatore"
        messaggio = ("La tua posizione è potenzialmente finanziabile ma richiede il momento giusto. "
                     "Ti ricontatteremo automaticamente appena le condizioni saranno ottimali.")
    elif esito == "consolidamento":
        titolo = "Possiamo aiutarti a consolidare"
        messaggio = ("Hai già impegni attivi: possiamo valutare un consolidamento con le banche "
                     "partner per alleggerire le rate. Un consulente ti contatterà a breve.")
    else:
        titolo = "Congratulazioni, sei qualificato!"
        messaggio = ("Hai tutti i requisiti per accedere alla cessione del quinto. Un consulente "
                     "iscritto OAM ti contatterà a breve con una simulazione su misura.")

    return {
        "esito_algoritmo": esito,
        "esito_assicurativo": esito_ass,
        "score_categoriale": cat_score_num,
        "score_categoriale_label": cat_label,
        "score_categoriale_azione": cat_azione,
        "score_assicurativo": ins_score,
        "detrazioni_assicurative": [{"label": l, "pct": p} for l, p in detrazioni],
        "ko_reasons": ko_reasons,
        "rata": rata,
        "importo_desiderato": IMPORTO_MID.get(data.get("importo"), 0),
        "tags": tags,
        "pipeline_stage": stage,
        "esito_titolo": titolo,
        "esito_messaggio": messaggio,
    }


# ======================= EVALUATE FULL (agente AI) =======================
def _netto_fascia(n):
    if not n:
        return None
    if n < 700:
        return "<700"
    if n <= 1000:
        return "700-1000"
    if n <= 1500:
        return "1001-1500"
    if n <= 2000:
        return "1501-2000"
    return ">2000"


def _importo_bucket(a):
    if not a:
        return "5-15k"
    if a <= 15000:
        return "5-15k"
    if a <= 30000:
        return "15-30k"
    if a <= 50000:
        return "30-50k"
    return ">50k"


def _fin_bucket(fins):
    n = len([f for f in (fins or []) if f])
    if n == 0:
        return "nessuno"
    if n == 1:
        return "uno"
    if n == 2:
        return "due-piu"
    return "tre-piu"


def _parse_ym(s):
    if not s:
        return None
    s = str(s).strip()
    for sep in ("-", "/"):
        if sep in s:
            parts = s.split(sep)
            if len(parts) < 2:
                return None
            a, b = parts[0].strip(), parts[1].strip()
            try:
                if len(a) == 4:
                    y, m = int(a), int(b)
                else:
                    m, y = int(a), int(b)
                from datetime import datetime, timezone
                return datetime(y, m, 1, tzinfo=timezone.utc)
            except Exception:
                return None
    return None


def _add_months(dt, months):
    from datetime import datetime, timezone
    m = dt.month - 1 + months
    y = dt.year + m // 12
    m = m % 12 + 1
    return datetime(y, m, 1, tzinfo=timezone.utc)


def _months_between(d1, d2):
    return (d2.year - d1.year) * 12 + (d2.month - d1.month)


def rinnovo_analysis(fins):
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    out = []
    for f in fins or []:
        if not f:
            continue
        inizio = _parse_ym(f.get("inizio"))
        durata = f.get("durata_mesi") or 0
        item = {
            "tipo": f.get("tipo"), "con_chi": f.get("con_chi"), "rata": f.get("rata"),
            "inizio": f.get("inizio"), "durata_mesi": durata,
            "rinnovabile": f.get("rinnovabile"), "pagato_pct": None,
            "data_rinnovabilita": None, "data_richiamo": None, "mesi_trascorsi": None,
        }
        if inizio and durata:
            elapsed = max(0, _months_between(inizio, now))
            pagato = min(1.0, elapsed / durata) if durata else 0
            elig = _add_months(inizio, int(round(durata * 0.40)))
            richiamo = _add_months(elig, -4)
            item.update({
                "mesi_trascorsi": elapsed,
                "pagato_pct": round(pagato * 100),
                "rinnovabile": pagato >= 0.40,
                "data_rinnovabilita": elig.strftime("%Y-%m"),
                "data_richiamo": richiamo.strftime("%Y-%m"),
            })
        out.append(item)
    return out


def _derive_contratto(s):
    raw = (s.get("categoria") or "").lower()
    if raw == "pensionato":
        return "pensione"
    c = s.get("contratto") or {}
    if c.get("tempo_indeterminato") is False:
        return "determinato"
    return "indeterminato"


def evaluate_full(s: dict) -> dict:
    """Valutazione completa a partire dai dati strutturati estratti dall'agente AI."""
    cat_map = {
        "militare": "militare", "pubblico": "pubblico", "ministeriale": "pubblico",
        "para-pubblico": "para-pubblico", "privato": "privato", "pensionato": "pensionato",
    }
    raw_cat = (s.get("categoria") or "privato").lower()
    categoria = cat_map.get(raw_cat, "privato")
    az = s.get("azienda") or {}
    dip = az.get("numero_dipendenti")
    if dip is None:
        dip_bucket = ">=15"
    elif dip < 5:
        dip_bucket = "<5"
    elif dip < 15:
        dip_bucket = "5-14"
    else:
        dip_bucket = ">=15"
    sotto = "ministero" if raw_cat == "ministeriale" else (s.get("sotto_categoria") or "")
    forma = (az.get("forma") or "srl").lower()
    inval = s.get("invalidita") or {}
    crif = s.get("crif") or {}
    fins = s.get("finanziamenti") or []

    criticita = {
        "invalidita": inval.get("tipo_cat") or "nessuna",
        "disciplinare": "nessuno", "inps": "nessuna", "multe": "nessuna",
        "oblio_oncologico": bool(inval.get("oblio_oncologico")),
    }

    data = {
        "finalita": s.get("finalita") or "liquidita",
        "categoria": categoria,
        "sotto_categoria": sotto,
        "azienda": {
            "area": (az.get("area") or "nord"), "dipendenti": dip_bucket, "forma": forma,
            "settore_edile": bool(az.get("settore_edile")),
            "nome": az.get("nome") or az.get("ragione_sociale") or "",
        },
        "netto_fascia": _netto_fascia(s.get("stipendio_netto")),
        "finanziamenti": _fin_bucket(fins),
        "importo": _importo_bucket(s.get("importo_richiesto")),
        "contrattuale": _derive_contratto(s),
        "criticita": criticita,
    }

    result = evaluate(data)

    crif_flags = [k for k in ("ritardi", "disguidi", "pignoramenti", "bocciature_recenti") if crif.get(k)]
    if crif.get("pignoramenti"):
        result["tags"].append("flag-crif-pignoramento")
    if crif_flags:
        result["tags"].append("flag-crif")

    result.update({
        "rinnovi": rinnovo_analysis(fins),
        "crif_flags": crif_flags,
        "derived": data,
    })
    return result
