"""Golden test: il refactor del motore deve produrre risultati identici a quelli congelati."""
import json
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scoring  # noqa: E402

GOLDEN = Path(__file__).parent / "scoring_golden.json"

CATS = [
    {"categoria": "militare"}, {"categoria": "pubblico", "sotto_categoria": "ministero"},
    {"categoria": "pubblico", "sotto_categoria": "scuola"}, {"categoria": "pubblico", "sotto_categoria": "asl"},
    {"categoria": "para-pubblico"}, {"categoria": "pensionato"}, {"categoria": "altro"},
] + [
    {"categoria": "privato", "azienda": {"area": a, "dipendenti": d, "forma": f, "settore_edile": e}}
    for a in ("nord", "centro", "sud") for d in ("<5", "5-14", ">=15") for f in ("srl", "snc", "cassa-edile") for e in (False, True)
]
CRITS = [
    {}, {"invalidita": "lieve"}, {"invalidita": "media", "disciplinare": "1"},
    {"invalidita": "grave", "multe": "sporadiche"}, {"invalidita": "invalidita-civile-pensione"},
    {"disciplinare": "licenziamento"}, {"disciplinare": "2plus", "multe": "sistematiche"},
    {"inps": "art151"}, {"inps": "contributi", "disciplinare": "in-corso"},
    {"invalidita": "grave", "oblio_oncologico": True}, {"disciplinare": "2plus", "inps": "contributi"},
]
NETTI = ["<700", "700-1000", "1001-1500", "1501-2000", ">2000", None]
FINS = ["nessuno", "uno", "due-piu", "tre-piu"]
CONTR = ["indeterminato", "determinato", "maternita", "cig", "pensione"]
IMPORTI = ["5-15k", "15-30k", "30-50k", ">50k", None]


def cases():
    for i, (c, cr, n, f, co) in enumerate(itertools.product(CATS, CRITS, NETTI, FINS, CONTR)):
        yield {**c, "criticita": cr, "netto_fascia": n, "finanziamenti": f, "contrattuale": co,
               "importo": IMPORTI[i % len(IMPORTI)]}


FULL_CASES = [
    {"categoria": "ministeriale", "stipendio_netto": 1800, "importo_richiesto": 20000, "finanziamenti": [],
     "invalidita": {"tipo_cat": "nessuna"}, "crif": {}},
    {"categoria": "privato", "stipendio_netto": 1200, "importo_richiesto": 35000,
     "azienda": {"nome": "Acme Srl", "numero_dipendenti": 3, "area": "sud"},
     "finanziamenti": [{"tipo": "CQS", "inizio": "2021-03", "durata_mesi": 120, "rata": 250, "con_chi": "Banca X"}],
     "invalidita": {"tipo_cat": "lieve"}, "crif": {"ritardi": True}},
    {"categoria": "privato", "stipendio_netto": 650, "azienda": {"numero_dipendenti": 40, "settore_edile": True},
     "finanziamenti": [{}, {"tipo": "PP", "inizio": "01/2024", "durata_mesi": 60}, {"tipo": "DELEGA"}],
     "invalidita": {"tipo_cat": "grave", "oblio_oncologico": True}, "crif": {"pignoramenti": True}},
    {"categoria": "pensionato", "stipendio_netto": 950, "importo_richiesto": 8000, "finanziamenti": [{"tipo": "CQS"}],
     "contratto": {"tempo_indeterminato": False}},
    {"categoria": "privato", "stipendio_netto": 2500, "contratto": {"tempo_indeterminato": False},
     "azienda": {"numero_dipendenti": 10, "area": "centro", "forma": "SNC"}},
    {},
]


def _snapshot():
    full = []
    for s in FULL_CASES:
        r = scoring.evaluate_full(s)
        for item in r["rinnovi"]:  # dipende da "oggi": congela solo campi stabili
            for k in ("pagato_pct", "mesi_trascorsi", "rinnovabile"):
                item.pop(k, None)
        full.append(r)
    return {"evaluate": [scoring.evaluate(c) for c in cases()], "evaluate_full": full}


def test_golden_matches():
    if not GOLDEN.exists():
        GOLDEN.write_text(json.dumps(_snapshot(), ensure_ascii=False, sort_keys=True))
    expected = json.loads(GOLDEN.read_text())
    actual = json.loads(json.dumps(_snapshot(), ensure_ascii=False, sort_keys=True))
    assert len(actual["evaluate"]) == len(expected["evaluate"])
    for i, (a, e) in enumerate(zip(actual["evaluate"], expected["evaluate"])):
        assert a == e, f"case {i} differs: {a} != {e}"
    assert actual["evaluate_full"] == expected["evaluate_full"]
