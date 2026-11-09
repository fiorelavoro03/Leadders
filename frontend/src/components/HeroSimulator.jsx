import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ShieldCheck, Briefcase, Landmark, HeartHandshake, ChevronLeft, Check } from "lucide-react";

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
      const p = Math.min(1, (t - t0) / 600);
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
const STEP_TITLE = ["Chi sei?", "Quanto ti serve?", "In quanto tempo?", "La tua rata stimata"];
const slide = { initial: { opacity: 0, x: 16 }, animate: { opacity: 1, x: 0 }, exit: { opacity: 0, x: -16 }, transition: { duration: 0.22, ease: "easeOut" } };

const Opt = ({ onClick, testid, children, className = "" }) => (
  <button onClick={onClick} data-testid={testid}
    className={`group w-full text-left rounded-lg border border-slate-200 bg-white hover:border-blue-700 hover:bg-blue-50/40 active:bg-blue-50 transition-colors ${className}`}>
    {children}
  </button>
);

export default function HeroSimulator({ onStart }) {
  const [step, setStep] = useState(0);
  const [profilo, setProfilo] = useState(null);
  const [importo, setImporto] = useState(null);
  const [mesi, setMesi] = useState(null);
  const r = importo && mesi ? rata(importo, mesi) : 0;
  const back = () => setStep((s) => Math.max(0, s - 1));
  const reset = () => { setStep(0); setProfilo(null); setImporto(null); setMesi(null); };

  return (
    <div className="rounded-xl border border-slate-200 bg-white shadow-[0_1px_2px_rgba(15,23,42,.04),0_16px_48px_-24px_rgba(15,23,42,.18)]" data-testid="hero-simulator">
      <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200">
        <div className="text-[11px] font-medium uppercase tracking-[0.18em] text-slate-500">Simulatore rata</div>
        <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-500"><ShieldCheck className="h-3.5 w-3.5 text-blue-700" /> Gratis · Senza impegno</div>
      </div>

      <div className="px-6 pt-5">
        <div className="flex gap-1" data-testid="hero-sim-steps">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-0.5 flex-1 bg-slate-200 overflow-hidden">
              <motion.div className="h-full bg-blue-700" initial={false} animate={{ width: step > i ? "100%" : step === i ? "50%" : "0%" }} transition={{ duration: 0.35 }} />
            </div>
          ))}
        </div>
        <div className="mt-5 flex items-center gap-3 min-h-[32px]">
          {step > 0 && step < 3 && (
            <button onClick={back} data-testid="hero-sim-back" aria-label="Indietro" className="h-8 w-8 rounded-md border border-slate-200 text-slate-500 hover:text-slate-900 hover:border-slate-400 flex items-center justify-center transition-colors"><ChevronLeft className="h-4 w-4" /></button>
          )}
          <h3 className="font-display font-semibold text-xl text-slate-900 tracking-tight" data-testid="hero-sim-title">{STEP_TITLE[step]}</h3>
          <span className="ml-auto text-xs text-slate-400 tabular-nums">{step < 3 ? `${step + 1} / 3` : ""}</span>
        </div>
      </div>

      <div className="px-6 pb-6 pt-4 min-h-[300px]">
        <AnimatePresence mode="wait">
          {step === 0 && (
            <motion.div key="s0" {...slide} className="grid gap-2">
              {PROFILI.map((p) => (
                <Opt key={p.k} testid={`hero-sim-profilo-${p.k.toLowerCase().replace(/\s+/g, "-")}`} onClick={() => { setProfilo(p.k); setStep(1); }} className="px-4 py-3.5 flex items-center gap-4">
                  <p.icon className="h-5 w-5 text-slate-400 group-hover:text-blue-700 transition-colors" strokeWidth={1.75} />
                  <span className="flex-1"><span className="block text-[15px] font-medium text-slate-900">{p.k}</span><span className="block text-xs text-slate-500 font-light">{p.hint}</span></span>
                  <span className="text-slate-300 group-hover:text-blue-700 transition-colors">→</span>
                </Opt>
              ))}
            </motion.div>
          )}
          {step === 1 && (
            <motion.div key="s1" {...slide}>
              <div className="text-xs text-slate-500 mb-3">{profilo}</div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {IMPORTI.map((v) => (
                  <Opt key={v} testid={`hero-sim-importo-${v}`} onClick={() => { setImporto(v); setStep(2); }} className="py-4 text-center">
                    <span className="font-display font-semibold text-lg text-slate-900 tabular-nums">{v.toLocaleString("it-IT")} €</span>
                  </Opt>
                ))}
                <div className="rounded-lg border border-dashed border-slate-200 py-4 px-3 text-center text-xs text-slate-400 font-light flex items-center justify-center">Fino a 75.000 € in base al reddito</div>
              </div>
            </motion.div>
          )}
          {step === 2 && (
            <motion.div key="s2" {...slide}>
              <div className="text-xs text-slate-500 mb-3">{profilo} · {importo.toLocaleString("it-IT")} €</div>
              <div className="grid gap-2">
                {DURATE.map((d) => (
                  <Opt key={d.m} testid={`hero-sim-durata-${d.m}`} onClick={() => { setMesi(d.m); setStep(3); }} className="px-5 py-4 flex items-center justify-between">
                    <span><span className="block text-[15px] font-medium text-slate-900">{d.l}</span><span className="block text-xs text-slate-500 font-light">{d.m} rate mensili</span></span>
                    <span className="font-display font-semibold text-slate-900 tabular-nums">{rata(importo, d.m).toLocaleString("it-IT")} <span className="text-xs text-slate-500 font-normal">€/mese</span></span>
                  </Opt>
                ))}
              </div>
            </motion.div>
          )}
          {step === 3 && (
            <motion.div key="s3" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }}>
              <div className="rounded-lg border border-slate-200 p-5">
                <div className="text-xs text-slate-500">{profilo} · {importo.toLocaleString("it-IT")} € · {mesi} mesi</div>
                <div className="font-display font-semibold text-5xl tracking-[-0.03em] text-slate-900 mt-2 tabular-nums" data-testid="hero-sim-rata">
                  <Counter value={r} /><span className="text-lg text-slate-500 font-normal tracking-normal"> €/mese</span>
                </div>
                <ul className="mt-4 grid sm:grid-cols-2 gap-2 text-xs text-slate-600">
                  {["Rata fissa per tutta la durata", "Trattenuta in busta paga o pensione", "Esito verificato da consulente OAM", "Nessun costo per la verifica"].map((t) => (
                    <li key={t} className="flex items-center gap-2"><Check className="h-3.5 w-3.5 text-blue-700" /> {t}</li>
                  ))}
                </ul>
              </div>
              <button onClick={() => onStart({ importo, durata_mesi: mesi, profilo })} data-testid="hero-sim-cta"
                className="mt-4 w-full h-12 rounded-lg bg-blue-700 hover:bg-blue-800 text-white font-medium text-[15px] transition-colors">
                Verifica la fattibilità in 60 secondi
              </button>
              <div className="mt-3 flex items-center justify-between">
                <button onClick={reset} data-testid="hero-sim-reset" className="text-xs text-slate-500 hover:text-slate-900 underline underline-offset-2">Ricomincia</button>
                <p className="text-[11px] text-slate-400">Stima indicativa · TAEG {(TAEG * 100).toFixed(1)}%</p>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
