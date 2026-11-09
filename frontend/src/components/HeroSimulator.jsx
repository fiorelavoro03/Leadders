import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sparkles, ShieldCheck, Clock3, BadgeCheck } from "lucide-react";

const TAEG = 0.075;
const rata = (importo, mesi) => {
  const i = TAEG / 12;
  return Math.round((importo * i) / (1 - Math.pow(1 + i, -mesi)));
};

const Counter = ({ value }) => {
  const [v, setV] = useState(value);
  useEffect(() => {
    const from = v, to = value, t0 = performance.now();
    let raf;
    const tick = (t) => {
      const p = Math.min(1, (t - t0) / 450);
      setV(Math.round(from + (to - from) * (1 - Math.pow(1 - p, 3))));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]); // eslint-disable-line
  return <>{v.toLocaleString("it-IT")}</>;
};

const PROFILI = [
  { k: "Dipendente pubblico", c: "bg-blue-700" },
  { k: "Dipendente privato", c: "bg-sky-500" },
  { k: "Pensionato", c: "bg-indigo-600" },
];

export default function HeroSimulator({ onStart }) {
  const [importo, setImporto] = useState(25000);
  const [mesi, setMesi] = useState(120);
  const [profilo, setProfilo] = useState(0);
  const r = rata(importo, mesi);
  const nettoMin = Math.ceil(r * 5 / 50) * 50;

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
        <div className="p-6 sm:p-7">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-[11px] font-mono uppercase tracking-[0.2em] text-blue-700">
              <Sparkles className="h-3.5 w-3.5" /> Simulatore istantaneo
            </div>
            <span className="text-[10px] font-mono text-slate-400">TAEG indicativo {(TAEG * 100).toFixed(1)}%</span>
          </div>

          <div className="mt-5 flex gap-1.5 flex-wrap" data-testid="hero-sim-profili">
            {PROFILI.map((p, i) => (
              <button key={p.k} onClick={() => setProfilo(i)} data-testid={`hero-sim-profilo-${i}`}
                className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition-all duration-200 ${profilo === i ? `${p.c} text-white border-transparent shadow-md scale-[1.03]` : "bg-slate-50 border-slate-200 text-slate-600 hover:border-blue-300"}`}>
                {p.k}
              </button>
            ))}
          </div>

          <div className="mt-6 space-y-5">
            <Slider label="Importo richiesto" value={importo} min={5000} max={75000} step={1000} onChange={setImporto}
              fmt={(v) => `${v.toLocaleString("it-IT")} €`} testid="hero-sim-importo" />
            <Slider label="Durata" value={mesi} min={24} max={120} step={12} onChange={setMesi}
              fmt={(v) => `${v} mesi`} testid="hero-sim-mesi" />
          </div>

          <div className="mt-6 rounded-2xl bg-[#0B1220] text-white p-5 relative overflow-hidden">
            <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-blue-600/30 blur-3xl" />
            <div className="relative flex items-end justify-between gap-4">
              <div>
                <div className="text-[11px] font-mono uppercase tracking-widest text-slate-400">Rata stimata</div>
                <div className="font-display font-extrabold text-4xl sm:text-5xl tracking-tight mt-1" data-testid="hero-sim-rata">
                  <Counter value={r} /><span className="text-xl text-sky-300 font-semibold"> €/mese</span>
                </div>
              </div>
              <AnimatePresence mode="wait">
                <motion.div key={nettoMin} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }}
                  className="text-right shrink-0">
                  <div className="text-[10px] font-mono uppercase tracking-widest text-slate-400">Netto minimo</div>
                  <div className="font-mono font-bold text-sky-300">{nettoMin.toLocaleString("it-IT")} €</div>
                </motion.div>
              </AnimatePresence>
            </div>
            <div className="relative mt-3 flex items-center gap-1.5 text-[11px] text-slate-400">
              <BadgeCheck className="h-3.5 w-3.5 text-emerald-400" /> Entro il limite del quinto dello stipendio
            </div>
          </div>

          <button onClick={() => onStart({ importo, durata_mesi: mesi, profilo: PROFILI[profilo].k })} data-testid="hero-sim-cta"
            className="mt-4 w-full h-12 rounded-full bg-blue-700 hover:bg-blue-600 text-white font-bold text-sm transition-all hover:-translate-y-0.5 shadow-[0_14px_30px_-12px_rgba(29,78,216,.8)]">
            Verifica la tua fattibilità reale →
          </button>
          <p className="text-[10px] text-slate-400 text-center mt-2">Stima indicativa, non costituisce offerta. L'esito reale dipende dalla verifica.</p>
        </div>
      </div>
    </div>
  );
}

const Slider = ({ label, value, min, max, step, onChange, fmt, testid }) => {
  const pct = ((value - min) / (max - min)) * 100;
  return (
    <div>
      <div className="flex justify-between items-baseline mb-2">
        <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">{label}</span>
        <span className="font-mono font-bold text-slate-900">{fmt(value)}</span>
      </div>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))}
        data-testid={testid} className="ld-range w-full"
        style={{ background: `linear-gradient(90deg,#1D4ED8 ${pct}%,#E2E8F0 ${pct}%)` }} />
    </div>
  );
};
