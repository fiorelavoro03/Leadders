import { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ShieldCheck, Zap, Scale, Users2, ArrowRight, CheckCircle2,
  Lock, TrendingUp, Building2, LayoutDashboard, Mail, Phone, Sparkles, Landmark, Fingerprint,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import Chat from "@/components/Chat";
import { LOGO } from "@/lib/brand";
import { getPublicSettings } from "@/lib/api";

const HERO = "https://images.unsplash.com/photo-1515703944563-dbcfbf121b3d?crop=entropy&cs=srgb&fm=jpg&q=85&w=1600";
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

  useEffect(() => {
    getPublicSettings().then((s) => {
      setL({ ...DEFAULT_LANDING, ...s.landing });
      if (s.chatbot?.nome_assistente) setAssistantName(s.chatbot.nome_assistente);
    }).catch(() => {});
  }, []);

  const scrollToQuiz = () => quizRef.current?.scrollIntoView({ behavior: "smooth" });

  return (
    <div className="min-h-screen ld-obsidian text-slate-100 selection:bg-emerald-500/30">
      {/* Nav */}
      <header className="sticky top-0 z-50 ld-glass border-b border-white/[0.06]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img src={LOGO} alt="Leadders" className="h-8 w-auto brightness-0 invert" data-testid="nav-logo" />
            <span className="hidden sm:flex items-center gap-1.5 text-[11px] font-mono uppercase tracking-[0.2em] text-slate-400 border-l border-white/10 pl-3">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_12px_2px_rgba(52,211,153,.6)]" /> Sistema attivo
            </span>
          </div>
          <nav className="flex items-center gap-1 sm:gap-2">
            <Button data-testid="nav-dashboard-link" asChild variant="ghost" size="sm" className="gap-2 text-slate-300 hover:text-white hover:bg-white/5">
              <Link to="/dashboard"><LayoutDashboard className="h-4 w-4" /><span className="hidden sm:inline">Area consulenti</span></Link>
            </Button>
            <Button data-testid="nav-quiz-button" size="sm" onClick={scrollToQuiz}
              className="rounded-full bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold px-5">Verifica gratuita</Button>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 ld-grid" />
        <div className="absolute -top-40 left-1/2 -translate-x-1/2 h-[520px] w-[900px] rounded-full bg-emerald-500/15 blur-[140px]" />
        <div className="absolute top-40 right-[-10%] h-[360px] w-[360px] rounded-full bg-amber-400/10 blur-[120px]" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-14 sm:pt-24 sm:pb-24 grid lg:grid-cols-12 gap-10 lg:gap-8 items-center">
          <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }} className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-400/25 bg-emerald-400/10 px-4 py-1.5 mb-7">
              <ShieldCheck className="h-4 w-4 text-emerald-300" />
              <span className="text-xs font-semibold tracking-wide text-emerald-200" data-testid="hero-badge">{L.badge}</span>
            </div>
            <h1 data-testid="hero-title" className="font-display text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-[1.04]">
              {L.titolo} <span className="font-serif-accent italic font-normal text-emerald-gradient">{L.titolo_evidenziato}</span> {L.titolo_coda}
            </h1>
            <p data-testid="hero-subtitle" className="text-base sm:text-lg text-slate-400 mt-7 max-w-xl leading-relaxed">{L.sottotitolo}</p>
            <div className="flex flex-col sm:flex-row sm:items-center gap-4 mt-9">
              <Button data-testid="hero-cta-button" size="lg" onClick={scrollToQuiz}
                className="rounded-full bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-base px-8 h-14 gap-2 font-bold shadow-[0_12px_40px_-10px_rgba(16,185,129,.7)] transition-transform hover:-translate-y-0.5">
                {L.cta} <ArrowRight className="h-5 w-5" />
              </Button>
              <div className="flex items-center gap-2 text-slate-400 text-sm">
                <CheckCircle2 className="h-5 w-5 text-emerald-400" /> {L.cta_nota}
              </div>
            </div>
            <div className="mt-12 grid grid-cols-3 gap-4 max-w-md">
              {[["20%", "rata massima sul netto"], ["120", "mesi di durata"], ["< 24h", "richiamo consulente"]].map(([v, l]) => (
                <div key={l} className="border-l border-white/10 pl-3">
                  <div className="font-mono font-bold text-xl sm:text-2xl text-white tracking-tight">{v}</div>
                  <div className="text-[11px] uppercase tracking-wider text-slate-500 mt-0.5 leading-tight">{l}</div>
                </div>
              ))}
            </div>
          </motion.div>

          <motion.div initial={{ opacity: 0, x: 30 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.8, delay: 0.15 }} className="lg:col-span-5 relative">
            <div className="relative rounded-3xl overflow-hidden ld-ring ld-shadow aspect-[4/5] sm:aspect-[5/6] max-h-[520px] w-full">
              <img src={HERO} alt="" className="absolute inset-0 w-full h-full object-cover opacity-70" />
              <div className="absolute inset-0 bg-gradient-to-t from-[#0A0D14] via-[#0A0D14]/40 to-transparent" />
              <div className="absolute bottom-0 left-0 right-0 p-6 space-y-3">
                <div className="ld-glass rounded-2xl p-4 flex items-center gap-3 ld-float">
                  <div className="h-10 w-10 rounded-xl bg-emerald-500/20 text-emerald-300 flex items-center justify-center"><Sparkles className="h-5 w-5" /></div>
                  <div className="min-w-0">
                    <div className="text-[11px] font-mono uppercase tracking-widest text-slate-400">Esito in tempo reale</div>
                    <div className="font-display font-semibold text-white truncate">Qualificato · rata max 340 €/mese</div>
                  </div>
                </div>
                <div className="flex gap-2 flex-wrap">
                  {["Consenso GDPR", "Consulenti OAM", "Scoring spiegabile"].map((t) => (
                    <span key={t} className="text-[11px] font-medium px-2.5 py-1 rounded-full bg-white/5 border border-white/10 text-slate-300">{t}</span>
                  ))}
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Trust bar */}
      <section className="border-y border-white/[0.06] bg-[#0C1019]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 grid grid-cols-2 lg:grid-cols-4 gap-6">
          {[
            { icon: Zap, t: "Risposta < 30s", d: "Speed-to-lead imbattibile" },
            { icon: Fingerprint, t: "Consenso GDPR", d: "Separato e tracciato" },
            { icon: Landmark, t: "Conforme OAM", d: "Consulenti regolamentati" },
            { icon: TrendingUp, t: "Scoring trasparente", d: "Ogni decisione spiegabile" },
          ].map((f, i) => (
            <motion.div key={f.t} {...fade(i * 0.07)} className="flex items-start gap-3">
              <div className="h-9 w-9 rounded-lg bg-emerald-500/10 border border-emerald-400/20 text-emerald-300 flex items-center justify-center shrink-0"><f.icon className="h-4.5 w-4.5 h-[18px] w-[18px]" /></div>
              <div>
                <div className="font-display font-semibold text-white text-sm sm:text-base">{f.t}</div>
                <div className="text-xs sm:text-sm text-slate-500">{f.d}</div>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Steps */}
      <section className="py-16 sm:py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-10 items-start">
          <motion.div {...fade()} className="lg:col-span-4">
            <span className="text-xs font-mono uppercase tracking-[0.2em] text-emerald-300">Come funziona</span>
            <h2 className="font-display text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-white mt-3 leading-snug">Tre passaggi. <span className="font-serif-accent italic font-normal text-slate-300">Zero attese.</span></h2>
            <p className="text-slate-400 mt-4 leading-relaxed">Ogni domanda ha un motivo e ogni esito una spiegazione. È così che si costruisce fiducia nel credito.</p>
          </motion.div>
          <div className="lg:col-span-8 grid sm:grid-cols-3 gap-4">
            {STEPS.map((s, i) => (
              <motion.div key={s.n} {...fade(i * 0.1)} className="ld-card-dark rounded-2xl p-6 transition-colors">
                <div className="font-mono text-emerald-400/80 text-sm">{s.n}</div>
                <h3 className="font-display text-lg font-semibold text-white mt-4">{s.t}</h3>
                <p className="text-sm text-slate-400 mt-2 leading-relaxed">{s.d}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Quiz section */}
      <section ref={quizRef} className="relative py-16 sm:py-24 scroll-mt-16 overflow-hidden">
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-emerald-400/40 to-transparent" />
        <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 h-[600px] w-[600px] rounded-full bg-emerald-500/10 blur-[140px]" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div {...fade()} className="text-center mb-10 max-w-2xl mx-auto">
            <span className="text-xs font-mono uppercase tracking-[0.2em] text-emerald-300">Verifica gratuita</span>
            <h2 data-testid="chat-section-title" className="font-display text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-white mt-3">{L.chat_titolo}</h2>
            <p className="text-slate-400 mt-3">{L.chat_sottotitolo}</p>
          </motion.div>
          <Chat assistantName={assistantName} />
        </div>
      </section>

      {/* Vision */}
      <section className="py-16 sm:py-24 relative">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-12 gap-8 items-stretch">
          <motion.div {...fade()} className="lg:col-span-5 relative rounded-3xl overflow-hidden min-h-[320px] ld-ring">
            <img src={MEETING} alt="" className="absolute inset-0 w-full h-full object-cover opacity-60" />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0A0D14] via-[#0A0D14]/30 to-transparent" />
            <div className="absolute bottom-0 p-7">
              <span className="text-xs font-mono uppercase tracking-[0.2em] text-emerald-300">La visione</span>
              <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-white mt-2 leading-snug">{L.visione_titolo}</h2>
            </div>
          </motion.div>
          <div className="lg:col-span-7 grid sm:grid-cols-3 lg:grid-cols-1 gap-4">
            {[
              { icon: Users2, t: "Il cittadino", d: "Da bersaglio a soggetto tutelato: consenso tracciato, percorso chiaro, nessuno viene abbandonato." },
              { icon: Building2, t: "Il consulente", d: "Da zona grigia a operatore regolamentato: CRM, scoring, pipeline e follow-up automatici." },
              { icon: Scale, t: "Il sistema Paese", d: "Banche con pratiche conformi, mercato tracciabile, AI usata per proteggere, non discriminare." },
            ].map((c, i) => (
              <motion.div key={c.t} {...fade(i * 0.1)} className="ld-card-dark rounded-2xl p-6 flex gap-4 items-start transition-colors">
                <div className="h-11 w-11 rounded-xl bg-amber-400/10 border border-amber-400/20 text-amber-300 flex items-center justify-center shrink-0"><c.icon className="h-5 w-5" /></div>
                <div>
                  <h3 className="font-display text-lg font-semibold text-white">{c.t}</h3>
                  <p className="text-sm text-slate-400 mt-1.5 leading-relaxed">{c.d}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/[0.06] py-10 bg-[#07090E]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex flex-col items-center sm:items-start gap-2">
            <div className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-emerald-400" />
              <span className="font-display font-bold text-white">Leadders</span>
            </div>
            {(L.contatto_email || L.contatto_telefono) && (
              <div className="flex flex-wrap gap-4 text-xs text-slate-500" data-testid="footer-contacts">
                {L.contatto_email && <a href={`mailto:${L.contatto_email}`} className="inline-flex items-center gap-1 hover:text-white"><Mail className="h-3.5 w-3.5" />{L.contatto_email}</a>}
                {L.contatto_telefono && <a href={`tel:${L.contatto_telefono}`} className="inline-flex items-center gap-1 hover:text-white"><Phone className="h-3.5 w-3.5" />{L.contatto_telefono}</a>}
              </div>
            )}
          </div>
          <p className="text-xs text-slate-500 text-center sm:text-right max-w-xl leading-relaxed">{L.footer_testo} <Link to="/cookie-policy" className="underline hover:text-slate-300" data-testid="footer-cookie-link">Cookie Policy</Link></p>
        </div>
      </footer>
    </div>
  );
}
