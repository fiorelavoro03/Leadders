"""Motore di qualificazione algoritmica Leadders (Cessione del Quinto).
Logica deterministica; le regole/tabelle vivono in scoring_rules.py.
"""
from __future__ import annotations
from datetime import datetime, timezone

import scoring_rules as R
from scoring_rules import (  # noqa: F401  (ri-esportati per compatibilità)
    NETTO_MID, IMPORTO_MID, PIPELINE_STAGES,
    STAGE_NUOVO, STAGE_ALTO, STAGE_STD, STAGE_MANUALE, STAGE_CONSOLIDAMENTO, STAGE_INCUBATORE, STAGE_KO,
)

# Soglie modificabili a runtime (site_settings.apply_soglie)
NETTO_MINIMO = R.NETTO_MINIMO
MINIMO_VITALE = R.MINIMO_VITALE
QUINTO_RATIO = R.QUINTO_RATIO
RATA_MINIMA = R.RATA_MINIMA


# ---- Score categoriale ----
def _privato_score(az: dict):
    area = az.get("area", "nord")
    dip = az.get("dipendenti", ">=15")
    forma = az.get("forma", "srl")
    if az.get("settore_edile") or forma == "cassa-edile":
        return R.PRIVATO_KO_EDILE
    if dip == "<5":
        return R.PRIVATO_KO_MICRO
    if forma == "snc":
        return R.PRIVATO_SNC
    if dip == "5-14":
        return R.PRIVATO_SMALL_SCORE.get(area, 5), f"Small Business 5-14 dip. ({area.title()})", "CQS only"
    azione = R.PRIVATO_BIG_AZIONE.get(area, R.PRIVATO_BIG_AZIONE_DEFAULT)
    return R.PRIVATO_BIG_SCORE.get(area, 7), f"Privato ≥15 dip. ({area.title()})", azione


def _categorical_score(data: dict):
    cat = data.get("categoria")
    if cat in R.CAT_FIXED:
        return R.CAT_FIXED[cat]
    if cat == "pubblico":
        return R.PUBBLICO_BY_SUB.get(data.get("sotto_categoria"), R.PUBBLICO_DEFAULT)
    if cat == "privato":
        return _privato_score(data.get("azienda") or {})
    return R.CAT_UNKNOWN


# ---- Score assicurativo ----
def _insurance_score(crit: dict):
    c = {k: crit.get(k, d) for k, d in R.INSURANCE_DEFAULTS.items()}
    hard_ko = None
    for rule, reason in R.HARD_KO_RULES:
        if rule(c):
            hard_ko = reason
    if crit.get("oblio_oncologico", False):
        return 100, [(R.OBLIO_LABEL, 0)], None
    detrazioni = [R.INSURANCE_DEDUCTIONS[k][c[k]] for k in R.INSURANCE_DEDUCTIONS if c[k] in R.INSURANCE_DEDUCTIONS[k]]
    score = max(0, min(100, 100 - sum(p for _, p in detrazioni)))
    return score, detrazioni, hard_ko


def _esito_assicurativo(score):
    return next(label for minimo, label in R.INSURANCE_BANDS if score >= minimo)


# ---- Rata / residuo ----
def _rata(netto_fascia):
    netto = NETTO_MID.get(netto_fascia, 0)
    rata_max = round(netto * QUINTO_RATIO, 2)
    residuo = round(netto - rata_max, 2)
    return {"netto_stimato": netto, "rata_massima": rata_max, "residuo_netto": residuo,
            "residuo_minimo": MINIMO_VITALE, "residuo_ok": residuo >= MINIMO_VITALE}


# ---- Tag ----
def _score_tag(cat_score):
    if not isinstance(cat_score, int):
        return None
    return "score-alto" if cat_score >= 8 else ("score-medio" if cat_score >= 5 else "score-basso")


def _tags(data, cat_score, ins_score, ko):
    cat = data.get("categoria")
    az = data.get("azienda") or {}
    crit = data.get("criticita") or {}
    tags = []
    if cat in R.CAT_TAGS:
        tags.append(R.CAT_TAGS[cat])
    elif cat == "privato":
        tags.append(f"cat-priv-{az.get('area', 'nd')}")
    tags += [t for t in (
        _score_tag(cat_score),
        "cqs-consolidamento" if data.get("finanziamenti") == "due-piu" else None,
        R.CONTR_TAGS.get(data.get("contrattuale")),
        R.INVAL_TAGS.get(crit.get("invalidita")),
        "flag-oblio-oncologico" if crit.get("oblio_oncologico") else None,
        R.DISC_TAGS.get(crit.get("disciplinare")),
        "cqs-ko" if ko else ("flag-ko-assicurativo" if ins_score < R.INSURANCE_KO_THRESHOLD else "cqs-qualificato"),
        "cqs-sottosoglia" if data.get("netto_fascia") == "<700" else None,
    ) if t]
    return tags


# ---- Routing esito ----
def _route(ko_reasons, data, cat_score_num, esito_ass):
    if ko_reasons:
        return "ko", STAGE_KO
    if data.get("contrattuale") in R.INCUBATORE_CONTRATTI:
        return "ad-agio", STAGE_INCUBATORE
    if data.get("finanziamenti") == "due-piu":
        return "consolidamento", STAGE_CONSOLIDAMENTO
    if cat_score_num >= 8 and esito_ass == "qualificato":
        return "qualificato", STAGE_ALTO
    if cat_score_num >= 5:
        return "qualificato", STAGE_STD
    return "qualificato", STAGE_MANUALE


def evaluate(data: dict) -> dict:
    """Esegue l'intera valutazione algoritmica e restituisce l'esito."""
    ko_reasons = []
    if data.get("netto_fascia") == "<700":
        ko_reasons.append(R.KO_NETTO)
    if data.get("finanziamenti") == "tre-piu":
        ko_reasons.append(R.KO_TERZA_BATTUTA)

    cat_score, cat_label, cat_azione = _categorical_score(data)
    if cat_score == "KO":
        ko_reasons.append(f"Categoria non finanziabile: {cat_label}")
    cat_score_num = 0 if cat_score == "KO" else cat_score

    ins_score, detrazioni, hard_ko = _insurance_score(data.get("criticita") or {})
    if hard_ko:
        ko_reasons.append(hard_ko)
    esito_ass = _esito_assicurativo(ins_score)
    if ins_score < R.INSURANCE_KO_THRESHOLD:
        ko_reasons.append(R.KO_ASSICURATIVO)

    esito, stage = _route(ko_reasons, data, cat_score_num, esito_ass)
    titolo, messaggio = R.ESITO_MESSAGES[esito]

    return {
        "esito_algoritmo": esito,
        "esito_assicurativo": esito_ass,
        "score_categoriale": cat_score_num,
        "score_categoriale_label": cat_label,
        "score_categoriale_azione": cat_azione,
        "score_assicurativo": ins_score,
        "detrazioni_assicurative": [{"label": lbl, "pct": p} for lbl, p in detrazioni],
        "ko_reasons": ko_reasons,
        "rata": _rata(data.get("netto_fascia")),
        "importo_desiderato": IMPORTO_MID.get(data.get("importo"), 0),
        "tags": _tags(data, cat_score, ins_score, bool(ko_reasons)),
        "pipeline_stage": stage,
        "esito_titolo": titolo,
        "esito_messaggio": messaggio,
    }


# ======================= EVALUATE FULL (agente AI) =======================
def _band(value, bands, default):
    for limit, label in bands:
        if value <= limit:
            return label
    return default


def _netto_fascia(n):
    if not n:
        return None
    return "<700" if n < 700 else _band(n, R.NETTO_BANDS[1:], ">2000")


def _importo_bucket(a):
    return "5-15k" if not a else _band(a, R.IMPORTO_BANDS, ">50k")


def _fin_bucket(fins):
    return R.FIN_BUCKETS.get(len([f for f in (fins or []) if f]), "tre-piu")


def _dip_bucket(dip):
    if dip is None or dip >= 15:
        return ">=15"
    return "<5" if dip < 5 else "5-14"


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
                y, m = (int(a), int(b)) if len(a) == 4 else (int(b), int(a))
                return datetime(y, m, 1, tzinfo=timezone.utc)
            except Exception:
                return None
    return None


def _add_months(dt, months):
    m = dt.month - 1 + months
    return datetime(dt.year + m // 12, m % 12 + 1, 1, tzinfo=timezone.utc)


def _months_between(d1, d2):
    return (d2.year - d1.year) * 12 + (d2.month - d1.month)


def rinnovo_analysis(fins):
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
            pagato = min(1.0, elapsed / durata)
            elig = _add_months(inizio, int(round(durata * R.RINNOVO_PCT)))
            item.update({
                "mesi_trascorsi": elapsed, "pagato_pct": round(pagato * 100),
                "rinnovabile": pagato >= R.RINNOVO_PCT,
                "data_rinnovabilita": elig.strftime("%Y-%m"),
                "data_richiamo": _add_months(elig, -R.RICHIAMO_MESI_PRIMA).strftime("%Y-%m"),
            })
        out.append(item)
    return out


def _derive_contratto(s):
    if (s.get("categoria") or "").lower() == "pensionato":
        return "pensione"
    return "determinato" if (s.get("contratto") or {}).get("tempo_indeterminato") is False else "indeterminato"


def normalize(s: dict) -> dict:
    """Trasforma i dati strutturati dell'agente AI nell'input del motore."""
    raw_cat = (s.get("categoria") or "privato").lower()
    az = s.get("azienda") or {}
    inval = s.get("invalidita") or {}
    return {
        "finalita": s.get("finalita") or "liquidita",
        "categoria": R.CAT_MAP.get(raw_cat, "privato"),
        "sotto_categoria": "ministero" if raw_cat == "ministeriale" else (s.get("sotto_categoria") or ""),
        "azienda": {
            "area": az.get("area") or "nord", "dipendenti": _dip_bucket(az.get("numero_dipendenti")),
            "forma": (az.get("forma") or "srl").lower(), "settore_edile": bool(az.get("settore_edile")),
            "nome": az.get("nome") or az.get("ragione_sociale") or "",
        },
        "netto_fascia": _netto_fascia(s.get("stipendio_netto")),
        "finanziamenti": _fin_bucket(s.get("finanziamenti") or []),
        "importo": _importo_bucket(s.get("importo_richiesto")),
        "contrattuale": _derive_contratto(s),
        "criticita": {
            "invalidita": inval.get("tipo_cat") or "nessuna",
            "disciplinare": "nessuno", "inps": "nessuna", "multe": "nessuna",
            "oblio_oncologico": bool(inval.get("oblio_oncologico")),
        },
    }


_NEUTRAL = ("", "nessuna nota", "non determinabile", "n.d.", "nessuna", "nessuno", "nessuno noto", "no", "non risulta", "assente")


def _company_criticita(a):
    """Elenco testuale delle criticità aziendali rilevate dall'analisi esterna."""
    crit = []
    if a.get("crisi_aziendale"):
        crit.append("crisi aziendale")
    cig = (a.get("cassa_integrazione") or "").lower()
    if cig not in _NEUTRAL:
        crit.append(f"cassa integrazione {cig}")
    proc = (a.get("procedure_concorsuali") or "").lower()
    if proc not in _NEUTRAL:
        crit.append(f"procedura: {proc}")
    if a.get("licenziamenti_collettivi"):
        crit.append("licenziamenti collettivi")
    stato = (a.get("stato_attivita") or "").lower()
    if stato not in _NEUTRAL + ("attiva",):
        crit.append(f"azienda {stato}")
    if not crit and (a.get("rischio") or "").lower() == "alto":
        crit.append("rischio aziendale alto")
    return crit


def _apply_company_analysis(result, a):
    """Criticità aziendali (CIG, crisi, procedure): mai KO automatico, ma valutazione manuale e flag per il consulente."""
    if not a:
        return
    crit = _company_criticita(a)
    result["criticita_azienda"] = crit
    if not crit:
        return
    result["tags"].append("flag-azienda-criticita")
    if result["esito_algoritmo"] == "qualificato":
        result["pipeline_stage"] = STAGE_MANUALE
        result["score_categoriale_azione"] = "Verifica azienda (CIG/crisi) prima del contatto"


def _tier(cat, numero_dipendenti, forma, ko):
    if ko:
        return None
    if cat in ("pubblico", "militare", "pensionato", "para-pubblico"):
        return R.TIER_GOLD
    if (numero_dipendenti or 0) >= R.SILVER_MIN_DIPENDENTI or (forma or "").lower() == "spa":
        return R.TIER_SILVER
    return R.TIER_BRONZE


def _simulazione(importo, rata_max):
    """Rata mensile indicativa (TAN fisso) sulle durate standard, limitata alla rata massima cedibile."""
    r = R.SIM_TAN / 12
    piani = []
    for n in R.SIM_DURATE:
        rata = round(importo * r / (1 - (1 + r) ** -n), 2) if importo else 0
        piani.append({"durata_mesi": n, "rata": rata, "sostenibile": rata <= rata_max})
    best = next((p for p in piani if p["sostenibile"]), None)
    importo_max = round(rata_max * (1 - (1 + r) ** -120) / r, -2) if rata_max else 0
    return {"importo": importo, "tan_indicativo": R.SIM_TAN, "piani": piani,
            "consigliato": best, "importo_massimo_120": importo_max}


def evaluate_full(s: dict) -> dict:
    """Valutazione completa a partire dai dati strutturati estratti dall'agente AI."""
    data = normalize(s)
    result = evaluate(data)
    az = s.get("azienda") or {}
    result["tier"] = _tier(data["categoria"], az.get("numero_dipendenti"), az.get("forma"), result["esito_algoritmo"] == "ko")
    result["simulazione"] = _simulazione(s.get("importo_richiesto") or result["importo_desiderato"], result["rata"]["rata_massima"])
    eta = s.get("eta")
    if isinstance(eta, (int, float)) and eta > R.ETA_MASSIMA:
        result["ko_reasons"].append(R.KO_ETA)
        if result["esito_algoritmo"] != "ko":
            result.update({"esito_algoritmo": "ko", "pipeline_stage": STAGE_KO, "tier": None,
                           "esito_titolo": R.ESITO_MESSAGES["ko"][0], "esito_messaggio": R.ESITO_MESSAGES["ko"][1]})
            result["tags"] = [t for t in result["tags"] if t not in ("cqs-qualificato", "flag-ko-assicurativo")] + ["cqs-ko"]
        result["tags"].append("flag-eta-limite")
    if eta is not None:
        result["eta"] = eta
    _apply_company_analysis(result, s.get("azienda_analysis"))
    crif = s.get("crif") or {}
    crif_flags = [k for k in R.CRIF_KEYS if crif.get(k)]
    if crif.get("pignoramenti"):
        result["tags"].append("flag-crif-pignoramento")
    if crif_flags:
        result["tags"].append("flag-crif")
    result.update({"rinnovi": rinnovo_analysis(s.get("finanziamenti") or []), "crif_flags": crif_flags, "derived": data})
    return result
