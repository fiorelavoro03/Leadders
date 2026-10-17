"""Tabelle di regole del motore Leadders: modificare qui, non nella logica."""

# ---- Soglie ----
NETTO_MINIMO = 700.00
MINIMO_VITALE = 611.87
QUINTO_RATIO = 0.20
RATA_MINIMA = 50.00

NETTO_MID = {"<700": 500, "700-1000": 850, "1001-1500": 1250, "1501-2000": 1750, ">2000": 2200}
IMPORTO_MID = {"5-15k": 10000, "15-30k": 22500, "30-50k": 40000, ">50k": 60000}

# ---- Score categoriale: (score, label, azione) ----
FAST_TRACK = "Fast track - contatto entro 2h"
CAT_FIXED = {
    "militare": (10, "Militare / Forze dell'Ordine", FAST_TRACK),
    "para-pubblico": (7, "Para-pubblico (Poste/Ferrovie)", "Contatto entro 24h"),
    "pensionato": (9, "Pensionato INPS / ex-INPDAP", "Contatto entro 4h"),
}
PUBBLICO_BY_SUB = {
    "ministero": (10, "Ministeriale / Amm. Centrale", FAST_TRACK),
    "universita": (8, "Pubblico - Università/Scuola", "Contatto entro 24h"),
    "scuola": (8, "Pubblico - Università/Scuola", "Contatto entro 24h"),
}
PUBBLICO_DEFAULT = (9, "Pubblico - Sanità/Ente locale", "Contatto entro 4h")
CAT_UNKNOWN = (5, "Categoria non classificata", "Valutazione manuale")

PRIVATO_KO_EDILE = ("KO", "Cassa Edile (settore edilizio)", "KO immediato - non fattibile")
PRIVATO_KO_MICRO = ("KO", "Micro-impresa < 5 dipendenti", "KO immediato - non fattibile")
PRIVATO_SNC = (4, "SNC (qualsiasi dimensione)", "CQS only - no Delega")
PRIVATO_SMALL_SCORE = {"nord": 6, "centro": 5, "sud": 3}      # 5-14 dipendenti
PRIVATO_BIG_SCORE = {"nord": 9, "centro": 7, "sud": 5}        # >=15 dipendenti
PRIVATO_BIG_AZIONE = {"nord": "Fast track - contatto 2h", "centro": "Contatto entro 24h"}
PRIVATO_BIG_AZIONE_DEFAULT = "Valutazione manuale prioritaria"

# ---- Score assicurativo: detrazioni (label, pct) per criterio ----
INSURANCE_DEDUCTIONS = {
    "invalidita": {"grave": ("Invalidità > 67%", 60), "media": ("Invalidità 46-66% (L.68/99)", 30),
                   "lieve": ("Invalidità < 45%", 10)},
    "inps": {"art151": ("Provvedimento INPS art.151 attivo", 30), "contributi": ("Recupero contributi INPS", 40)},
    "disciplinare": {"2plus": ("2+ provvedimenti disciplinari (12m)", 50), "1": ("1 provvedimento disciplinare (12m)", 20),
                     "in-corso": ("Procedimento disciplinare in corso", 0)},
    "multe": {"sistematiche": ("Multe/trattenute sistematiche", 40), "sporadiche": ("1-2 trattenute sporadiche", 20)},
}
INSURANCE_DEFAULTS = {"invalidita": "nessuna", "inps": "nessuna", "disciplinare": "nessuno", "multe": "nessuna"}
OBLIO_LABEL = "Oblio oncologico >10 anni - piena equiparazione"
INSURANCE_BANDS = [(70, "qualificato"), (40, "condizionato"), (20, "quasi-ko"), (0, "ko")]
INSURANCE_KO_THRESHOLD = 20

# ---- KO duri (ordine = priorità: l'ultimo che matcha vince) ----
HARD_KO_RULES = [
    (lambda c: c["invalidita"] == "invalidita-civile-pensione", "Invalidità civile su pensione: non cedibile per legge"),
    (lambda c: c["disciplinare"] == "licenziamento", "Licenziamento in corso: nessuna banca finanzia"),
    (lambda c: c["disciplinare"] == "2plus" and c["multe"] == "sistematiche", "Disciplinare + multe sistematiche: copertura rifiutata"),
]

# ---- KO parametrici ----
KO_NETTO = "Netto mensile < 700 € (sotto soglia minima valutabile)"
KO_TERZA_BATTUTA = "Terza battuta: massimo 2 finanziamenti attivi"
KO_ASSICURATIVO = "Score assicurativo < 20% (KO assicurativo)"
ETA_MASSIMA = 75
KO_ETA = f"Età superiore a {ETA_MASSIMA} anni (limite massimo per la cessione del quinto)"

# ---- Tag ----
CAT_TAGS = {"militare": "cat-militare", "pubblico": "cat-pubblico", "para-pubblico": "cat-para-pubblico",
            "pensionato": "cat-pensionato"}
CONTR_TAGS = {"maternita": "cqs-adagio-maternita", "determinato": "cqs-adagio-determinato", "cig": "cqs-adagio-cig"}
INVAL_TAGS = {"lieve": "flag-invalidita-lieve", "media": "flag-invalidita-media", "grave": "flag-invalidita-grave"}
DISC_TAGS = {"1": "flag-disciplinare-1", "2plus": "flag-disciplinare-2plus"}
INCUBATORE_CONTRATTI = ("determinato", "maternita", "cig")

# ---- Pipeline (come da pitch: Nuovo → Contattato → In delibera → Erogato) ----
STAGE_NUOVO = "Nuovo"
STAGE_CONTATTATO = "Contattato"
STAGE_DELIBERA = "In delibera"
STAGE_EROGATO = "Erogato"
STAGE_PERSO = "Perso"
STAGE_MANUALE = "Valutazione Manuale"
STAGE_KO = "Non Fattibile KO"
STAGE_ALTO = STAGE_NUOVO
STAGE_STD = STAGE_NUOVO
STAGE_CONSOLIDAMENTO = STAGE_NUOVO
STAGE_INCUBATORE = STAGE_MANUALE
PIPELINE_STAGES = [STAGE_NUOVO, STAGE_CONTATTATO, STAGE_DELIBERA, STAGE_EROGATO, STAGE_PERSO, STAGE_MANUALE, STAGE_KO]
STAGE_MIGRATION = {
    "Nuovo Lead": STAGE_NUOVO, "Da Contattare Alto": STAGE_NUOVO, "Da Contattare Std": STAGE_NUOVO,
    "In Lavorazione": STAGE_CONTATTATO, "Consolidamento": STAGE_NUOVO, "Incubatore Ad Agio": STAGE_MANUALE,
    "Referral Attivo": STAGE_CONTATTATO, "B2B Pipeline": STAGE_DELIBERA,
}
STAGE_FINALI = (STAGE_EROGATO, STAGE_PERSO)

# ---- Tier lead (pitch: Gold statali/pensionati, Silver privati grandi, Bronze privati piccoli) ----
TIER_GOLD, TIER_SILVER, TIER_BRONZE = "gold", "silver", "bronze"
TIER_LABELS = {TIER_GOLD: "Gold", TIER_SILVER: "Silver", TIER_BRONZE: "Bronze"}
TIER_ORDER = {TIER_GOLD: 0, TIER_SILVER: 1, TIER_BRONZE: 2}
SILVER_MIN_DIPENDENTI = 50

# ---- Simulatore rata (indicativo) ----
SIM_TAN = 0.065
SIM_DURATE = (60, 84, 96, 120)

# ---- Messaggi esito pubblico ----
ESITO_MESSAGES = {
    "ko": ("Al momento non possiamo procedere",
           "Sulla base dei dati forniti, al momento non sussistono i requisiti per la "
           "cessione del quinto. Non ti abbandoniamo: un consulente ti ricontatterà con "
           "alternative e ti avviseremo appena la tua situazione cambierà."),
    "ad-agio": ("Ci siamo quasi — sei in incubatore",
                "La tua posizione è potenzialmente finanziabile ma richiede il momento giusto. "
                "Ti ricontatteremo automaticamente appena le condizioni saranno ottimali."),
    "consolidamento": ("Possiamo aiutarti a consolidare",
                       "Hai già impegni attivi: possiamo valutare un consolidamento con le banche "
                       "partner per alleggerire le rate. Un consulente ti contatterà a breve."),
    "qualificato": ("Congratulazioni, sei qualificato!",
                    "Hai tutti i requisiti per accedere alla cessione del quinto. Un consulente "
                    "iscritto OAM ti contatterà a breve con una simulazione su misura."),
}

# ---- Rinnovi ----
RINNOVO_PCT = 0.40
RICHIAMO_MESI_PRIMA = 4

# ---- Mapping input agente AI ----
CAT_MAP = {"militare": "militare", "pubblico": "pubblico", "ministeriale": "pubblico",
           "para-pubblico": "para-pubblico", "privato": "privato", "pensionato": "pensionato"}
NETTO_BANDS = [(700, "<700"), (1000, "700-1000"), (1500, "1001-1500"), (2000, "1501-2000")]
IMPORTO_BANDS = [(15000, "5-15k"), (30000, "15-30k"), (50000, "30-50k")]
FIN_BUCKETS = {0: "nessuno", 1: "uno", 2: "due-piu"}
CRIF_KEYS = ("ritardi", "disguidi", "pignoramenti", "bocciature_recenti")
