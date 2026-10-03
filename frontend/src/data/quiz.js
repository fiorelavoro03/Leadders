// Definizione quiz Leadders — 7 step con principi di Cialdini
import {
  HeartHandshake, Target, ShieldCheck, Gift, Users, Zap, Lock,
} from "lucide-react";

export const CIALDINI = {
  finalita: { icon: HeartHandshake, label: "Simpatia", color: "#D97706" },
  categoria: { icon: Users, label: "Impegno & Coerenza", color: "#1E3A8A" },
  netto: { icon: ShieldCheck, label: "Autorità", color: "#0A192F" },
  finanziamenti: { icon: Gift, label: "Riprova Sociale", color: "#059669" },
  importo: { icon: Target, label: "Ancoraggio", color: "#D97706" },
  contrattuale: { icon: Zap, label: "Scarsità", color: "#DC2626" },
  contatto: { icon: Lock, label: "Reciprocità & Unità", color: "#1E3A8A" },
};

export const FINALITA = [
  { v: "liquidita", l: "Liquidità per me", d: "Realizzare un desiderio o un progetto personale" },
  { v: "debiti", l: "Consolidare debiti", d: "Unire più rate in una sola più leggera" },
  { v: "progetto", l: "Un progetto importante", d: "Casa, auto, famiglia, studio" },
  { v: "emergenza", l: "Un'emergenza", d: "Spese impreviste da coprire subito" },
  { v: "altro", l: "Altro", d: "Un'altra esigenza" },
];

export const CATEGORIE = [
  { v: "militare", l: "Militare / Forze dell'Ordine", d: "Carabinieri, GdF, Polizia, Esercito, Marina" },
  { v: "pubblico", l: "Dipendente Pubblico", d: "Ministeri, ASL, Comune, Scuola, Università" },
  { v: "para-pubblico", l: "Para-pubblico", d: "Poste Italiane, Ferrovie" },
  { v: "pensionato", l: "Pensionato", d: "INPS / ex-INPDAP" },
  { v: "privato", l: "Dipendente Privato", d: "Azienda S.p.A. / S.r.l. / altre forme" },
];

export const SOTTO_PUBBLICO = [
  { v: "asl", l: "ASL / Azienda Ospedaliera" },
  { v: "comune", l: "Comune / Regione / Provincia" },
  { v: "ministero", l: "Ministero / Amm. Centrale" },
  { v: "universita", l: "Università" },
  { v: "scuola", l: "Scuola" },
];

export const AREE = [
  { v: "nord", l: "Nord" },
  { v: "centro", l: "Centro" },
  { v: "sud", l: "Sud e Isole" },
];

export const DIPENDENTI = [
  { v: ">=15", l: "15 o più dipendenti", d: "CQS + Delega disponibili" },
  { v: "5-14", l: "Tra 5 e 14 dipendenti", d: "Small Business — solo CQS" },
  { v: "<5", l: "Meno di 5 dipendenti", d: "Micro-impresa" },
];

export const FORME = [
  { v: "spa", l: "S.p.A." },
  { v: "srl", l: "S.r.l." },
  { v: "snc", l: "S.n.c." },
  { v: "sas", l: "S.a.s." },
  { v: "cooperativa", l: "Cooperativa" },
  { v: "ditta", l: "Ditta Individuale" },
];

export const NETTO = [
  { v: "<700", l: "Meno di 700 €" },
  { v: "700-1000", l: "Tra 700 € e 1.000 €" },
  { v: "1001-1500", l: "Tra 1.001 € e 1.500 €" },
  { v: "1501-2000", l: "Tra 1.501 € e 2.000 €" },
  { v: ">2000", l: "Oltre 2.000 €" },
];

export const FINANZIAMENTI = [
  { v: "nessuno", l: "Nessuno", d: "Nessuna trattenuta attiva" },
  { v: "uno", l: "Uno attivo", d: "Una cessione o delega in corso" },
  { v: "due-piu", l: "Due attivi", d: "Cessione + Delega → valutiamo consolidamento" },
  { v: "tre-piu", l: "Tre o più", d: "Oltre il limite di legge" },
];

export const IMPORTI = [
  { v: "5-15k", l: "5.000 – 15.000 €" },
  { v: "15-30k", l: "15.000 – 30.000 €" },
  { v: "30-50k", l: "30.000 – 50.000 €" },
  { v: ">50k", l: "Oltre 50.000 €" },
];

export const CONTRATTI = [
  { v: "indeterminato", l: "Tempo Indeterminato", d: "Posizione stabile" },
  { v: "determinato", l: "Tempo Determinato", d: "In maturazione" },
  { v: "maternita", l: "Maternità in corso", d: "Recall al rientro" },
  { v: "cig", l: "Cassa Integrazione (CIG)", d: "Sospensione temporanea" },
  { v: "pensione", l: "Pensione", d: "Trattamento pensionistico" },
];

export const CIG_TIPI = [
  { v: "ordinaria", l: "CIG Ordinaria (CIGO)" },
  { v: "straordinaria", l: "CIG Straordinaria (CIGS)" },
  { v: "deroga", l: "CIG in Deroga" },
];

export const CRIT_INVALIDITA = [
  { v: "nessuna", l: "Nessuna invalidità" },
  { v: "lieve", l: "Invalidità lieve (< 45%)" },
  { v: "media", l: "Invalidità media (46-66%)" },
  { v: "grave", l: "Invalidità grave (> 67%)" },
  { v: "invalidita-civile-pensione", l: "Pensione di invalidità civile" },
];

export const CRIT_DISCIPLINARE = [
  { v: "nessuno", l: "Nessun provvedimento" },
  { v: "1", l: "1 provvedimento (12 mesi)" },
  { v: "2plus", l: "2 o più provvedimenti" },
  { v: "in-corso", l: "Procedimento in corso" },
  { v: "licenziamento", l: "Licenziamento in corso" },
];

export const CRIT_INPS = [
  { v: "nessuna", l: "Nessuna" },
  { v: "art151", l: "Provvedimento INPS art.151" },
  { v: "contributi", l: "Recupero contributi INPS" },
];

export const CRIT_MULTE = [
  { v: "nessuna", l: "Nessuna trattenuta" },
  { v: "sporadiche", l: "1-2 trattenute sporadiche" },
  { v: "sistematiche", l: "Trattenute sistematiche" },
];
