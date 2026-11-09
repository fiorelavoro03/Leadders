import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sparkles, ShieldCheck, Clock3, BadgeCheck, Briefcase, Landmark, HeartHandshake, ChevronLeft, PartyPopper } from "lucide-react";

const TAEG = 0.075;
const rata = (importo, mesi) => {
  const i = TAEG / 12;
  return Math.round((importo * i) / (1 - Math.pow(1 + i, -mesi)));
};

const Counter = ({ value }) => {
  const [v, setV] = useState(0);
  useEffect(() => {
    const from = v, to = value, t0 = performance.now();
    let raf;
    const tick = (t) => {
      const p = Math.min(1, (t - t0) / 700);
      setV(Math.round(from + (to - from) * (1 - Math.pow(1 - p, 3))));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]); // eslint-disable-line
  return <>{v.toLocaleString("it-IT")}</>;
};

const PROFILI = [
  { k: "Dipendente pubblico", icon: Landmark, hint: "Statale, sanità, forze armate" },
  { k: "Dipendente privato", icon: Briefcase, hint: "Tempo indeterminato" },
  { k: "Pensionato", icon: HeartHandshake, hint: "INPS o altro ente" },
];
const IMPORTI = [10000, 15000, 20000, 30000, 40000, 50000, 75000];
const DURATE = [{ m: 60, l: "5 anni" }, { m: 84, l: "7 anni" }, { m: 120, l: "10 anni" }];

const STEP_TITLE = ["Chi sei?", "Quanto ti serve?", "In quanto tempo?", "Ecco la tua rata"];
const slide = { initial: { opacity: 0, x: 40 }, animate: { opacity: 1, x: 0 }, exit: { opacity: 0, x: -40 }, transition: { duration: 0.3, ease: [0.22, 1, 0.36, 1] } };

export default function HeroSimulator({ onStart }) {
  const [step, setStep] = useState(0);
  const [profilo, setProfilo] = useState(null);
  const [importo, setImporto] = useState(null);
  const [mesi, setMesi] = useState(null);
  const r = importo && mesi ? rata(importo, mesi) : 0;
  const back = () => setStep((s) => Math.max(0, s - 1));

  return (
    <div className="relative" data-testid="hero-simulator">
      <motion.div className="absolute -top-6 -left-4 sm:-left-8 z-10" animate={{ y: [0, -10, 0] }} transition={{ duration: 5, repeat: Infinity, ease: "easeInOut" }}>
        <div className="flex items-center gap-2 rounded-full bg-white border border-blue-100 shadow-[0_12px_30px_-12px_rgba(29,78,216,.5)] px-3 py-1.5 text-xs font-semibold text-slate-700">
          <ShieldCheck className="h-4 w-4 text-blue-700" /> Consulenti OAM
        </div>
      </motion.div>
      <motion.div className="absolute -bottom-5 -right-3 sm:-right-6 z-10" animate={{ y: [0, 10, 0] }} transition={{ duration: 6, repeat: Infinity, ease: "easeInOut", delay: 1 }}>
        <div className="flex items-center gap-2 rounded-full bg-blue-700 text-white shadow-[0_12px_30px_-10px_rgba(29,78,216,.8)] px-3 py-1.5 text-xs font-semibold">
          <Clock3 className="h-4 w-4 text-sky-200" /> Richiamo &lt; 24h
        </div>
      </motion.div>

      <div className="relative rounded-3xl bg-white ld-ring-blue ld-shadow-blue overflow-hidden">
        <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-blue-700 via-sky-400 to-blue-700 bg-[length:200%_100%] animate-[ld-shimmer_3s_linear_infinite]" />
        <div className="p-6 sm:p-7 min-h-[420px] flex flex-col">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[11px] font-mono uppercase tracking-[0.2em] text-blue-700">
              <Sparkles className="h-3.5 w-3.5" /> Scopri la tua rata in 3 tocchi
            </div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-700 text-[10px] font-semibold px-2.5 py-1">
              <BadgeCheck className="h-3 w-3" /> Gratis · Senza impegno
            </span>
          </div>

          <div className="mt-4 flex gap-1.5" data-testid="hero-sim-steps">
            {[0, 1, 2].map((i) => (
              <div key={i} className="h-1.5 flex-1 rounded-full bg-slate-100 overflow-hidden">
                <motion.div className="h-full bg-gradient-to-r from-blue-700 to-sky-400" initial={false} animate={{ width: step > i ? "100%" : step === i ? "50%" : "0%" }} transition={{ duration: 0.4 }} />
              </div>
            ))}
          </div>

          <div className="mt-5 flex items-center gap-2">
            {step > 0 && step < 3 && (
              <button onClick={back} data-testid="hero-sim-back" className="h-8 w-8 rounded-full border border-slate-200 text-slate-500 hover:border-blue-400 hover:text-blue-700 flex items-center justify-center transition-colors"><ChevronLeft className="h-4 w-4" /></button>
            )}
            <h3 className="font-display font-bold text-xl text-slate-900" data-testid="hero-sim-title">{STEP_TITLE[step]}</h3>
            {step > 0 && step < 3 && <span className="ml-auto text-xs text-slate-500 font-medium">{profilo}{importo ? ` · ${importo.toLocaleString("it-IT")} €` : ""}</span>}
          </div>

          <div className="mt-4 flex-1">
            <AnimatePresence mode="wait">
              {step === 0 && (
                <motion.div key="s0" {...slide} className="grid gap-2.5">
                  {PROFILI.map((p) => (
                    <button key={p.k} data-testid={`hero-sim-profilo-${p.k.toLowerCase().replace(/\s+/g, "-")}`} onClick={() => { setProfilo(p.k); setStep(1); }}
                      className="group flex items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3.5 text-left hover:border-blue-500 hover:bg-blue-50 hover:shadow-[0_10px_24px_-14px_rgba(29,78,216,.6)] active:scale-[.99] transition-all">
                      <span className="h-10 w-10 rounded-xl bg-blue-50 text-blue-700 group-hover:bg-blue-700 group-hover:text-white flex items-center justify-center transition-colors"><p.icon className="h-5 w-5" /></span>
                      <span><span className="block font-semibold text-slate-900">{p.k}</span><span className="block text-xs text-slate-500">{p.hint}</span></span>
                    </button>
                  ))}
                </motion.div>
              )}
              {step === 1 && (
                <motion.div key="s1" {...slide} className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                  {IMPORTI.map((v) => (
                    <button key={v} data-testid={`hero-sim-importo-${v}`} onClick={() => { setImporto(v); setStep(2); }}
                      className="rounded-2xl border border-slate-200 bg-white py-4 font-display font-bold text-lg text-slate-900 hover:border-blue-500 hover:bg-blue-700 hover:text-white hover:shadow-[0_10px_24px_-14px_rgba(29,78,216,.8)] active:scale-95 transition-all">
                      {v.toLocaleString("it-IT")} €
                    </button>
                  ))}
                  <div className="rounded-2xl border border-dashed border-slate-200 py-4 text-center text-xs text-slate-500 flex items-center justify-center px-2">Fino a 75.000 € in base allo stipendio</div>
                </motion.div>
              )}
              {step === 2 && (
                <motion.div key="s2" {...slide} className="grid gap-2.5">
                  {DURATE.map((d) => (
                    <button key={d.m} data-testid={`hero-sim-durata-${d.m}`} onClick={() => { setMesi(d.m); setStep(3); }}
                      className="group flex items-center justify-between rounded-2xl border border-slate-200 bg-white px-5 py-4 hover:border-blue-500 hover:bg-blue-50 active:scale-[.99] transition-all">
                      <span><span className="block font-display font-bold text-lg text-slate-900">{d.l}</span><span className="block text-xs text-slate-500">{d.m} rate mensili</span></span>
                      <span className="font-mono font-bold text-blue-700 group-hover:scale-110 transition-transform">≈ {rata(importo, d.m).toLocaleString("it-IT")} €/mese</span>
                    </button>
                  ))}
                </motion.div>
              )}
              {step === 3 && (
                <motion.div key="s3" initial={{ opacity: 0, scale: 0.94 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}>
                  <div className="rounded-2xl bg-[#0B1220] text-white p-5 relative overflow-hidden">
                    <motion.div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-blue-600/40 blur-3xl" animate={{ scale: [1, 1.3, 1] }} transition={{ duration: 4, repeat: Infinity }} />
                    <div className="relative flex items-center gap-2 text-[11px] font-mono uppercase tracking-widest text-sky-300"><PartyPopper className="h-3.5 w-3.5" /> {profilo} · {importo.toLocaleString("it-IT")} € · {mesi} mesi</div>
                    <div className="relative font-display font-extrabold text-5xl sm:text-6xl tracking-tight mt-2" data-testid="hero-sim-rata">
                      <Counter value={r} /><span className="text-xl text-sky-300 font-semibold"> €/mese</span>
                    </div>
                    <div className="relative mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-300">
                      <span className="inline-flex items-center gap-1"><BadgeCheck className="h-3.5 w-3.5 text-emerald-400" /> Rata fissa per tutta la durata</span>
                      <span className="inline-flex items-center gap-1"><BadgeCheck className="h-3.5 w-3.5 text-emerald-400" /> Trattenuta in busta paga o pensione</span>
                    </div>
                  </div>
                  <button onClick={() => onStart({ importo, durata_mesi: mesi, profilo })} data-testid="hero-sim-cta"
                    className="mt-4 w-full h-12 rounded-full bg-blue-700 hover:bg-blue-600 text-white font-bold text-sm transition-all hover:-translate-y-0.5 shadow-[0_14px_30px_-12px_rgba(29,78,216,.8)]">
                    Sì, voglio questa rata → verifica in 60 secondi
                  </button>
                  <div className="mt-2 flex items-center justify-between">
                    <button onClick={() => { setStep(0); setProfilo(null); setImporto(null); setMesi(null); }} data-testid="hero-sim-reset" className="text-xs text-slate-500 hover:text-blue-700 underline-offset-2 hover:underline">Ricomincia</button>
                    <p className="text-[10px] text-slate-400">Esempio indicativo (TAEG {(TAEG * 100).toFixed(1)}%)</p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </div>
  );
}
