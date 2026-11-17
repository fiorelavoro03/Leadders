import { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Zap, Scale, Users2, ArrowRight, Lock, TrendingUp, Building2, LayoutDashboard, Mail, Phone, Landmark, Fingerprint, ShieldCheck,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import Chat from "@/components/Chat";
import HeroSimulator from "@/components/HeroSimulator";
import Testimonials from "@/components/Testimonials";
import { LOGO } from "@/lib/brand";
import { LegalFooter } from "@/components/LegalFooter";
import { getPublicSettings } from "@/lib/api";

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

const REVEAL = { hidden: { opacity: 0, y: 14 }, show: { opacity: 1, y: 0, transition: { duration: 0.55, ease: [0.22, 1, 0.36, 1] } } };
const fade = (d = 0) => ({ initial: { opacity: 0, y: 14 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true, margin: "-60px" }, transition: { duration: 0.5, delay: d, ease: [0.22, 1, 0.36, 1] } });

const STEPS = [
  { n: "01", t: "Rispondi con un tocco", d: "Niente moduli: domande brevi con risposte rapide, pensate per non farti perdere tempo." },
  { n: "02", t: "Esito in tempo reale", d: "Il motore di qualificazione calcola rata massima, importo ottenibile e criticità." },
  { n: "03", t: "Un consulente OAM ti richiama", d: "Solo operatori regolamentati, con la tua scheda già completa. Nessun passaggio di mano." },
];

const Eyebrow = ({ children, className = "" }) => (
  <span className={`inline-flex items-center gap-2 text-[11px] font-medium uppercase tracking-[0.18em] text-blue-700 ${className}`}>
    <span className="h-px w-6 bg-blue-700" /> {children}
  </span>
);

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
    <div className="min-h-screen bg-white text-slate-900 antialiased [overflow-x:clip]">
      {/* Nav */}
      <header className="sticky top-0 z-50 bg-white/75 backdrop-blur-xl border-b border-slate-200/80">
        <div className="max-w-6xl mx-auto px-5 sm:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <img src={LOGO} alt="Leadders" className="h-7 w-auto" data-testid="nav-logo" />
            <span className="hidden sm:inline-flex items-center gap-2 text-[11px] font-medium text-slate-500 border-l border-slate-200 pl-4">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> Sistemi operativi
            </span>
          </div>
          <nav className="flex items-center gap-2">
            <Button data-testid="nav-dashboard-link" asChild variant="ghost" size="sm" className="gap-2 text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-xl">
              <Link to="/dashboard"><LayoutDashboard className="h-4 w-4" /><span className="hidden sm:inline">Area consulenti</span></Link>
            </Button>
            <Button data-testid="nav-quiz-button" size="sm" onClick={scrollToQuiz} className="rounded-xl nb-btn text-white font-medium px-4">Verifica gratuita</Button>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="border-b border-slate-200 nb-mesh relative overflow-hidden">
        <div className="max-w-6xl mx-auto px-5 sm:px-8 pt-20 pb-20 sm:pt-28 sm:pb-28 grid lg:grid-cols-12 gap-14 lg:gap-10 items-start">
          <motion.div initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.1 } } }} className="lg:col-span-6 lg:pt-6">
            <motion.div variants={REVEAL}><Eyebrow><span data-testid="hero-badge">{L.badge}</span></Eyebrow></motion.div>
            <motion.h1 variants={REVEAL} data-testid="hero-title" className="font-display text-4xl sm:text-5xl lg:text-6xl font-bold tracking-[-0.03em] text-slate-900 leading-[1.05] mt-6">
              {L.titolo} <span className="text-blue-700">{L.titolo_evidenziato}</span> {L.titolo_coda}
            </motion.h1>
            <motion.p variants={REVEAL} data-testid="hero-subtitle" className="text-base sm:text-lg text-slate-500 font-light mt-7 max-w-lg leading-relaxed">{L.sottotitolo}</motion.p>
            <motion.div variants={REVEAL} className="flex flex-col sm:flex-row sm:items-center gap-4 mt-10">
              <Button data-testid="hero-cta-button" size="lg" onClick={scrollToQuiz}
                className="rounded-xl nb-btn text-white text-[15px] px-7 h-12 gap-2 font-medium">
                {L.cta} <ArrowRight className="h-4 w-4" />
              </Button>
              <span className="text-sm text-slate-500">{L.cta_nota}</span>
            </motion.div>
            <motion.dl variants={REVEAL} className="mt-16 grid grid-cols-3 gap-8 border-t border-slate-200 pt-8">
              {[["20%", "Rata massima sul netto"], ["120", "Mesi di durata"], ["< 24h", "Richiamo consulente"]].map(([v, l]) => (
                <div key={l}>
                  <dt className="text-[11px] uppercase tracking-wider text-slate-500 font-medium">{l}</dt>
                  <dd className="font-display font-semibold text-2xl sm:text-3xl tracking-tight text-slate-900 mt-1 tabular-nums">{v}</dd>
                </div>
              ))}
            </motion.dl>
          </motion.div>

          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 0.15 }} className="lg:col-span-6 nb-glow">
            <HeroSimulator onStart={startFromSimulator} />
          </motion.div>
        </div>
      </section>

      {/* Trust strip */}
      <section className="bg-slate-50/70 backdrop-blur border-b border-slate-200">
        <div className="max-w-6xl mx-auto px-5 sm:px-8 py-6 grid grid-cols-2 lg:grid-cols-4 gap-x-8 gap-y-5">
          {[
            { icon: Zap, t: "Risposta < 30 s", d: "Speed-to-lead" },
            { icon: Fingerprint, t: "Consenso GDPR", d: "Separato e tracciato" },
            { icon: Landmark, t: "Conforme OAM", d: "Consulenti regolamentati" },
            { icon: TrendingUp, t: "Scoring trasparente", d: "Ogni decisione spiegabile" },
          ].map((f, i) => (
            <motion.div key={f.t} {...fade(i * 0.05)} className="flex items-center gap-3">
              <f.icon className="h-4 w-4 text-blue-700 shrink-0" strokeWidth={1.75} />
              <div className="leading-tight">
                <div className="text-sm font-medium text-slate-900">{f.t}</div>
                <div className="text-xs text-slate-500">{f.d}</div>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Steps */}
      <section className="py-28 sm:py-40">
        <div className="max-w-6xl mx-auto px-5 sm:px-8 grid lg:grid-cols-12 gap-16 items-start">
          <motion.div {...fade()} className="lg:col-span-4">
            <Eyebrow>Come funziona</Eyebrow>
            <h2 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em] text-slate-900 mt-5 leading-tight">Tre passaggi. Zero attese.</h2>
            <p className="text-slate-500 font-light mt-5 leading-relaxed">Ogni domanda ha un motivo e ogni esito una spiegazione. È così che si costruisce fiducia nel credito.</p>
          </motion.div>
          <div className="lg:col-span-8 grid sm:grid-cols-3 gap-5">
            {STEPS.map((s, i) => (
              <motion.div key={s.n} {...fade(i * 0.08)} className="nb-glass rounded-xl p-7 sm:p-8">
                <div className="text-[11px] font-medium text-blue-700 tracking-[0.18em] tabular-nums">{s.n}</div>
                <h3 className="font-display text-xl font-semibold tracking-[-0.01em] text-slate-900 mt-8 leading-snug">{s.t}</h3>
                <p className="text-sm text-slate-500 font-light mt-4 leading-relaxed">{s.d}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <Testimonials reviews={reviews} />

      {/* Chat */}
      <section ref={quizRef} className="py-24 sm:py-32 scroll-mt-16 bg-slate-50 border-y border-slate-200 nb-mesh relative overflow-hidden">
        <div className="max-w-6xl mx-auto px-5 sm:px-8">
          <motion.div {...fade()} className="max-w-xl mb-12">
            <Eyebrow>Verifica gratuita</Eyebrow>
            <h2 data-testid="chat-section-title" className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em] text-slate-900 mt-5">{L.chat_titolo}</h2>
            <p className="text-slate-500 font-light mt-4 leading-relaxed">{L.chat_sottotitolo}</p>
          </motion.div>
          <div className="nb-glow"><Chat key={chatKey} assistantName={assistantName} prefill={prefill} /></div>
        </div>
      </section>

      {/* Vision */}
      <section className="py-28 sm:py-40 nb-mesh-soft">
        <div className="max-w-6xl mx-auto px-5 sm:px-8 grid lg:grid-cols-12 gap-12">
          <motion.div {...fade()} className="lg:col-span-5">
            <Eyebrow>La visione</Eyebrow>
            <h2 className="font-display text-3xl sm:text-4xl font-bold tracking-[-0.02em] text-slate-900 mt-5 leading-tight">{L.visione_titolo}</h2>
            <div className="mt-10 grid grid-cols-2 gap-6 border-t border-slate-200 pt-8">
              {[["OAM", "Iscrizione verificata"], ["GDPR", "UE 2016/679"], ["TLS 1.3", "Cifratura dati"], ["2FA", "Accesso consulenti"]].map(([v, l]) => (
                <div key={v}><div className="font-display font-semibold text-slate-900 text-xl tracking-tight">{v}</div><div className="text-xs text-slate-500 mt-0.5">{l}</div></div>
              ))}
            </div>
          </motion.div>
          <div className="lg:col-span-7 grid gap-6 lg:pt-10">
            {[
              { icon: Users2, t: "Il cittadino", d: "Da bersaglio a soggetto tutelato: consenso tracciato, percorso chiaro, nessuno viene abbandonato." },
              { icon: Building2, t: "Il consulente", d: "Da zona grigia a operatore regolamentato: CRM, scoring, pipeline e follow-up automatici." },
              { icon: Scale, t: "Il sistema Paese", d: "Banche con pratiche conformi, mercato tracciabile, AI usata per proteggere, non discriminare." },
            ].map((c, i) => (
              <motion.div key={c.t} {...fade(i * 0.08)} className="nb-glass rounded-xl p-8 sm:p-9 grid sm:grid-cols-[auto_1fr] gap-6 items-start">
                <div className="flex items-center gap-4 sm:block"><div className="h-11 w-11 rounded-xl border border-slate-200 bg-white text-blue-700 flex items-center justify-center shrink-0"><c.icon className="h-5 w-5" strokeWidth={1.75} /></div><span className="sm:hidden text-[11px] uppercase tracking-[0.18em] text-blue-700 font-medium">0{i + 1}</span></div>
                <div>
                  <div className="hidden sm:block text-[11px] uppercase tracking-[0.18em] text-blue-700 font-medium">0{i + 1}</div>
                  <h3 className="font-display text-2xl font-semibold tracking-[-0.02em] text-slate-900 sm:mt-2">{c.t}</h3>
                  <p className="text-[15px] text-slate-500 font-light mt-3 leading-relaxed max-w-prose">{c.d}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 py-12">
        <div className="max-w-6xl mx-auto px-5 sm:px-8 flex flex-col sm:flex-row items-start justify-between gap-8">
          <div className="space-y-3">
            <img src={LOGO} alt="Leadders" className="h-6 w-auto" />
            <div className="flex items-center gap-2 text-xs text-slate-500"><ShieldCheck className="h-3.5 w-3.5 text-blue-700" /> Piattaforma conforme OAM · GDPR</div>
            {(L.contatto_email || L.contatto_telefono) && (
              <div className="flex flex-wrap gap-4 text-xs text-slate-500" data-testid="footer-contacts">
                {L.contatto_email && <a href={`mailto:${L.contatto_email}`} className="inline-flex items-center gap-1 hover:text-blue-700"><Mail className="h-3.5 w-3.5" />{L.contatto_email}</a>}
                {L.contatto_telefono && <a href={`tel:${L.contatto_telefono}`} className="inline-flex items-center gap-1 hover:text-blue-700"><Phone className="h-3.5 w-3.5" />{L.contatto_telefono}</a>}
              </div>
            )}
          </div>
          <p className="text-xs text-slate-500 font-light sm:text-right max-w-xl leading-relaxed">{L.footer_testo} <Link to="/cookie-policy" className="underline underline-offset-2 hover:text-blue-700" data-testid="footer-cookie-link">Cookie Policy</Link></p>
        </div>
        <div className="max-w-6xl mx-auto px-5 sm:px-8 mt-8 pt-6 border-t border-slate-200"><LegalFooter /></div>
      </footer>
    </div>
  );
}
