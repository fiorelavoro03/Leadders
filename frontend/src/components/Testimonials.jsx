import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Star, Quote, ChevronLeft, ChevronRight } from "lucide-react";


const Stars = ({ n }) => (
  <div className="flex gap-0.5" aria-label={`${n} stelle`}>
    {[0, 1, 2, 3, 4].map((i) => <Star key={i} className={`h-4 w-4 ${i < n ? "fill-amber-400 text-amber-400" : "text-slate-300"}`} />)}
  </div>
);

export default function Testimonials({ reviews = [] }) {
  const REVIEWS = reviews.map((r) => ({ n: r.nome || "Cliente", r: r.ruolo || "", s: r.stelle || 5, t: r.testo }));
  const [i, setI] = useState(0);
  const [dir, setDir] = useState(1);
  const len = REVIEWS.length;
  const go = (d) => { setDir(d); setI((v) => (v + d + len) % len); };

  useEffect(() => {
    if (len < 2) return;
    const t = setInterval(() => go(1), 5500);
    return () => clearInterval(t);
  }, [len]); // eslint-disable-line

  if (!len) return null;
  const r = REVIEWS[Math.min(i, len - 1)];
  const media = (REVIEWS.reduce((a, b) => a + b.s, 0) / REVIEWS.length).toFixed(1);

  return (
    <section className="py-14 sm:py-20 bg-gradient-to-br from-blue-700 via-blue-600 to-sky-500 text-white relative overflow-hidden" data-testid="testimonials-section">
      <div className="absolute inset-0 ld-grid opacity-40" />
      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-4">
          <span className="text-xs font-mono uppercase tracking-[0.2em] text-sky-100">Dicono di noi</span>
          <h2 className="font-display text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-white mt-3 leading-snug">Persone vere, <span className="font-extrabold text-sky-200">risposte vere.</span></h2>
          <div className="mt-5 flex items-center gap-3">
            <div className="font-display font-extrabold text-4xl text-white">{media}</div>
            <div><Stars n={5} /><div className="text-xs text-blue-100 mt-1">su {REVIEWS.length} recensioni verificate</div></div>
          </div>
          <div className="mt-6 flex gap-2">
            <button onClick={() => go(-1)} data-testid="testimonial-prev" aria-label="Precedente" className="h-10 w-10 rounded-full border border-white/30 text-white hover:bg-white/15 flex items-center justify-center transition-colors"><ChevronLeft className="h-5 w-5" /></button>
            <button onClick={() => go(1)} data-testid="testimonial-next" aria-label="Successiva" className="h-10 w-10 rounded-full bg-white text-blue-700 hover:bg-blue-50 flex items-center justify-center transition-colors shadow-lg"><ChevronRight className="h-5 w-5" /></button>
          </div>
        </div>
        <div className="lg:col-span-8 relative min-h-[260px] sm:min-h-[220px]">
          <AnimatePresence custom={dir} mode="wait" initial={false}>
            <motion.div key={i} custom={dir}
              initial={{ opacity: 0, x: dir * 80 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -dir * 80 }}
              transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
              className="relative rounded-3xl bg-white text-slate-900 p-7 sm:p-9 overflow-hidden shadow-[0_30px_80px_-30px_rgba(0,0,0,.5)]"
              data-testid="testimonial-card">
              <div className="absolute -right-10 -top-10 h-48 w-48 rounded-full bg-blue-200/50 blur-3xl" />
              <Quote className="h-9 w-9 text-blue-300" />
              <p className="relative text-base sm:text-lg leading-relaxed mt-4 text-slate-800">"{r.t}"</p>
              <div className="relative mt-6 flex items-center justify-between gap-4 flex-wrap">
                <div className="flex items-center gap-3">
                  <div className="h-11 w-11 rounded-full bg-gradient-to-br from-blue-600 to-sky-400 text-white flex items-center justify-center font-display font-bold">{r.n[0]}</div>
                  <div><div className="font-display font-semibold text-slate-900">{r.n}</div><div className="text-xs text-slate-500">{r.r}</div></div>
                </div>
                <Stars n={r.s} />
              </div>
            </motion.div>
          </AnimatePresence>
          <div className="flex justify-center gap-1.5 mt-4">
            {REVIEWS.map((_, k) => (
              <button key={k} onClick={() => { setDir(k > i ? 1 : -1); setI(k); }} aria-label={`Recensione ${k + 1}`}
                className={`h-1.5 rounded-full transition-all duration-300 ${k === i ? "w-7 bg-white" : "w-2 bg-white/40 hover:bg-white/70"}`} />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
