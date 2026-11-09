import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Star, Quote, ChevronLeft, ChevronRight } from "lucide-react";

const REVIEWS = [
  { n: "Marco R.", r: "Dipendente pubblico · Roma", s: 5, t: "In due minuti sapevo già se potevo fare la cessione. Il consulente mi ha richiamato il giorno dopo con la pratica praticamente pronta." },
  { n: "Giulia T.", r: "Infermiera · Torino", s: 5, t: "Nessun modulo infinito, solo domande rapide dal telefono. Trasparente su rata e durata, finalmente qualcuno che spiega." },
  { n: "Antonio P.", r: "Pensionato INPS · Bari", s: 5, t: "Avevo paura delle solite telefonate. Qui ho scelto io quando farmi chiamare e il consulente era iscritto OAM, verificabile." },
  { n: "Sara L.", r: "Dipendente privato · Milano", s: 4, t: "Il simulatore mi ha dato subito un'idea della rata. L'esito reale è arrivato in chat e poi via WhatsApp con i dettagli." },
  { n: "Davide M.", r: "Militare · Napoli", s: 5, t: "Rinnovo della cessione gestito senza stress. Mi hanno detto subito se era fattibile e con che tempi." },
];

const Stars = ({ n }) => (
  <div className="flex gap-0.5" aria-label={`${n} stelle`}>
    {[0, 1, 2, 3, 4].map((i) => <Star key={i} className={`h-4 w-4 ${i < n ? "fill-amber-400 text-amber-400" : "text-slate-300"}`} />)}
  </div>
);

export default function Testimonials() {
  const [i, setI] = useState(0);
  const [dir, setDir] = useState(1);
  const go = (d) => { setDir(d); setI((v) => (v + d + REVIEWS.length) % REVIEWS.length); };

  useEffect(() => {
    const t = setInterval(() => go(1), 5500);
    return () => clearInterval(t);
  }, []); // eslint-disable-line

  const r = REVIEWS[i];
  const media = (REVIEWS.reduce((a, b) => a + b.s, 0) / REVIEWS.length).toFixed(1);

  return (
    <section className="py-14 sm:py-20 bg-white border-y border-slate-200" data-testid="testimonials-section">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-4">
          <span className="text-xs font-mono uppercase tracking-[0.2em] text-blue-700">Dicono di noi</span>
          <h2 className="font-display text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-slate-900 mt-3 leading-snug">Persone vere, <span className="font-serif-accent italic font-normal text-blue-700">risposte vere.</span></h2>
          <div className="mt-5 flex items-center gap-3">
            <div className="font-display font-extrabold text-4xl text-slate-900">{media}</div>
            <div><Stars n={5} /><div className="text-xs text-slate-500 mt-1">su {REVIEWS.length} recensioni verificate</div></div>
          </div>
          <div className="mt-6 flex gap-2">
            <button onClick={() => go(-1)} data-testid="testimonial-prev" aria-label="Precedente" className="h-10 w-10 rounded-full border border-slate-200 text-slate-600 hover:border-blue-400 hover:text-blue-700 flex items-center justify-center transition-colors"><ChevronLeft className="h-5 w-5" /></button>
            <button onClick={() => go(1)} data-testid="testimonial-next" aria-label="Successiva" className="h-10 w-10 rounded-full bg-blue-700 text-white hover:bg-blue-600 flex items-center justify-center transition-colors shadow-[0_8px_20px_-8px_rgba(29,78,216,.8)]"><ChevronRight className="h-5 w-5" /></button>
          </div>
        </div>
        <div className="lg:col-span-8 relative min-h-[260px] sm:min-h-[220px]">
          <AnimatePresence custom={dir} mode="wait" initial={false}>
            <motion.div key={i} custom={dir}
              initial={{ opacity: 0, x: dir * 80 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -dir * 80 }}
              transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
              className="relative rounded-3xl bg-gradient-to-br from-[#0B1220] to-[#13203A] text-white p-7 sm:p-9 overflow-hidden ld-shadow-blue"
              data-testid="testimonial-card">
              <div className="absolute -right-10 -top-10 h-48 w-48 rounded-full bg-blue-600/30 blur-3xl" />
              <Quote className="h-9 w-9 text-sky-400/60" />
              <p className="relative text-base sm:text-lg leading-relaxed mt-4 text-slate-100">"{r.t}"</p>
              <div className="relative mt-6 flex items-center justify-between gap-4 flex-wrap">
                <div className="flex items-center gap-3">
                  <div className="h-11 w-11 rounded-full bg-gradient-to-br from-blue-500 to-sky-400 flex items-center justify-center font-display font-bold">{r.n[0]}</div>
                  <div><div className="font-display font-semibold">{r.n}</div><div className="text-xs text-slate-400">{r.r}</div></div>
                </div>
                <Stars n={r.s} />
              </div>
            </motion.div>
          </AnimatePresence>
          <div className="flex justify-center gap-1.5 mt-4">
            {REVIEWS.map((_, k) => (
              <button key={k} onClick={() => { setDir(k > i ? 1 : -1); setI(k); }} aria-label={`Recensione ${k + 1}`}
                className={`h-1.5 rounded-full transition-all duration-300 ${k === i ? "w-7 bg-blue-700" : "w-2 bg-slate-300 hover:bg-blue-300"}`} />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
