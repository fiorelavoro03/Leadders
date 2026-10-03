import { useState, useEffect } from "react";
import { Save, Loader2, Globe, Bot, SlidersHorizontal } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { getSettings, saveSettings } from "@/lib/api";
import { toast } from "sonner";

const LANDING_FIELDS = [
  ["badge", "Badge sopra il titolo"], ["titolo", "Titolo (parte iniziale)"],
  ["titolo_evidenziato", "Titolo (parola evidenziata)"], ["titolo_coda", "Titolo (parte finale)"],
  ["sottotitolo", "Sottotitolo", true], ["cta", "Testo bottone principale"], ["cta_nota", "Nota accanto al bottone"],
  ["chat_titolo", "Titolo sezione chat"], ["chat_sottotitolo", "Sottotitolo sezione chat", true],
  ["visione_titolo", "Titolo sezione visione", true], ["footer_testo", "Testo footer", true],
  ["contatto_email", "Email di contatto"], ["contatto_telefono", "Telefono di contatto"],
];
const CHATBOT_FIELDS = [
  ["nome_assistente", "Nome dell'assistente"], ["saluto", "Messaggio di benvenuto", true],
  ["tono", "Tono"], ["max_frasi", "Max frasi per messaggio", false, "number"],
  ["istruzioni_extra", "Istruzioni aggiuntive per il chatbot (regole, prodotti, promozioni...)", true],
];
const SOGLIE_FIELDS = [
  ["netto_minimo", "Netto minimo (€)"], ["minimo_vitale", "Minimo vitale (€)"],
  ["quinto_ratio", "Quota massima rata (0.20 = 20%)"], ["rata_minima", "Rata minima (€)"],
];

const Field = ({ section, k, label, multi, type, value, onChange }) => (
  <div>
    <label className="text-xs font-bold uppercase tracking-wider text-slate-400">{label}</label>
    {multi ? (
      <Textarea data-testid={`setting-${section}-${k}`} value={value ?? ""} rows={3}
        onChange={(e) => onChange(section, k, e.target.value)}
        className="mt-1 bg-slate-950 border-white/10 text-white" />
    ) : (
      <Input data-testid={`setting-${section}-${k}`} value={value ?? ""} type={type || "text"} step="any"
        onChange={(e) => onChange(section, k, type === "number" ? Number(e.target.value) : e.target.value)}
        className="mt-1 bg-slate-950 border-white/10 text-white" />
    )}
  </div>
);

const Section = ({ icon: Icon, title, desc, children }) => (
  <div className="rounded-xl bg-slate-900 border border-white/10 p-6 space-y-4">
    <div className="flex items-center gap-2">
      <Icon className="h-5 w-5 text-accent" />
      <div>
        <h3 className="font-display font-semibold text-white">{title}</h3>
        <p className="text-xs text-slate-400">{desc}</p>
      </div>
    </div>
    {children}
  </div>
);

export default function SettingsPanel({ isAdmin }) {
  const [data, setData] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => { getSettings().then(setData).catch(() => toast.error("Impossibile caricare le impostazioni")); }, []);

  const onChange = (section, k, v) => setData((d) => ({ ...d, [section]: { ...d[section], [k]: v } }));

  const save = async () => {
    setSaving(true);
    try {
      const saved = await saveSettings(data);
      setData(saved);
      toast.success("Impostazioni salvate: sito e chatbot aggiornati");
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Salvataggio non riuscito");
    } finally {
      setSaving(false);
    }
  };

  if (!data) return <div className="py-16 flex justify-center"><Loader2 className="h-6 w-6 animate-spin text-accent" /></div>;

  return (
    <div data-testid="settings-panel" className="space-y-6">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">Modifica testi del sito e comportamento del chatbot: le modifiche sono attive subito, senza toccare il codice.</p>
        {isAdmin && (
          <Button data-testid="settings-save-button" onClick={save} disabled={saving} className="gap-2 bg-accent hover:bg-accent/90 text-white">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Salva
          </Button>
        )}
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <Section icon={Globe} title="Sito pubblico" desc="Testi della landing page">
          {LANDING_FIELDS.map(([k, label, multi]) => (
            <Field key={k} section="landing" k={k} label={label} multi={multi} value={data.landing[k]} onChange={onChange} />
          ))}
        </Section>
        <div className="space-y-6">
          <Section icon={Bot} title="Chatbot" desc="Nome, saluto, tono e istruzioni aggiuntive dell'assistente AI">
            {CHATBOT_FIELDS.map(([k, label, multi, type]) => (
              <Field key={k} section="chatbot" k={k} label={label} multi={multi} type={type} value={data.chatbot[k]} onChange={onChange} />
            ))}
          </Section>
          <Section icon={SlidersHorizontal} title="Soglie di qualificazione" desc="Parametri del motore di scoring">
            <div className="grid sm:grid-cols-2 gap-4">
              {SOGLIE_FIELDS.map(([k, label]) => (
                <Field key={k} section="soglie" k={k} label={label} type="number" value={data.soglie[k]} onChange={onChange} />
              ))}
            </div>
          </Section>
        </div>
      </div>
    </div>
  );
}
