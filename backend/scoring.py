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
