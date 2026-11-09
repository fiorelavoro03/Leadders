import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { CheckCircle2, AlertTriangle, XCircle, Clock, TrendingUp, RotateCcw, ShieldCheck, MessageCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { getPublicSettings } from "@/lib/api";

const CONFIG = {
  qualificato: { icon: CheckCircle2, color: "#34D399", bg: "bg-emerald-500/10", ring: "ring-emerald-400/20", badge: "QUALIFICATO", badgeClass: "bg-emerald-500/15 text-emerald-200 border-emerald-400/40" },
  consolidamento: { icon: TrendingUp, color: "#60A5FA", bg: "bg-sky-500/10", ring: "ring-sky-400/20", badge: "CONSOLIDAMENTO", badgeClass: "bg-sky-500/15 text-sky-200 border-sky-400/40" },
  "ad-agio": { icon: Clock, color: "#FCD34D", bg: "bg-amber-400/10", ring: "ring-amber-400/20", badge: "IN INCUBATORE", badgeClass: "bg-amber-400/15 text-amber-200 border-amber-400/40" },
  ko: { icon: XCircle, color: "#FB7185", bg: "bg-rose-500/10", ring: "ring-rose-400/20", badge: "NON FATTIBILE", badgeClass: "bg-rose-500/15 text-rose-200 border-rose-400/40" },
};

const fmt = (n) => new Intl.NumberFormat("it-IT", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(n);
const CARD_MOTION = { initial: { opacity: 0, scale: 0.96 }, animate: { opacity: 1, scale: 1 }, transition: { duration: 0.4, ease: "easeOut" } };
const ICON_MOTION = { initial: { scale: 0 }, animate: { scale: 1 }, transition: { delay: 0.15, type: "spring" } };

export default function ResultScreen({ result, onRestart }) {
  const cfg = CONFIG[result.esito_algoritmo] || CONFIG.ko;
  const Icon = cfg.icon;
  const [wa, setWa] = useState(null);
  useEffect(() => { getPublicSettings().then((s) => setWa(s.whatsapp)).catch(() => {}); }, []);
  const waNumber = (wa?.telefono || "").replace(/\D/g, "");
  const waHref = waNumber && `https://wa.me/${waNumber.startsWith("39") || waNumber.length > 10 ? waNumber : "39" + waNumber}?text=${encodeURIComponent(
    `Ciao${wa?.nome_consulente ? " " + wa.nome_consulente : ""}, ho appena completato la verifica (${result.esito_titolo}). Sono ${result.contatto?.nome || ""}, quando possiamo sentirci?`)}`;

  return (
    <motion.div {...CARD_MOTION} className="w-full max-w-2xl mx-auto">
      <div className={`rounded-3xl border border-slate-700/60 bg-[#0F141C] ld-shadow ld-ring overflow-hidden`} data-testid="simulation-result">
        <div className={`${cfg.bg} p-8 text-center ring-1 ${cfg.ring}`}>
          <motion.div {...ICON_MOTION}
            className="inline-flex items-center justify-center h-20 w-20 rounded-2xl bg-white/5 border border-white/10 shadow-[0_10px_40px_-10px_rgba(0,0,0,.6)] mb-4">
            <Icon className="h-10 w-10" style={{ color: cfg.color }} strokeWidth={2} />
          </motion.div>
          <div className="flex justify-center mb-3">
            <span data-testid="simulation-outcome-badge"
              className={`inline-block text-[11px] font-mono font-bold uppercase tracking-[0.18em] px-3 py-1 rounded-full border ${cfg.badgeClass}`}>
              {cfg.badge}
            </span>
          </div>
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight">{result.esito_titolo}</h2>
          <p className="text-slate-400 mt-3 max-w-md mx-auto">{result.esito_messaggio}</p>
        </div>

        <div className="p-6 sm:p-8 space-y-6">
          {/* Scores */}
          <div className="grid grid-cols-2 gap-4">
            <ScoreCard testid="lead-score-categorical" label="Score categoriale"
              value={`${result.score_categoriale}/10`} sub={result.score_categoriale_label} />
            <ScoreCard testid="lead-score-insurance" label="Score assicurativo"
              value={`${result.score_assicurativo}/100`} sub={result.esito_assicurativo.toUpperCase()} />
          </div>

          {/* Rata */}
          {result.esito_algoritmo !== "ko" && (
            <div className="rounded-2xl border border-white/[0.08] p-5 bg-white/[0.03]" data-testid="result-simulazione">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">La tua simulazione indicativa</p>
              {result.simulazione?.consigliato ? (
                <div className="text-center mb-4" data-testid="result-rata-stimata">
                  <div className="text-sm text-slate-400">Per {fmt(result.simulazione.importo)} potresti pagare circa</div>
                  <div className="font-display font-extrabold text-4xl text-accent mt-1">{fmt(result.simulazione.consigliato.rata)}<span className="text-base font-semibold text-slate-400">/mese</span></div>
                  <div className="text-xs text-slate-400 mt-1">per {result.simulazione.consigliato.durata_mesi} mesi · trattenuta direttamente in busta paga o pensione</div>
                </div>
              ) : result.simulazione?.importo_massimo_120 > 0 && (
                <div className="text-center mb-4" data-testid="result-importo-max">
                  <div className="text-sm text-slate-400">Con la tua rata massima puoi ottenere fino a circa</div>
                  <div className="font-display font-extrabold text-4xl text-accent mt-1">{fmt(result.simulazione.importo_massimo_120)}</div>
                  <div className="text-xs text-slate-400 mt-1">in 120 mesi · il consulente verificherà l'importo esatto</div>
                </div>
              )}
              <div className="grid grid-cols-3 gap-3 text-center border-t border-white/10 pt-3">
                <div>
                  <div className="font-mono font-bold text-lg text-white">{fmt(result.rata.netto_stimato)}</div>
                  <div className="text-xs text-slate-400 mt-1">Netto stimato</div>
                </div>
                <div>
                  <div className="font-mono font-bold text-lg text-white">{fmt(result.rata.rata_massima)}</div>
                  <div className="text-xs text-slate-400 mt-1">Rata max (20%)</div>
                </div>
                <div>
                  <div className="font-mono font-bold text-lg text-emerald-400">{fmt(result.rata.residuo_netto)}</div>
                  <div className="text-xs text-slate-400 mt-1">Residuo netto</div>
                </div>
              </div>
              <p className="text-[11px] text-slate-400 mt-3 leading-snug">Simulazione puramente indicativa (TAN {(result.simulazione?.tan_indicativo * 100 || 0).toFixed(1)}%), non costituisce offerta. Condizioni definitive comunicate dal consulente e dall'istituto erogante.</p>
            </div>
          )}

          {/* KO reasons */}
          {result.ko_reasons?.length > 0 && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-5">
              <div className="flex items-center gap-2 mb-2">
                <AlertTriangle className="h-4 w-4 text-rose-400" />
                <p className="text-sm font-semibold text-rose-200">Elementi rilevati dall'algoritmo</p>
              </div>
              <ul className="space-y-1">
                {result.ko_reasons.map((r) => (
                  <li key={r} className="text-sm text-rose-200/90 flex gap-2"><span>•</span>{r}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex items-center justify-center gap-2 text-xs text-slate-400 pt-2">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Dati trattati con consenso esplicito • Trasmissione a consulente iscritto OAM
          </div>

          {result.esito_algoritmo !== "ko" && (
            <div className="rounded-2xl border border-emerald-400/25 bg-emerald-500/10 p-4 text-sm text-emerald-100" data-testid="result-callback-info">
              <strong>{wa?.nome_consulente ? `${wa.nome_consulente}, il tuo consulente,` : "Un consulente dedicato"}</strong> ti richiamerà {wa?.fascia_richiamo || "a breve"}.
              {waHref && (
                <a href={waHref} target="_blank" rel="noreferrer" data-testid="result-whatsapp-button"
                  className="mt-3 flex items-center justify-center gap-2 rounded-full bg-[#25D366] hover:bg-[#1ebe5d] text-white font-semibold py-3 transition-colors">
                  <MessageCircle className="h-5 w-5" /> Scrivici su WhatsApp
                </a>
              )}
            </div>
          )}

          <Button data-testid="result-restart-button" variant="outline" onClick={onRestart} className="w-full gap-2 border-white/15 bg-transparent text-slate-200 hover:bg-white/5 hover:text-white rounded-full h-11">
            <RotateCcw className="h-4 w-4" /> Nuova simulazione
          </Button>
        </div>
      </div>
    </motion.div>
  );
}

const ScoreCard = ({ label, value, sub, testid }) => (
  <div data-testid={testid} className="rounded-2xl border border-white/[0.08] p-4 bg-white/[0.03]">
    <p className="text-[11px] font-mono uppercase tracking-[0.18em] text-slate-400">{label}</p>
    <div className="font-mono font-bold text-3xl text-white mt-1">{value}</div>
    <p className="text-xs text-slate-500 mt-1 truncate">{sub}</p>
  </div>
);
