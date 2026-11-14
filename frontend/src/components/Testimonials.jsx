import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Star, ChevronLeft, ChevronRight } from "lucide-react";

const Stars = ({ n }) => (
  <div className="flex gap-0.5" aria-label={`${n} stelle`}>
    {["s1", "s2", "s3", "s4", "s5"].map((id, i) => <Star key={id} className={`h-3.5 w-3.5 ${i < n ? "fill-blue-700 text-blue-700" : "text-slate-300"}`} />)}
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
    const t = setInterval(() => go(1), 6000);
    return () => clearInterval(t);
  }, [len]); // eslint-disable-line

  if (!len) return null;
  const r = REVIEWS[Math.min(i, len - 1)];
  const media = (REVIEWS.reduce((a, b) => a + b.s, 0) / len).toFixed(1);

  return (
    <section className="py-24 sm:py-32 border-t border-slate-200 nb-mesh-soft" data-testid="testimonials-section">
      <div className="max-w-6xl mx-auto px-5 sm:px-8 grid lg:grid-cols-12 gap-12 items-start">
        <div className="lg:col-span-4">
          <span className="inline-flex items-center gap-2 text-[11px] font-medium uppercase tracking-[0.18em] text-blue-700"><span className="h-px w-6 bg-blue-700" /> Dicono di noi</span>
          <h2 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em] text-slate-900 mt-5 leading-tight">Persone vere, risposte vere.</h2>
          <div className="mt-8 flex items-end gap-4">
            <div className="font-display font-semibold text-5xl tracking-tight text-slate-900 tabular-nums">{media}</div>
            <div className="pb-1.5"><Stars n={5} /><div className="text-xs text-slate-500 mt-1">{len} recensioni verificate</div></div>
          </div>
          <div className="mt-8 flex gap-2">
            <button onClick={() => go(-1)} data-testid="testimonial-prev" aria-label="Precedente" className="h-9 w-9 rounded-xl border border-slate-200 text-slate-600 hover:border-slate-400 hover:text-slate-900 flex items-center justify-center transition-colors"><ChevronLeft className="h-4 w-4" /></button>
            <button onClick={() => go(1)} data-testid="testimonial-next" aria-label="Successiva" className="h-9 w-9 rounded-xl border border-slate-200 text-slate-600 hover:border-slate-400 hover:text-slate-900 flex items-center justify-center transition-colors"><ChevronRight className="h-4 w-4" /></button>
          </div>
        </div>
        <div className="lg:col-span-8 nb-glow">
          <div className="relative min-h-[200px]">
            <AnimatePresence custom={dir} mode="wait" initial={false}>
              <motion.figure key={i} custom={dir}
                initial={{ opacity: 0, x: dir * 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -dir * 24 }}
                transition={{ duration: 0.3, ease: "easeOut" }}
                className="rounded-xl nb-glass p-8 sm:p-10" data-testid="testimonial-card">
                <blockquote className="font-display text-xl sm:text-2xl leading-snug tracking-[-0.01em] text-slate-900 font-medium">“{r.t}”</blockquote>
                <figcaption className="mt-8 flex items-center justify-between gap-4 flex-wrap border-t border-slate-200 pt-5">
                  <div className="flex items-center gap-3">
                    <div className="h-9 w-9 rounded-xl bg-slate-100 text-slate-700 flex items-center justify-center font-display font-semibold text-sm">{r.n[0]}</div>
                    <div><div className="text-sm font-medium text-slate-900">{r.n}</div><div className="text-xs text-slate-500">{r.r}</div></div>
                  </div>
                  <Stars n={r.s} />
                </figcaption>
              </motion.figure>
            </AnimatePresence>
          </div>
          <div className="flex gap-1.5 mt-5">
            {REVIEWS.map((rv, k) => (
              <button key={`${rv.n}-${k}`} onClick={() => { setDir(k > i ? 1 : -1); setI(k); }} aria-label={`Recensione ${k + 1}`}
                className={`h-0.5 transition-all duration-300 ${k === i ? "w-8 bg-blue-700" : "w-4 bg-slate-200 hover:bg-slate-400"}`} />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
