import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowLeft, ArrowRight, Check, Loader2 } from "lucide-react";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/checkbox";
import {
  CIALDINI, FINALITA, CATEGORIE, SOTTO_PUBBLICO, AREE, DIPENDENTI, FORME,
  NETTO, FINANZIAMENTI, IMPORTI, CONTRATTI, CIG_TIPI,
  CRIT_INVALIDITA, CRIT_DISCIPLINARE, CRIT_INPS, CRIT_MULTE,
} from "@/data/quiz";
import { submitQuiz } from "@/lib/api";
import { toast } from "sonner";

const TOTAL = 8;

const OptionCard = ({ selected, onClick, title, desc, testid }) => (
  <button
    data-testid={testid}
    onClick={onClick}
    className={`w-full text-left rounded-xl border-2 p-4 sm:p-5 transition-all duration-200 group
      ${selected
        ? "border-accent bg-accent/5 shadow-[0_0_0_3px_rgba(217,119,6,0.12)]"
        : "border-border bg-card hover:border-accent/50 hover:-translate-y-0.5"}`}
  >
    <div className="flex items-center justify-between gap-3">
      <div>
        <div className="font-display font-semibold text-primary text-base sm:text-lg">{title}</div>
        {desc && <div className="text-sm text-muted-foreground mt-0.5">{desc}</div>}
      </div>
      <div className={`shrink-0 h-6 w-6 rounded-full border-2 flex items-center justify-center transition-colors
        ${selected ? "border-accent bg-accent text-white" : "border-border group-hover:border-accent/50"}`}>
        {selected && <Check className="h-4 w-4" strokeWidth={3} />}
      </div>
    </div>
  </button>
);

const StepHeader = ({ principle, title, question }) => {
  const c = CIALDINI[principle];
  const Icon = c.icon;
  return (
    <div className="mb-7">
      <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1.5 mb-4">
        <Icon className="h-4 w-4" style={{ color: c.color }} />
        <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">{c.label}</span>
      </div>
      <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-primary leading-tight">{question}</h2>
      {title && <p className="text-muted-foreground mt-2">{title}</p>}
    </div>
  );
};

export default function Quiz({ onComplete }) {
  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [d, setD] = useState({
    finalita: null, categoria: null, sotto_categoria: null,
    azienda: { area: null, dipendenti: null, forma: null, nome: "", settore_edile: false },
    netto_fascia: null, finanziamenti: null, importo: null, contrattuale: null,
    cig: { tipo: null, data_fine: "" },
    criticita: { invalidita: "nessuna", disciplinare: "nessuno", inps: "nessuna", multe: "nessuna", oblio_oncologico: false },
    contatto: { nome: "", telefono: "", email: "", anno_nascita: "" },
    gdpr_consenso: false, gdpr_cessione: false,
  });

  const set = (patch) => setD((p) => ({ ...p, ...patch }));
  const setAz = (patch) => setD((p) => ({ ...p, azienda: { ...p.azienda, ...patch } }));
  const setCrit = (patch) => setD((p) => ({ ...p, criticita: { ...p.criticita, ...patch } }));
  const setContatto = (patch) => setD((p) => ({ ...p, contatto: { ...p.contatto, ...patch } }));

  const canNext = () => {
    switch (step) {
      case 0: return !!d.finalita;
      case 1:
        if (!d.categoria) return false;
        if (d.categoria === "pubblico") return !!d.sotto_categoria;
        if (d.categoria === "privato")
          return !!d.azienda.area && !!d.azienda.dipendenti && !!d.azienda.forma;
        return true;
      case 2: return !!d.netto_fascia;
      case 3: return !!d.finanziamenti;
      case 4: return !!d.importo;
      case 5:
        if (!d.contrattuale) return false;
        if (d.contrattuale === "cig") return !!d.cig.tipo;
        return true;
      case 6: return true; // criticità opzionali
      case 7:
        return d.contatto.nome && d.contatto.telefono && d.contatto.email &&
          d.gdpr_consenso && d.gdpr_cessione;
      default: return false;
    }
  };

  const next = () => setStep((s) => Math.min(s + 1, TOTAL - 1));
  const back = () => setStep((s) => Math.max(s - 1, 0));

  const submit = async () => {
    setLoading(true);
    try {
      const result = await submitQuiz(d);
      onComplete(result);
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Errore durante l'invio");
    } finally {
      setLoading(false);
    }
  };

  const steps = [
    // 0 — Finalità
    <div key="s0">
      <StepHeader principle="finalita" title="Scegli l'obiettivo più vicino a te" question="A cosa ti serve la liquidità?" />
      <div className="grid gap-3">
        {FINALITA.map((o, i) => (
          <OptionCard key={o.v} testid={`quiz-finalita-${o.v}`} title={o.l} desc={o.d}
            selected={d.finalita === o.v} onClick={() => set({ finalita: o.v })} />
        ))}
      </div>
    </div>,
    // 1 — Categoria + sub
    <div key="s1">
      <StepHeader principle="categoria" title="La categoria determina la velocità e le condizioni" question="Qual è la tua categoria lavorativa?" />
      <div className="grid gap-3">
        {CATEGORIE.map((o) => (
          <OptionCard key={o.v} testid={`quiz-categoria-${o.v}`} title={o.l} desc={o.d}
            selected={d.categoria === o.v}
            onClick={() => set({ categoria: o.v, sotto_categoria: null })} />
        ))}
      </div>
      {d.categoria === "pubblico" && (
        <div className="mt-5 p-4 rounded-xl bg-secondary/60 border border-border">
          <p className="text-sm font-semibold text-primary mb-3">Specifica l'ente</p>
          <div className="grid sm:grid-cols-2 gap-2">
            {SOTTO_PUBBLICO.map((o) => (
              <OptionCard key={o.v} testid={`quiz-sub-${o.v}`} title={o.l}
                selected={d.sotto_categoria === o.v} onClick={() => set({ sotto_categoria: o.v })} />
            ))}
          </div>
        </div>
      )}
      {d.categoria === "privato" && (
        <div className="mt-5 p-4 rounded-xl bg-secondary/60 border border-border space-y-4">
          <div>
            <p className="text-sm font-semibold text-primary mb-2">Dove si trova la tua azienda?</p>
            <div className="grid grid-cols-3 gap-2">
              {AREE.map((o) => (
                <OptionCard key={o.v} testid={`quiz-area-${o.v}`} title={o.l}
                  selected={d.azienda.area === o.v} onClick={() => setAz({ area: o.v })} />
              ))}
            </div>
          </div>
          <div>
            <p className="text-sm font-semibold text-primary mb-2">Quanti dipendenti ha?</p>
            <div className="grid gap-2">
              {DIPENDENTI.map((o) => (
                <OptionCard key={o.v} testid={`quiz-dip-${o.v}`} title={o.l} desc={o.d}
                  selected={d.azienda.dipendenti === o.v} onClick={() => setAz({ dipendenti: o.v })} />
              ))}
            </div>
          </div>
          <div>
            <p className="text-sm font-semibold text-primary mb-2">Forma giuridica</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {FORME.map((o) => (
                <OptionCard key={o.v} testid={`quiz-forma-${o.v}`} title={o.l}
                  selected={d.azienda.forma === o.v} onClick={() => setAz({ forma: o.v })} />
              ))}
            </div>
          </div>
          <label className="flex items-center gap-3 cursor-pointer pt-1">
            <Checkbox data-testid="quiz-settore-edile" checked={d.azienda.settore_edile}
              onCheckedChange={(v) => setAz({ settore_edile: !!v })} />
            <span className="text-sm text-primary">Settore edilizia / Cassa Edile (ATECO F)</span>
          </label>
          <Input data-testid="quiz-azienda-nome" placeholder="Nome azienda (facoltativo)"
            value={d.azienda.nome} onChange={(e) => setAz({ nome: e.target.value })} />
        </div>
      )}
    </div>,
    // 2 — Netto
    <div key="s2">
      <StepHeader principle="netto" title="Il reddito netto è la base del calcolo del quinto" question="Qual è il tuo netto mensile?" />
      <div className="grid gap-3">
        {NETTO.map((o) => (
          <OptionCard key={o.v} testid={`quiz-netto-${o.v}`} title={o.l}
            selected={d.netto_fascia === o.v} onClick={() => set({ netto_fascia: o.v })} />
        ))}
      </div>
    </div>,
    // 3 — Finanziamenti
    <div key="s3">
      <StepHeader principle="finanziamenti" title="La legge consente massimo 2 trattenute" question="Hai finanziamenti già attivi in busta paga?" />
      <div className="grid gap-3">
        {FINANZIAMENTI.map((o) => (
          <OptionCard key={o.v} testid={`quiz-fin-${o.v}`} title={o.l} desc={o.d}
            selected={d.finanziamenti === o.v} onClick={() => set({ finanziamenti: o.v })} />
        ))}
      </div>
    </div>,
    // 4 — Importo
    <div key="s4">
      <StepHeader principle="importo" title="Molti clienti ottengono più di quanto pensano" question="Quanta liquidità ti serve?" />
      <div className="grid gap-3">
        {IMPORTI.map((o) => (
          <OptionCard key={o.v} testid={`quiz-importo-${o.v}`} title={o.l}
            selected={d.importo === o.v} onClick={() => set({ importo: o.v })} />
        ))}
      </div>
    </div>,
    // 5 — Contratto
    <div key="s5">
      <StepHeader principle="contrattuale" title="La situazione contrattuale influisce sulla fattibilità" question="Qual è la tua situazione contrattuale?" />
      <div className="grid gap-3">
        {CONTRATTI.map((o) => (
          <OptionCard key={o.v} testid={`quiz-contr-${o.v}`} title={o.l} desc={o.d}
            selected={d.contrattuale === o.v} onClick={() => set({ contrattuale: o.v })} />
        ))}
      </div>
      {d.contrattuale === "cig" && (
        <div className="mt-5 p-4 rounded-xl bg-secondary/60 border border-border space-y-3">
          <p className="text-sm font-semibold text-primary">Tipo di Cassa Integrazione</p>
          <div className="grid gap-2">
            {CIG_TIPI.map((o) => (
              <OptionCard key={o.v} testid={`quiz-cig-${o.v}`} title={o.l}
                selected={d.cig.tipo === o.v} onClick={() => set({ cig: { ...d.cig, tipo: o.v } })} />
            ))}
          </div>
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-1">Data prevista di rientro (facoltativa)</p>
            <Input data-testid="quiz-cig-data" type="month"
              value={d.cig.data_fine} onChange={(e) => set({ cig: { ...d.cig, data_fine: e.target.value } })} />
          </div>
        </div>
      )}
    </div>,
    // 6 — Criticità
    <div key="s6">
      <StepHeader principle="contrattuale" title="Trasparenza totale: ci permette di tutelarti davvero" question="Rientri in una di queste condizioni?" />
      <div className="space-y-5">
        <CritGroup label="Invalidità" testPrefix="inval" options={CRIT_INVALIDITA}
          value={d.criticita.invalidita} onChange={(v) => setCrit({ invalidita: v })} />
        <CritGroup label="Provvedimenti disciplinari" testPrefix="disc" options={CRIT_DISCIPLINARE}
          value={d.criticita.disciplinare} onChange={(v) => setCrit({ disciplinare: v })} />
        <CritGroup label="Situazione INPS" testPrefix="inps" options={CRIT_INPS}
          value={d.criticita.inps} onChange={(v) => setCrit({ inps: v })} />
        <CritGroup label="Trattenute / multe" testPrefix="multe" options={CRIT_MULTE}
          value={d.criticita.multe} onChange={(v) => setCrit({ multe: v })} />
        <label className="flex items-center gap-3 cursor-pointer p-3 rounded-xl bg-emerald-50 border border-emerald-200">
          <Checkbox data-testid="quiz-oblio" checked={d.criticita.oblio_oncologico}
            onCheckedChange={(v) => setCrit({ oblio_oncologico: !!v })} />
          <span className="text-sm text-emerald-800 font-medium">Oblio oncologico: guarigione da oltre 10 anni (sblocco assicurativo)</span>
        </label>
      </div>
    </div>,
    // 7 — Contatto + GDPR
    <div key="s7">
      <StepHeader principle="contatto" title="Riceverai la simulazione entro 48h" question="Dove ti inviamo la tua simulazione?" />
      <div className="grid gap-3">
        <Input data-testid="quiz-nome" placeholder="Nome e cognome"
          value={d.contatto.nome} onChange={(e) => setContatto({ nome: e.target.value })} />
        <div className="grid sm:grid-cols-2 gap-3">
          <Input data-testid="quiz-telefono" placeholder="Telefono cellulare"
            value={d.contatto.telefono} onChange={(e) => setContatto({ telefono: e.target.value })} />
          <Input data-testid="quiz-anno" placeholder="Anno di nascita"
            value={d.contatto.anno_nascita} onChange={(e) => setContatto({ anno_nascita: e.target.value })} />
        </div>
        <Input data-testid="quiz-email" type="email" placeholder="Email"
          value={d.contatto.email} onChange={(e) => setContatto({ email: e.target.value })} />
      </div>
      <div className="mt-5 space-y-3">
        <label className="flex items-start gap-3 cursor-pointer">
          <Checkbox data-testid="gdpr-consent-1" className="mt-0.5" checked={d.gdpr_consenso}
            onCheckedChange={(v) => set({ gdpr_consenso: !!v })} />
          <span className="text-sm text-muted-foreground">Accetto l'informativa Privacy ai sensi del GDPR UE 2016/679 per il calcolo di fattibilità creditizia.</span>
        </label>
        <label className="flex items-start gap-3 cursor-pointer">
          <Checkbox data-testid="gdpr-consent-2" className="mt-0.5" checked={d.gdpr_cessione}
            onCheckedChange={(v) => set({ gdpr_cessione: !!v })} />
          <span className="text-sm text-muted-foreground">Consento la trasmissione trasparente dei soli dati qualificati a un consulente finanziario iscritto OAM.</span>
        </label>
      </div>
    </div>,
  ];

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="mb-6">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
            Passo {step + 1} di {TOTAL}
          </span>
          <span className="font-mono text-sm text-accent font-bold">{Math.round(((step + 1) / TOTAL) * 100)}%</span>
        </div>
        <Progress data-testid="quiz-progress" value={((step + 1) / TOTAL) * 100} className="h-2" />
      </div>

      <div className="bg-card rounded-2xl border border-border shadow-xl shadow-slate-200/40 p-6 sm:p-9">
        <AnimatePresence mode="wait">
          <motion.div key={step}
            initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.28, ease: "easeOut" }}>
            {steps[step]}
          </motion.div>
        </AnimatePresence>

        <div className="flex items-center justify-between mt-8 pt-6 border-t border-border">
          <Button data-testid="quiz-back-button" variant="ghost" onClick={back} disabled={step === 0}
            className="gap-2 disabled:opacity-0">
            <ArrowLeft className="h-4 w-4" /> Indietro
          </Button>
          {step < TOTAL - 1 ? (
            <Button data-testid="quiz-next-button" onClick={next} disabled={!canNext()}
              className="gap-2 bg-primary hover:bg-primary/90 text-primary-foreground px-6">
              Continua <ArrowRight className="h-4 w-4" />
            </Button>
          ) : (
            <Button data-testid="quiz-submit-button" onClick={submit} disabled={!canNext() || loading}
              className="gap-2 bg-accent hover:bg-accent/90 text-white px-6 font-semibold">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              MOSTRAMI LA MIA SIMULAZIONE
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}

const CritGroup = ({ label, options, value, onChange, testPrefix }) => (
  <div>
    <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2">{label}</p>
    <div className="flex flex-wrap gap-2">
      {options.map((o) => (
        <button key={o.v} data-testid={`quiz-${testPrefix}-${o.v}`} onClick={() => onChange(o.v)}
          className={`px-3 py-2 rounded-lg text-sm border-2 transition-all
            ${value === o.v ? "border-accent bg-accent/5 text-primary font-medium" : "border-border bg-card text-muted-foreground hover:border-accent/40"}`}>
          {o.l}
        </button>
      ))}
    </div>
  </div>
);
