import { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Zap, Scale, Users2, ArrowRight, CheckCircle2,
  Lock, TrendingUp, Building2, LayoutDashboard, Mail, Phone, Landmark, Fingerprint,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import Chat from "@/components/Chat";
import HeroSimulator from "@/components/HeroSimulator";
import Testimonials from "@/components/Testimonials";
import { LOGO } from "@/lib/brand";
import { getPublicSettings } from "@/lib/api";

const MEETING = "https://images.unsplash.com/photo-1551135049-8a33b5883817?crop=entropy&cs=srgb&fm=jpg&q=80&w=1200";

const DEFAULT_LANDING = {
  badge: "La legalità come infrastruttura", titolo: "Scopri in", titolo_evidenziato: "60 secondi",
  titolo_coda: "se puoi accedere alla cessione del quinto",
  sottotitolo: "Valutazione algoritmica trasparente, consenso esplicito e tutela garantita. Nessuna intermediazione opaca: solo un percorso chiaro verso un consulente iscritto OAM.",
  cta: "Inizia la verifica gratuita", cta_nota: "Gratis · Senza impegno · GDPR compliant",
  chat_titolo: "Parla con il nostro assistente",
  chat_sottotitolo: "Niente moduli freddi: un assistente intelligente ti guida con poche domande e calcola in tempo reale la tua fattibilità, inclusi rinnovi ed estensioni dei finanziamenti in corso.",
  visione_titolo: "Non vendiamo lead. Costruiamo il primo sistema creditizio regolamentato d'Europa.",
  footer_testo: "Il servizio si limita alla trasmissione dei dati a partner finanziari autorizzati e non costituisce erogazione diretta di credito. Dati trattati ai sensi del GDPR UE 2016/679.",
  contatto_email: "", contatto_telefono: "",
};

const REVEAL = { hidden: { opacity: 0, y: 24 }, show: { opacity: 1, y: 0, transition: { duration: 0.7, ease: [0.22, 1, 0.36, 1] } } };
const fade = (d = 0) => ({ initial: { opacity: 0, y: 22 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true, margin: "-60px" }, transition: { duration: 0.6, delay: d, ease: [0.22, 1, 0.36, 1] } });

const STEPS = [
  { n: "01", t: "Rispondi con un tocco", d: "Niente moduli: domande brevi con risposte rapide, pensate per non farti perdere tempo." },
  { n: "02", t: "Esito in tempo reale", d: "Il motore di qualificazione calcola rata massima, importo ottenibile e criticità." },
  { n: "03", t: "Un consulente OAM ti richiama", d: "Solo operatori regolamentati, con la tua scheda già completa. Nessun passaggio di mano." },
];

export default function Home() {
  const quizRef = useRef(null);
  const [L, setL] = useState(DEFAULT_LANDING);
  const [assistantName, setAssistantName] = useState("Assistente Leadders");
  const [prefill, setPrefill] = useState(null);
  const [chatKey, setChatKey] = useState(0);
  const [reviews, setReviews] = useState([]);

  useEffect(() => {
    getPublicSettings().then((s) => {
      setL({ ...DEFAULT_LANDING, ...s.landing });
      if (s.chatbot?.nome_assistente) setAssistantName(s.chatbot.nome_assistente);
      setReviews(s.recensioni || []);
    }).catch(() => {});
  }, []);

  const scrollToQuiz = () => quizRef.current?.scrollIntoView({ behavior: "smooth" });
  const startFromSimulator = (data) => { setPrefill(data); setChatKey((k) => k + 1); scrollToQuiz(); };

  return (
    <div className="min-h-screen ld-paper text-slate-900">
      {/* Nav */}
      <header className="sticky top-0 z-50 bg-white/85 backdrop-blur-xl border-b border-blue-200/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img src={LOGO} alt="Leadders" className="h-8 w-auto" data-testid="nav-logo" />
            <span className="hidden sm:flex items-center gap-1.5 text-[11px] font-mono uppercase tracking-[0.2em] text-slate-500 border-l border-slate-200 pl-3">
              <span className="h-1.5 w-1.5 rounded-full bg-blue-600 shadow-[0_0_12px_2px_rgba(37,99,235,.5)]" /> Sistema attivo
            </span>
          </div>
          <nav className="flex items-center gap-1 sm:gap-2">
            <Button data-testid="nav-dashboard-link" asChild variant="ghost" size="sm" className="gap-2 text-slate-600 hover:text-blue-700 hover:bg-blue-50">
              <Link to="/dashboard"><LayoutDashboard className="h-4 w-4" /><span className="hidden sm:inline">Area consulenti</span></Link>
            </Button>
            <Button data-testid="nav-quiz-button" size="sm" onClick={scrollToQuiz}
              className="rounded-full bg-blue-700 hover:bg-blue-600 text-white font-semibold px-5 shadow-[0_8px_24px_-10px_rgba(29,78,216,.7)]">Verifica gratuita</Button>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 ld-grid-light" />
        <motion.div className="absolute -top-40 left-1/3 h-[520px] w-[720px] rounded-full bg-blue-500/25 blur-[140px]"
          animate={{ x: [0, 60, 0], y: [0, 30, 0] }} transition={{ duration: 18, repeat: Infinity, ease: "easeInOut" }} />
        <motion.div className="absolute top-32 right-[-10%] h-[420px] w-[420px] rounded-full bg-sky-400/30 blur-[120px]"
          animate={{ x: [0, -50, 0], y: [0, 40, 0] }} transition={{ duration: 14, repeat: Infinity, ease: "easeInOut" }} />
        <motion.div className="absolute bottom-0 left-[-5%] h-[360px] w-[360px] rounded-full bg-indigo-400/20 blur-[120px]"
          animate={{ x: [0, 40, 0], y: [0, -40, 0] }} transition={{ duration: 16, repeat: Infinity, ease: "easeInOut" }} />
        <div className="absolute inset-0 pointer-events-none" aria-hidden>
          {[["12%", "18%", 0], ["28%", "72%", 1.2], ["58%", "8%", 2.1], ["80%", "60%", 0.6], ["45%", "90%", 1.7]].map(([t, l, d], i) => (
            <motion.span key={i} className="absolute h-2 w-2 rounded-full bg-blue-500/60 shadow-[0_0_14px_3px_rgba(59,130,246,.45)]"
              style={{ top: t, left: l }} animate={{ y: [0, -22, 0], opacity: [0.3, 1, 0.3] }}
              transition={{ duration: 5 + i, repeat: Infinity, delay: d, ease: "easeInOut" }} />
          ))}
        </div>
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-14 sm:pt-24 sm:pb-24 grid lg:grid-cols-12 gap-10 lg:gap-8 items-center">
          <motion.div initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.12 } } }} className="lg:col-span-7">
            <motion.div variants={REVEAL} className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-white/80 backdrop-blur px-4 py-1.5 mb-7 shadow-sm">
              <span className="relative flex h-2.5 w-2.5"><span className="absolute inline-flex h-full w-full rounded-full bg-blue-500 opacity-75 animate-ping" /><span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-blue-600" /></span>
              <span className="text-xs font-semibold tracking-wide text-blue-800" data-testid="hero-badge">{L.badge}</span>
            </motion.div>
            <motion.h1 variants={REVEAL} data-testid="hero-title" className="font-display text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 leading-[1.04]">
              {L.titolo} <span className="relative inline-block font-extrabold text-blue-gradient">
                {L.titolo_evidenziato}
                <motion.svg viewBox="0 0 200 12" className="absolute -bottom-1 left-0 w-full h-3 text-sky-400" fill="none">
                  <motion.path d="M2 9 C 50 2, 150 2, 198 8" stroke="currentColor" strokeWidth="3" strokeLinecap="round"
                    initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.9, delay: 0.7 }} />
                </motion.svg>
              </span> {L.titolo_coda}
            </motion.h1>
            <motion.p variants={REVEAL} data-testid="hero-subtitle" className="text-base sm:text-lg text-slate-600 mt-7 max-w-xl leading-relaxed">{L.sottotitolo}</motion.p>
            <motion.div variants={REVEAL} className="flex flex-col sm:flex-row sm:items-center gap-4 mt-9">
              <Button data-testid="hero-cta-button" size="lg" onClick={scrollToQuiz}
                className="group relative overflow-hidden rounded-full bg-blue-700 hover:bg-blue-600 text-white text-base px-8 h-14 gap-2 font-bold shadow-[0_16px_40px_-12px_rgba(29,78,216,.7)] transition-transform hover:-translate-y-0.5">
                <span className="absolute inset-0 -translate-x-full group-hover:translate-x-full transition-transform duration-700 bg-gradient-to-r from-transparent via-white/25 to-transparent" />
                {L.cta} <ArrowRight className="h-5 w-5 transition-transform group-hover:translate-x-1" />
              </Button>
              <div className="flex items-center gap-2 text-slate-600 text-sm">
                <CheckCircle2 className="h-5 w-5 text-blue-600" /> {L.cta_nota}
              </div>
            </motion.div>
            <motion.div variants={REVEAL} className="mt-12 grid grid-cols-3 gap-3 max-w-lg">
              {[["20%", "rata massima sul netto", "from-blue-600 to-blue-800"], ["120", "mesi di durata", "from-sky-400 to-blue-600"], ["< 24h", "richiamo consulente", "from-indigo-500 to-blue-700"]].map(([v, l, g], i) => (
                <motion.div key={l} whileHover={{ y: -4 }} className="relative rounded-2xl bg-white border border-blue-100 p-3.5 shadow-[0_10px_30px_-18px_rgba(29,78,216,.6)] overflow-hidden">
                  <div className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${g}`} />
                  <div className={`font-display font-extrabold text-xl sm:text-2xl tracking-tight bg-gradient-to-r ${g} bg-clip-text text-transparent`}>{v}</div>
                  <div className="text-[10px] sm:text-[11px] uppercase tracking-wider text-slate-500 mt-1 leading-tight">{l}</div>
                </motion.div>
              ))}
            </motion.div>
          </motion.div>

          <motion.div initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.8, delay: 0.15 }} className="lg:col-span-5 relative mt-6 lg:mt-0">
            <HeroSimulator onStart={startFromSimulator} />
          </motion.div>
        </div>
      </section>

      {/* Trust bar */}
      <section className="bg-blue-700 text-white relative overflow-hidden">
        <div className="absolute inset-0 ld-grid opacity-60" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 grid grid-cols-2 lg:grid-cols-4 gap-6">
          {[
            { icon: Zap, t: "Risposta < 30s", d: "Speed-to-lead imbattibile" },
            { icon: Fingerprint, t: "Consenso GDPR", d: "Separato e tracciato" },
            { icon: Landmark, t: "Conforme OAM", d: "Consulenti regolamentati" },
            { icon: TrendingUp, t: "Scoring trasparente", d: "Ogni decisione spiegabile" },
          ].map((f, i) => (
            <motion.div key={f.t} {...fade(i * 0.07)} className="flex items-start gap-3">
              <div className="h-9 w-9 rounded-lg bg-white/15 border border-white/20 text-white flex items-center justify-center shrink-0"><f.icon className="h-[18px] w-[18px]" /></div>
              <div>
                <div className="font-display font-semibold text-white text-sm sm:text-base">{f.t}</div>
                <div className="text-xs sm:text-sm text-blue-100">{f.d}</div>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Steps */}
      <section className="py-16 sm:py-24 bg-[#0A1F4E] text-white relative overflow-hidden">
        <div className="absolute -left-40 top-10 h-[400px] w-[400px] rounded-full bg-blue-500/30 blur-[120px]" />
        <div className="absolute right-0 bottom-0 h-[300px] w-[500px] rounded-full bg-sky-400/20 blur-[120px]" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-10 items-start">
          <motion.div {...fade()} className="lg:col-span-4">
            <span className="text-xs font-mono uppercase tracking-[0.2em] text-sky-300">Come funziona</span>
            <h2 className="font-display text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-white mt-3 leading-snug">Tre passaggi. <span className="font-extrabold text-sky-300">Zero attese.</span></h2>
            <p className="text-blue-100/80 mt-4 leading-relaxed">Ogni domanda ha un motivo e ogni esito una spiegazione. È così che si costruisce fiducia nel credito.</p>
          </motion.div>
          <div className="lg:col-span-8 grid sm:grid-cols-3 gap-4">
            {STEPS.map((s, i) => (
              <motion.div key={s.n} {...fade(i * 0.1)} whileHover={{ y: -4 }} className="rounded-2xl p-6 bg-white text-slate-900 shadow-[0_24px_60px_-30px_rgba(0,0,0,.6)] relative overflow-hidden">
                <div className="absolute top-0 inset-x-0 h-1 bg-gradient-to-r from-blue-700 to-sky-400" />
                <div className="font-display font-extrabold text-blue-700 text-3xl">{s.n}</div>
                <h3 className="font-display text-lg font-semibold text-slate-900 mt-3">{s.t}</h3>
                <p className="text-sm text-slate-600 mt-2 leading-relaxed">{s.d}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <Testimonials reviews={reviews} />

      {/* Quiz section */}
      <section ref={quizRef} className="relative py-16 sm:py-24 scroll-mt-16 overflow-hidden bg-[#0A1F4E] text-white">
        <div className="absolute inset-0 ld-grid" />
        <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 h-[600px] w-[900px] rounded-full bg-blue-600/20 blur-[140px]" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div {...fade()} className="text-center mb-10 max-w-2xl mx-auto">
            <span className="text-xs font-mono uppercase tracking-[0.2em] text-sky-300">Verifica gratuita</span>
            <h2 data-testid="chat-section-title" className="font-display text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-white mt-3">{L.chat_titolo}</h2>
            <p className="text-slate-400 mt-3">{L.chat_sottotitolo}</p>
          </motion.div>
          <Chat key={chatKey} assistantName={assistantName} prefill={prefill} />
        </div>
      </section>

      {/* Vision */}
      <section className="py-16 sm:py-24 relative bg-gradient-to-b from-[#DCE8FB] to-[#C9DBF7]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-8 items-stretch">
          <motion.div {...fade()} className="lg:col-span-5 relative rounded-3xl overflow-hidden min-h-[320px] ld-ring-blue ld-shadow-blue">
            <img src={MEETING} alt="" className="absolute inset-0 w-full h-full object-cover" />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0A1F4E] via-[#0A1F4E]/60 to-transparent" />
            <div className="absolute bottom-0 p-7">
              <span className="text-xs font-mono uppercase tracking-[0.2em] text-sky-300">La visione</span>
              <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-white mt-2 leading-snug">{L.visione_titolo}</h2>
            </div>
          </motion.div>
          <div className="lg:col-span-7 grid sm:grid-cols-3 lg:grid-cols-1 gap-4">
            {[
              { icon: Users2, t: "Il cittadino", d: "Da bersaglio a soggetto tutelato: consenso tracciato, percorso chiaro, nessuno viene abbandonato." },
              { icon: Building2, t: "Il consulente", d: "Da zona grigia a operatore regolamentato: CRM, scoring, pipeline e follow-up automatici." },
              { icon: Scale, t: "Il sistema Paese", d: "Banche con pratiche conformi, mercato tracciabile, AI usata per proteggere, non discriminare." },
            ].map((c, i) => (
              <motion.div key={c.t} {...fade(i * 0.1)} className="ld-card-light rounded-2xl p-6 flex gap-4 items-start">
                <div className="h-11 w-11 rounded-xl bg-blue-700 text-white flex items-center justify-center shrink-0 shadow-[0_8px_20px_-8px_rgba(29,78,216,.8)]"><c.icon className="h-5 w-5" /></div>
                <div>
                  <h3 className="font-display text-lg font-semibold text-slate-900">{c.t}</h3>
                  <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">{c.d}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-10 bg-[#0A1F4E] text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex flex-col items-center sm:items-start gap-2">
            <div className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-sky-300" />
              <span className="font-display font-bold text-white">Leadders</span>
            </div>
            {(L.contatto_email || L.contatto_telefono) && (
              <div className="flex flex-wrap gap-4 text-xs text-blue-100/80" data-testid="footer-contacts">
                {L.contatto_email && <a href={`mailto:${L.contatto_email}`} className="inline-flex items-center gap-1 hover:text-white"><Mail className="h-3.5 w-3.5" />{L.contatto_email}</a>}
                {L.contatto_telefono && <a href={`tel:${L.contatto_telefono}`} className="inline-flex items-center gap-1 hover:text-white"><Phone className="h-3.5 w-3.5" />{L.contatto_telefono}</a>}
              </div>
            )}
          </div>
          <p className="text-xs text-blue-100/70 text-center sm:text-right max-w-xl leading-relaxed">{L.footer_testo} <Link to="/cookie-policy" className="underline hover:text-white" data-testid="footer-cookie-link">Cookie Policy</Link></p>
        </div>
      </footer>
    </div>
  );
}
